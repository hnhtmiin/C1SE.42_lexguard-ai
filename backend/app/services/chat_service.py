"""Xử lý hỏi đáp theo điều khoản: dựng ngữ cảnh, kiểm soát phạm vi, giới hạn số câu."""
from __future__ import annotations

from uuid import UUID

from app.core.config import settings
from app.core.errors import AppError
from app.models.analysis import MessageRole, SessionStatus
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.analysis import ChatMessageOut, ChatMessagesPageOut, ChatReplyOut, CitationOut

# ---------------------------------------------------------------------------
# TRẢ LỜI MOCK — dùng tạm khi CHƯA nối LLM/RAG thật.
# Khi nào llm_service + rag_service hoàn thành thì bỏ 2 hằng này và gọi LLM.
# Quy ước test:
#   • Hỏi nội dung LIÊN QUAN điều khoản/luật  -> trả MOCK_LEGAL_ANSWER
#   • Hỏi KHÔNG liên quan luật                -> trả MOCK_OUT_OF_SCOPE_ANSWER
# ---------------------------------------------------------------------------
MOCK_LEGAL_ANSWER = (
    "Đây là câu trả lời mẫu (dữ liệu AI đang được giả lập): câu hỏi của bạn "
    "liên quan đến điều khoản đang rà soát và quy định pháp luật liên quan."
)
MOCK_OUT_OF_SCOPE_ANSWER = "Câu hỏi của bạn không liên quan đến luật."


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
        self._validate_session(session_id, user_id)
        self._validate_clause(session_id, clause_id)

        remaining_before = self._remaining_questions(session_id, clause_id)
        if remaining_before <= 0:
            raise AppError(
                status_code=429,
                code="CHAT_LIMIT_EXCEEDED",
                message="Bạn đã dùng hết số câu hỏi của phiên này.",
            )

        self.repo.create_message(
            session_id=session_id,
            clause_id=clause_id,
            role=MessageRole.user,
            content=message.strip(),
        )

        clause_citations = self.repo.list_clause_citations(clause_id)
        valid_citations = [c for c in clause_citations if c.legal_chunk_id is not None]

        answer_status: str
        answer: str
        citation_ids: list[str]

        if self._is_out_of_scope(message):
            # Nhánh 2 — câu hỏi KHÔNG liên quan luật: từ chối rõ ràng.
            answer_status = "OUT_OF_SCOPE"
            answer = MOCK_OUT_OF_SCOPE_ANSWER
            citation_ids = []
        elif not valid_citations:
            # Liên quan nhưng phiên không có trích dẫn để dựa vào.
            answer_status = "INSUFFICIENT_EVIDENCE"
            answer = "Không đủ căn cứ trong kho luật để trả lời câu hỏi này."
            citation_ids = []
        else:
            # Nhánh 1 — câu hỏi LIÊN QUAN điều khoản/luật: trả câu mẫu.
            answer_status = "ANSWERED"
            answer = MOCK_LEGAL_ANSWER
            citation_ids = [str(c.legal_chunk_id) for c in valid_citations[:2]]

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

    @staticmethod
    def _is_out_of_scope(message: str) -> bool:
        """Phân loại thô (mock): câu hỏi có chứa từ khóa ngoài phạm vi
        rà soát hợp đồng lao động/thuê nhà hay không.

        Khi nối LLM thật, bước này sẽ được thay bằng phân loại IN_SCOPE/
        OUT_OF_SCOPE trong prompt (API Contract mục 4B.1).
        """
        text = message.lower()
        out_scope_terms = (
            "ly hôn",
            "ly dị",
            "hôn nhân",
            "hình sự",
            "thuế",
            "đất đai",
            "bất động sản",
            "thừa kế",
            "ma túy",
            "đánh nhau",
        )
        return any(term in text for term in out_scope_terms)
