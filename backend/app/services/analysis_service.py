"""Điều phối pipeline phân tích: tách điều khoản → RAG → LLM → kiểm chứng trích dẫn."""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime
from uuid import UUID

from app.core.database import SessionLocal
from app.core.errors import AppError
from app.models.analysis import ContractType, SessionStatus
from app.models.stats import AnalysisHistory
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.analysis import (
    AnalysisResultOut,
    AnalyzeAcceptedOut,
    CitationOut,
    ClauseOut,
    ErrorPayload,
    LegalChunkOut,
    SummaryOut,
)
from app.schemas.contract import (
    ContractSessionResponse,
    ContractTextUpdateResponse,
    ContractUploadResponse,
)
from app.services.extraction_service import GIOI_HAN_BYTE, UnsupportedFileType, trich_xuat

logger = logging.getLogger(__name__)

# Chỉ 2 trạng thái này mới bắt đầu phân tích được (API Contract 4.1)
_TRANG_THAI_CHAY_DUOC = {"extracted", "failed"}


def _gia_tri(gia_tri) -> str | None:
    """Cột Enum của SQLAlchemy → chuỗi cho JSON."""
    if gia_tri is None:
        return None
    return gia_tri.value if hasattr(gia_tri, "value") else str(gia_tri)


def _uuid_hoac_none(gia_tri: str) -> UUID | None:
    """LLM trả chunk_id dạng chuỗi; không phải UUID thì để NULL (FK legal_chunks, ON DELETE SET NULL)."""
    try:
        return UUID(str(gia_tri))
    except (ValueError, AttributeError, TypeError):
        return None


def run_analysis(session_id: UUID) -> None:
    """Chạy nền qua FastAPI BackgroundTasks: tách điều khoản → RAG → LLM → ghi clauses + citations.

    Mở session DB riêng vì session của request đã đóng trước khi hàm này chạy.
    """
    # import trễ: kéo theo transformers/faiss, không muốn nạp lúc app khởi động
    from app.services.ai_analysis import khoi_dong_ai, phan_tich_dieu_khoan
    from app.services.clause_splitter import tach_dieu_khoan

    db = SessionLocal()
    try:
        repo = AnalysisRepository(db)
        session = repo.get_session(session_id)
        if session is None:
            return

        try:
            khoi_dong_ai()  # nạp FAISS + model embedding — một lần cho cả hợp đồng (~8,6s)
            for dk in tach_dieu_khoan(session.working_text or ""):
                kq = phan_tich_dieu_khoan(dk.content, _gia_tri(session.contract_type), dk.clause_no)
                clause = repo.create_clause(
                    session_id=session_id,
                    clause_no=dk.clause_no,
                    content=kq.content,
                    assessment_status=kq.assessment_status,
                    risk_level=kq.risk_level,
                    is_violation=kq.is_violation,
                    reason=kq.reason,
                    confidence=kq.confidence,
                )
                for citation in kq.citations:
                    repo.create_citation(
                        clause_id=clause.id,
                        legal_chunk_id=_uuid_hoac_none(citation.legal_chunk_id),
                        law=citation.law,
                        article=citation.article,
                        quote=citation.quote,
                    )
        except Exception:
            logger.exception("Phân tích phiên %s thất bại", session_id)
            repo.delete_analysis_result(session_id)  # không để lại kết quả dở
            repo.mark_failed(session_id)
            return

        # 0 điều khoản vẫn là `completed`: kết quả rỗng là sự thật, không phải lỗi dịch vụ.
        repo.mark_completed(session_id)
    finally:
        db.close()


