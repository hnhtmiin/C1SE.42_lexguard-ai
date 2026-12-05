"""Xử lý hỏi đáp theo điều khoản: dựng ngữ cảnh, kiểm soát phạm vi, giới hạn số câu."""
from __future__ import annotations

from uuid import UUID

from app.core.config import settings
from app.core.errors import AppError
from app.models.analysis import MessageRole, SessionStatus
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.analysis import ChatMessageOut, ChatMessagesPageOut, ChatReplyOut, CitationOut
from app.services import llm_service, rag_service
from app.services.llm_service import LLMUnavailableError


def _gia_tri(x):
    """Enum → giá trị chuỗi; giá trị thường giữ nguyên (dùng cho ngữ cảnh gửi LLM)."""
    return x.value if hasattr(x, "value") else x


class ChatService:
    def __init__(self, repo: AnalysisRepository):
        self.repo = repo
        self.max_questions = settings.CHAT_MAX_QUESTIONS

    def get_messages(
        self,
        *,
        session_id: UUID,
        clause_id: UUID,
        user_id: UUID,
        page: int,
        page_size: int,
    ) -> ChatMessagesPageOut:
        session = self._validate_session(session_id, user_id)
        self._validate_clause(session_id, clause_id)

        items, total = self.repo.list_messages_page(
            session_id=session_id,
            clause_id=clause_id,
            page=page,
            page_size=page_size,
        )
        remaining = self._remaining_questions(session_id, clause_id)

        return ChatMessagesPageOut(
            session_id=session.id,
            clause_id=clause_id,
            remaining_questions=remaining,
            page=page,
            page_size=page_size,
            total=total,
            items=[self._to_chat_message_out(m) for m in items],
        )

    def send_message(
        self,
        *,
        session_id: UUID,
        clause_id: UUID,
        user_id: UUID,
        message: str,
    ) -> ChatReplyOut:
        session = self._validate_session(session_id, user_id)
        clause = self._validate_clause(session_id, clause_id)

        remaining_before = self._remaining_questions(session_id, clause_id)
        if remaining_before <= 0:
            raise AppError(
                status_code=429,
                code="CHAT_LIMIT_EXCEEDED",
                message="Bạn đã dùng hết số câu hỏi của phiên này.",
            )

        question = message.strip()

        # Flow GraphRAG giống luồng phân tích (ai_analysis): tìm luật → LLM → kiểm chứng source_id
        # (Phụ lục A.2 + A.5).
        try:
            legal_context = rag_service.lay_legal_context(question, session.contract_type)
        except ValueError:  # contract_type lạ → coi như không có căn cứ, không làm hỏng chat
            legal_context = []

        recent_chat = [
            {"role": _gia_tri(m.role), "content": m.content}
            for m in self.repo.list_recent_messages(
                session_id=session_id, clause_id=clause_id, limit=4
            )
        ]
        previous_analysis = {
            "assessment_status": _gia_tri(clause.assessment_status),
            "risk_level": _gia_tri(clause.risk_level),
            "is_violation": clause.is_violation,
            "reason": clause.reason,
        }

        if not legal_context:
            # Không đủ căn cứ trong kho → không gọi LLM (đỡ tốn tiền, giống ai_analysis)
            answer_status = "INSUFFICIENT_EVIDENCE"
            answer = "Không đủ căn cứ trong kho luật để trả lời câu hỏi này."
            citation_ids: list[str] = []
        else:
            try:
                output = llm_service.tra_loi_chat(
                    clause.content, previous_analysis, recent_chat, legal_context, question
                )
            except LLMUnavailableError as loi:
                raise AppError(
                    status_code=503,
                    code=loi.code,
                    message="Dịch vụ AI tạm thời không khả dụng, vui lòng thử lại sau.",
                ) from loi
            # Phụ lục A.5: bỏ source_id không có trong legal_context (LLM bịa), bỏ trùng
            theo_ma = {d.source_id for d in legal_context}
            hop_le: list[str] = []
            da_co: set[str] = set()
            for c in output.citations:
                if c.source_id in theo_ma and c.source_id not in da_co:
                    da_co.add(c.source_id)
                    hop_le.append(c.source_id)
            answer = output.answer
            if output.answer_status == "ANSWERED" and not hop_le:
                # A.5 bước 4: không còn trích dẫn hợp lệ → INSUFFICIENT_EVIDENCE
                answer_status = "INSUFFICIENT_EVIDENCE"
                citation_ids = []
            elif output.answer_status == "ANSWERED":
                answer_status = "ANSWERED"
                citation_ids = hop_le
            else:  # INSUFFICIENT_EVIDENCE / OUT_OF_SCOPE → citations rỗng (ràng buộc A.2)
                answer_status = output.answer_status
                citation_ids = []

        self.repo.create_message(
            session_id=session_id,
            clause_id=clause_id,
            role=MessageRole.user,
            content=question,
        )

        assistant = self.repo.create_message(
            session_id=session_id,
            clause_id=clause_id,
            role=MessageRole.assistant,
            content=answer,
            answer_status=answer_status,
            citation_chunk_ids=citation_ids,
        )
        remaining_after = self._remaining_questions(session_id, clause_id)

        citation_out: list[CitationOut] = []
        for chunk_id_str in citation_ids:
            joined = self.repo.get_legal_chunk_with_law(UUID(chunk_id_str))
            if joined is None:
                continue
            chunk, law = joined
            citation_out.append(
                CitationOut(
                    legal_chunk_id=chunk.id,
                    law=law.title,
                    article=chunk.article_number,
                    quote=chunk.content[:300],
                )
            )

        return ChatReplyOut(
            message_id=assistant.id,
            answer_status=answer_status,
            answer=answer,
            citations=citation_out,
            remaining_questions=remaining_after,
        )

    def _validate_session(self, session_id: UUID, user_id: UUID):
        session = self.repo.get_session_for_user(session_id, user_id)
        if session is None:
            raise AppError(status_code=404, code="NOT_FOUND", message="Không tìm thấy phiên phân tích.")
        if self.repo.session_is_expired(session):
            raise AppError(status_code=410, code="SESSION_EXPIRED", message="Phiên đã hết hạn.")
        if session.status != SessionStatus.completed:
            raise AppError(
                status_code=409,
                code="INVALID_STATE",
                message="Chỉ có thể chat khi phiên đã hoàn tất phân tích.",
            )
        return session

    def _validate_clause(self, session_id: UUID, clause_id: UUID):
        clause = self.repo.get_clause_for_session(clause_id, session_id)
        if clause is None:
            raise AppError(status_code=404, code="NOT_FOUND", message="Không tìm thấy điều khoản.")
        return clause

    def _remaining_questions(self, session_id: UUID, clause_id: UUID) -> int:
        asked = self.repo.count_user_messages(session_id, clause_id)
        return max(0, self.max_questions - asked)

    def _to_chat_message_out(self, msg) -> ChatMessageOut:
        citations: list[CitationOut] = []
        for raw_id in msg.citation_chunk_ids or []:
            try:
                joined = self.repo.get_legal_chunk_with_law(UUID(str(raw_id)))
            except ValueError:
                continue
            if joined is None:
                continue
            chunk, law = joined
            citations.append(
                CitationOut(
                    legal_chunk_id=chunk.id,
                    law=law.title,
                    article=chunk.article_number,
                    quote=chunk.content[:300],
                )
            )
        return ChatMessageOut(
            id=msg.id,
            role=msg.role.value if hasattr(msg.role, "value") else str(msg.role),
            content=msg.content,
            answer_status=msg.answer_status.value
            if hasattr(msg.answer_status, "value")
            else msg.answer_status,
            citations=citations,
            created_at=msg.created_at,
        )
