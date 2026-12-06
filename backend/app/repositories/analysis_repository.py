"""Truy vấn analysis_sessions, clauses, citations, messages."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import case, cast, func, String
from sqlalchemy.orm import Session

from app.models.analysis import (
    AnalysisClause,
    AnalysisMessage,
    AnalysisSession,
    ClauseCitation,
    ContractType,
    MessageRole,
    RiskLevel,
    SessionStatus,
    SourceType,
)
from app.models.legal import LegalChunk, LegalDocument
from app.repositories.history_repository import HistoryRepository


class AnalysisRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_session(self, session_id: UUID) -> AnalysisSession | None:
        return self.db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()

    def get_session_for_user(self, session_id: UUID, user_id: UUID) -> AnalysisSession | None:
        return (
            self.db.query(AnalysisSession)
            .filter(AnalysisSession.id == session_id, AnalysisSession.user_id == user_id)
            .first()
        )

    def session_is_expired(self, session: AnalysisSession) -> bool:
        expires_at = session.expires_at
        if expires_at.tzinfo is None:
            return expires_at < datetime.now()
        return expires_at < datetime.now(timezone.utc)

    def get_clause_for_session(self, clause_id: UUID, session_id: UUID) -> AnalysisClause | None:
        return (
            self.db.query(AnalysisClause)
            .filter(AnalysisClause.id == clause_id, AnalysisClause.session_id == session_id)
            .first()
        )

    def list_clauses(self, session_id: UUID) -> list[AnalysisClause]:
        return (
            self.db.query(AnalysisClause)
            .filter(AnalysisClause.session_id == session_id)
            .order_by(AnalysisClause.clause_no.asc().nullslast(), AnalysisClause.id.asc())
            .all()
        )

    def list_clause_citations(self, clause_id: UUID) -> list[ClauseCitation]:
        return (
            self.db.query(ClauseCitation)
            .filter(ClauseCitation.clause_id == clause_id)
            .order_by(ClauseCitation.id.asc())
            .all()
        )

    def list_citations_for_clauses(self, clause_ids: list[UUID]) -> list[ClauseCitation]:
        if not clause_ids:
            return []
        return (
            self.db.query(ClauseCitation)
            .filter(ClauseCitation.clause_id.in_(clause_ids))
            .order_by(ClauseCitation.id.asc())
            .all()
        )

    def count_user_messages(self, session_id: UUID, clause_id: UUID) -> int:
        return (
            self.db.query(func.count(AnalysisMessage.id))
            .filter(
                AnalysisMessage.session_id == session_id,
                AnalysisMessage.clause_id == clause_id,
                AnalysisMessage.role == MessageRole.user,
            )
            .scalar()
            or 0
        )

    def list_messages_page(
        self,
        *,
        session_id: UUID,
        clause_id: UUID,
        page: int,
        page_size: int,
    ) -> tuple[list[AnalysisMessage], int]:
        q = self.db.query(AnalysisMessage).filter(
            AnalysisMessage.session_id == session_id, AnalysisMessage.clause_id == clause_id
        )
        total = q.count()
        items = (
            q.order_by(AnalysisMessage.created_at.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total

    def list_recent_messages(
        self, *, session_id: UUID, clause_id: UUID, limit: int
    ) -> list[AnalysisMessage]:
        """`limit` tin nhắn MỚI NHẤT theo thứ tự thời gian tăng dần (ngữ cảnh RECENT_CHAT cho LLM)."""
        rows = (
            self.db.query(AnalysisMessage)
            .filter(
                AnalysisMessage.session_id == session_id,
                AnalysisMessage.clause_id == clause_id,
            )
            .order_by(AnalysisMessage.created_at.desc())
            .limit(limit)
            .all()
        )
        return list(reversed(rows))

    def create_message(
        self,
        *,
        session_id: UUID,
        clause_id: UUID,
        role: MessageRole,
        content: str,
        answer_status: str | None = None,
        citation_chunk_ids: list[str] | None = None,
    ) -> AnalysisMessage:
        row = AnalysisMessage(
            session_id=session_id,
            clause_id=clause_id,
            role=role,
            content=content,
            answer_status=answer_status,
            citation_chunk_ids=citation_chunk_ids,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def get_legal_chunk_with_law(self, chunk_id: UUID):
        return (
            self.db.query(LegalChunk, LegalDocument)
            .join(LegalDocument, LegalDocument.id == LegalChunk.legal_document_id)
            .filter(LegalChunk.id == chunk_id)
            .first()
        )

    def list_admin_analyses(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        status: str | None = None,
        contract_type: str | None = None,
    ):
        """List analysis sessions with anonymous clause risk statistics."""

        clause_stats = (
            self.db.query(
                AnalysisClause.session_id.label("session_id"),
                func.count(AnalysisClause.id).label("total_clauses"),
                func.sum(
                    case(
                        (AnalysisClause.risk_level == RiskLevel.HIGH, 1),
                        else_=0,
                    )
                ).label("high_risk"),
                func.sum(
                    case(
                        (AnalysisClause.risk_level == RiskLevel.MEDIUM, 1),
                        else_=0,
                    )
                ).label("medium_risk"),
                func.sum(
                    case(
                        (AnalysisClause.risk_level == RiskLevel.LOW, 1),
                        else_=0,
                    )
                ).label("low_risk"),
            )
            .group_by(AnalysisClause.session_id)
            .subquery()
        )

        query = (
            self.db.query(
                AnalysisSession,
                func.coalesce(clause_stats.c.total_clauses, 0).label(
                    "total_clauses"
                ),
                func.coalesce(clause_stats.c.high_risk, 0).label(
                    "high_risk"
                ),
                func.coalesce(clause_stats.c.medium_risk, 0).label(
                    "medium_risk"
                ),
                func.coalesce(clause_stats.c.low_risk, 0).label(
                    "low_risk"
                ),
            )
            .outerjoin(
                clause_stats,
                AnalysisSession.id == clause_stats.c.session_id,
            )
        )

        if search:
            query = query.filter(
                cast(AnalysisSession.id, String).ilike(
                    f"%{search.strip()}%"
                )
            )

        if status:
            query = query.filter(AnalysisSession.status == status)

        if contract_type:
            query = query.filter(
                AnalysisSession.contract_type == contract_type
            )

        total = query.count()

        rows = (
            query.order_by(AnalysisSession.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return rows, total

    # ------------------------------------------------------------------
    # Nửa GHI: vòng đời một phiên phân tích (API Contract 3.1 – 3.4, 4.1)
    # ------------------------------------------------------------------

    def create_session(
        self,
        *,
        user_id: UUID,
        contract_type: ContractType,
        working_text: str,
        source_type: SourceType = SourceType.uploaded,
    ) -> AnalysisSession:
        row = AnalysisSession(
            user_id=user_id,
            contract_type=contract_type,
            source_type=source_type,
            status=SessionStatus.extracted,
            working_text=working_text,
        )
        self.db.add(row)
        self.db.flush()
        HistoryRepository(self.db).add_draft(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def set_working_text(self, session_id: UUID, text: str) -> AnalysisSession | None:
        row = self.get_session(session_id)
        if row is None:
            return None
        row.working_text = text
        self.db.commit()
        self.db.refresh(row)
        return row

    def mark_analyzing(self, session_id: UUID) -> None:
        row = self.get_session(session_id)
        if row is None:
            return
        row.status = SessionStatus.analyzing
        row.analysis_started_at = func.now()  # giờ của DB — cùng nguồn với created_at
        row.completed_at = None
        self.db.commit()
        self.db.refresh(row)

    def mark_completed(self, session_id: UUID, *, reanalysis: bool = False) -> None:
        row = (
            self.db.query(AnalysisSession)
            .filter(AnalysisSession.id == session_id)
            .populate_existing()
            .with_for_update()
            .one_or_none()
        )
        if row is None:
            return
        # Current sessions have a draft entry. Only legacy sessions completed
        # without a recorded completion time may be missing their first entry.
        legacy_result = (
            reanalysis
            and row.source_type == SourceType.uploaded
            and row.status == SessionStatus.completed
            and row.completed_at is None
        )
        HistoryRepository(self.db).record_result(row, create_missing=legacy_result)
        row.status = SessionStatus.completed
        if reanalysis:
            row.analysis_started_at = func.now()
        row.completed_at = func.now()
        self.db.commit()
        self.db.refresh(row)

    def mark_failed(self, session_id: UUID) -> None:
        row = self.get_session(session_id)
        if row is None:
            return
        row.status = SessionStatus.failed
        row.completed_at = None
        self.db.commit()
        self.db.refresh(row)

    def delete_analysis_result(self, session_id: UUID) -> None:
        """Xoá điều khoản + trích dẫn của phiên — dùng khi chạy lại phiên `failed`."""
        self.db.query(AnalysisClause).filter(AnalysisClause.session_id == session_id).delete(
            synchronize_session=False
        )
        self.db.commit()

    def delete_session(self, session_id: UUID) -> None:
        """Xoá cả phiên; analysis_clauses + clause_citations cascade theo khoá ngoại."""
        self.db.query(AnalysisSession).filter(AnalysisSession.id == session_id).delete(
            synchronize_session=False
        )
        self.db.commit()

    def create_clause(
        self,
        *,
        session_id: UUID,
        clause_no: int | None,
        content: str,
        assessment_status: str,
        risk_level: str | None = None,
        is_violation: bool | None = None,
        reason: str | None = None,
        confidence: float | None = None,
    ) -> AnalysisClause:
        row = AnalysisClause(
            session_id=session_id,
            clause_no=clause_no,
            content=content,
            assessment_status=assessment_status,
            risk_level=risk_level,
            is_violation=is_violation,
            reason=reason,
            confidence=confidence,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def create_citation(
        self,
        *,
        clause_id: UUID,
        legal_chunk_id: UUID | None,
        law: str,
        article: str,
        quote: str,
    ) -> ClauseCitation:
        row = ClauseCitation(
            clause_id=clause_id,
            legal_chunk_id=legal_chunk_id,
            law=law,
            article=article,
            quote=quote,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row
