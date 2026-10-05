"""Điều phối pipeline phân tích: tách điều khoản → RAG → LLM → kiểm chứng trích dẫn."""
from __future__ import annotations

from collections import defaultdict
from uuid import UUID

from app.core.errors import AppError
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.analysis import (
    AnalysisResultOut,
    CitationOut,
    ClauseOut,
    ErrorPayload,
    LegalChunkOut,
    SummaryOut,
)


class AnalysisService:
    def __init__(self, repo: AnalysisRepository):
        self.repo = repo

    def get_analysis_result(self, *, session_id: UUID, user_id: UUID) -> AnalysisResultOut:
        session = self.repo.get_session_for_user(session_id, user_id)
        if session is None:
            raise AppError(status_code=404, code="NOT_FOUND", message="Không tìm thấy phiên phân tích.")
        if self.repo.session_is_expired(session):
            raise AppError(status_code=410, code="SESSION_EXPIRED", message="Phiên đã hết hạn.")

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