class AnalysisService:
    def __init__(self, repo: AnalysisRepository):
        self.repo = repo

    def _lay_phien(self, session_id: UUID, user_id: UUID) -> AnalysisSession:
        session = self.repo.get_session_for_user(session_id, user_id)
        if session is None:
            raise AppError(status_code=404, code="NOT_FOUND", message="Không tìm thấy phiên phân tích.")
        if self.repo.session_is_expired(session):
            raise AppError(status_code=410, code="SESSION_EXPIRED", message="Phiên đã hết hạn.")
        return session

    # ---------- Vòng đời phiên hợp đồng (API Contract 3.1 – 3.4) ----------

    def upload_contract(
        self,
        *,
        user_id: UUID,
        contract_type: str,
        filename: str,
        data: bytes,
    ) -> ContractUploadResponse:
        if contract_type not in {k.value for k in ContractType}:
            raise AppError(
                status_code=400,
                code="VALIDATION_ERROR",
                message="contract_type phải là 'labor' hoặc 'lease'.",
            )
        if len(data) > GIOI_HAN_BYTE:
            raise AppError(
                status_code=413,
                code="FILE_TOO_LARGE",
                message=f"Tệp vượt quá {GIOI_HAN_BYTE // (1024 * 1024)}MB.",
            )

        try:
            text, extraction_method, ocr_confidence = trich_xuat(data, filename)
        except UnsupportedFileType as exc:
            raise AppError(status_code=415, code="UNSUPPORTED_FILE_TYPE", message=str(exc))
        except Exception:
            logger.exception("Không trích xuất được nội dung tệp %s", filename)
            raise AppError(
                status_code=422,
                code="EXTRACTION_FAILED",
                message="Không đọc được nội dung tệp. Vui lòng thử tệp khác.",
            )

        if not text.strip():
            raise AppError(
                status_code=422,
                code="EXTRACTION_FAILED",
                message="Tệp không có nội dung văn bản để phân tích.",
            )

        session = self.repo.create_session(
            user_id=user_id,
            contract_type=ContractType(contract_type),
            working_text=text,
        )
        return ContractUploadResponse(
            session_id=session.id,
            filename=filename,
            extraction_method=extraction_method,
            contract_type=contract_type,
            text=text,
            ocr_confidence=ocr_confidence,
            status=_gia_tri(session.status),
            expires_at=session.expires_at,
        )

    def get_contract_session(self, *, session_id: UUID, user_id: UUID) -> ContractSessionResponse:
        session = self._lay_phien(session_id, user_id)
        return ContractSessionResponse(
            session_id=session.id,
            contract_type=_gia_tri(session.contract_type),
            status=_gia_tri(session.status),
            text=session.working_text or "",
            created_at=session.created_at,
            expires_at=session.expires_at,
        )

    def update_contract_text(
        self, *, session_id: UUID, user_id: UUID, text: str
    ) -> ContractTextUpdateResponse:
        session = self._lay_phien(session_id, user_id)
        if _gia_tri(session.status) not in _TRANG_THAI_CHAY_DUOC:
            raise AppError(
                status_code=409,
                code="INVALID_STATE",
                message="Không sửa được văn bản khi phiên đang phân tích hoặc đã phân tích xong.",
            )
        row = self.repo.set_working_text(session_id, text)
        return ContractTextUpdateResponse(
            session_id=row.id,
            text=row.working_text or "",
            status=_gia_tri(row.status),
            updated_at=row.updated_at,
        )

    def delete_contract_session(self, *, session_id: UUID, user_id: UUID) -> None:
        session = self._lay_phien(session_id, user_id)
        if _gia_tri(session.status) == "analyzing":
            raise AppError(
                status_code=409,
                code="INVALID_STATE",
                message="Không huỷ được phiên đang phân tích.",
            )
        self.repo.delete_session(session_id)

    def start_analysis(self, *, session_id: UUID, user_id: UUID) -> AnalyzeAcceptedOut:
        session = self._lay_phien(session_id, user_id)
        trang_thai = _gia_tri(session.status)
        if trang_thai not in _TRANG_THAI_CHAY_DUOC:
            raise AppError(
                status_code=409,
                code="INVALID_STATE",
                message="Phiên này không ở trạng thái có thể phân tích.",
            )
        if trang_thai == "failed":
            self.repo.delete_analysis_result(session_id)  # chạy lại: bỏ kết quả dở
        self.repo.mark_analyzing(session_id)
        return AnalyzeAcceptedOut(session_id=session.id, status="analyzing")

    # ---------- Đọc kết quả (API Contract 4.2) ----------

    def get_analysis_result(self, *, session_id: UUID, user_id: UUID) -> AnalysisResultOut:
        session = self._lay_phien(session_id, user_id)

        status = session.status.value if hasattr(session.status, "value") else str(session.status)
        base = AnalysisResultOut(
            session_id=session.id,
            status=status,
            contract_type=session.contract_type.value
            if hasattr(session.contract_type, "value")
            else str(session.contract_type),
        )
        if status == "analyzing":
            return base

        if status == "failed":
            base.error = ErrorPayload(
                code="LLM_SERVICE_UNAVAILABLE",
                message="Dịch vụ phân tích tạm thời không khả dụng. Vui lòng thử lại.",
            )
            return base

        clauses = self.repo.list_clauses(session_id)
        citations = self.repo.list_citations_for_clauses([c.id for c in clauses])
        grouped: dict[UUID, list] = defaultdict(list)
        for citation in citations:
            grouped[citation.clause_id].append(citation)

        high = medium = low = insufficient = 0
        clause_out: list[ClauseOut] = []
        for clause in clauses:
            assessment = (
                clause.assessment_status.value
                if hasattr(clause.assessment_status, "value")
                else str(clause.assessment_status)
            )
            if assessment == "INSUFFICIENT_EVIDENCE":
                insufficient += 1
            elif (clause.risk_level.value if hasattr(clause.risk_level, "value") else str(clause.risk_level)) == "HIGH":
                high += 1
            elif (clause.risk_level.value if hasattr(clause.risk_level, "value") else str(clause.risk_level)) == "MEDIUM":
                medium += 1
            elif clause.risk_level is not None:
                low += 1

            clause_out.append(
                ClauseOut(
                    clause_id=clause.id,
                    clause_no=clause.clause_no,
                    content=clause.content or "",
                    assessment_status=assessment,
                    risk_level=clause.risk_level.value if hasattr(clause.risk_level, "value") else clause.risk_level,
                    is_violation=clause.is_violation,
                    reason=clause.reason or "",
                    confidence=clause.confidence,
                    citations=[
                        CitationOut(
                            legal_chunk_id=c.legal_chunk_id,
                            law=c.law or "",
                            article=c.article or "",
                            quote=c.quote or "",
                        )
                        for c in grouped.get(clause.id, [])
                        if c.legal_chunk_id is not None
                    ],
                )
            )

        base.summary = SummaryOut(
            total_clauses=len(clauses),
            high=high,
            medium=medium,
            low=low,
            insufficient=insufficient,
        )
        if session.analysis_started_at and session.completed_at:
            delta = session.completed_at - session.analysis_started_at
            base.processing_time_ms = int(delta.total_seconds() * 1000)
        base.clauses = clause_out
        return base

    def get_legal_chunk(self, chunk_id: UUID) -> LegalChunkOut:
        joined = self.repo.get_legal_chunk_with_law(chunk_id)
        if joined is None:
            raise AppError(status_code=404, code="NOT_FOUND", message="Không tìm thấy điều luật.")
        chunk, law = joined
        return LegalChunkOut(
            id=chunk.id,
            law=law.title,
            law_type=law.law_type.value if hasattr(law.law_type, "value") else str(law.law_type),
            chapter=chunk.chapter,
            article_number=chunk.article_number,
            title=chunk.title,
            content=chunk.content,
            effective_date=law.effective_date.isoformat() if law.effective_date else None,
            source=law.source,
        )

    def re_analyze(self, *, session_id: UUID, user_id: UUID) -> dict:
        session = self.repo.get_session_for_user(session_id, user_id)
        if session is None:
            raise AppError(status_code=404, code="NOT_FOUND", message="Không tìm thấy phiên phân tích.")
        if self.repo.session_is_expired(session):
            raise AppError(status_code=410, code="SESSION_EXPIRED", message="Phiên đã hết hạn.")

        if session.status == SessionStatus.analyzing:
            raise AppError(status_code=409, code="INVALID_STATE", message="Phiên đang trong quá trình phân tích.")

        session.status = SessionStatus.completed
        now = datetime.utcnow()
        session.analysis_started_at = now
        session.completed_at = now

        # Thống kê rủi ro sau phân tích
        clauses = self.repo.list_clauses(session_id)
        high = sum(
            1 for c in clauses
            if (c.risk_level.value if hasattr(c.risk_level, "value") else str(c.risk_level)) == "HIGH"
        )
        medium = sum(
            1 for c in clauses
            if (c.risk_level.value if hasattr(c.risk_level, "value") else str(c.risk_level)) == "MEDIUM"
        )
        low = sum(
            1 for c in clauses
            if c.risk_level is not None
            and (c.risk_level.value if hasattr(c.risk_level, "value") else str(c.risk_level)) == "LOW"
        )
        insufficient = sum(
            1 for c in clauses
            if (c.assessment_status.value if hasattr(c.assessment_status, "value") else str(c.assessment_status)) == "INSUFFICIENT_EVIDENCE"
        )

        # Mục 9.4: New analysis không tạo hợp đồng mới trong History mà cập nhật kết quả cho hợp đồng hiện tại
        history = (
            self.repo.db.query(AnalysisHistory)
            .filter(
                AnalysisHistory.user_id == user_id,
                AnalysisHistory.contract_type == session.contract_type,
            )
            .order_by(AnalysisHistory.created_at.desc())
            .first()
        )
        if history is not None:
            history.risk_high_count = high
            history.risk_medium_count = medium
            history.risk_low_count = low
            history.insufficient_count = insufficient
        else:
            history = AnalysisHistory(
                user_id=user_id,
                contract_type=session.contract_type,
                risk_high_count=high,
                risk_medium_count=medium,
                risk_low_count=low,
                insufficient_count=insufficient,
            )
            self.repo.db.add(history)

        self.repo.db.commit()
        return {
            "session_id": str(session.id),
            "status": session.status.value if hasattr(session.status, "value") else str(session.status),
        }
