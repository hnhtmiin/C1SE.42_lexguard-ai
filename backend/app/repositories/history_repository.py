"""Persistence for the metadata displayed in personal history."""

from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.analysis import AnalysisClause, AnalysisSession, AssessmentStatus, ContractType, RiskLevel
from app.models.stats import AnalysisHistory


class HistoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def add_generated_draft(self, session: AnalysisSession) -> None:
        # A shared ID links the summary during analysis without making it expire
        # with the temporary session.
        self.db.add(AnalysisHistory(
            id=session.id,
            user_id=session.user_id,
            contract_type=session.contract_type,
            created_at=session.created_at,
        ))

    def record_result(self, session: AnalysisSession, *, create_missing: bool) -> None:
        entry = self.get(session.id, lock=True)
        if entry is None:
            if not create_missing:
                return
            entry = AnalysisHistory(
                id=session.id,
                user_id=session.user_id,
                contract_type=session.contract_type,
            )
            self.db.add(entry)

        clause = AnalysisClause
        assessed = clause.assessment_status == AssessmentStatus.ASSESSED
        counts = self.db.query(
            func.count().filter(assessed, clause.risk_level == RiskLevel.HIGH),
            func.count().filter(assessed, clause.risk_level == RiskLevel.MEDIUM),
            func.count().filter(assessed, clause.risk_level == RiskLevel.LOW),
            func.count().filter(clause.assessment_status == AssessmentStatus.INSUFFICIENT_EVIDENCE),
        ).filter(clause.session_id == session.id).one()
        (
            entry.risk_high_count,
            entry.risk_medium_count,
            entry.risk_low_count,
            entry.insufficient_count,
        ) = counts

    def list_page(self, user_id: UUID, contract_type: ContractType | None, page: int, page_size: int):
        query = self.db.query(AnalysisHistory).filter(AnalysisHistory.user_id == user_id)
        if contract_type is not None:
            query = query.filter(AnalysisHistory.contract_type == contract_type)
        total = query.count()
        entries = query.order_by(AnalysisHistory.created_at.desc(), AnalysisHistory.id.desc())
        return entries.offset((page - 1) * page_size).limit(page_size).all(), total

    def summary(self, user_id: UUID) -> dict:
        history = AnalysisHistory
        rows = (
            self.db.query(
                history.contract_type,
                func.count(),
                func.sum(history.risk_high_count),
                func.sum(history.risk_medium_count),
                func.sum(history.risk_low_count),
                func.sum(history.insufficient_count),
            )
            .filter(history.user_id == user_id)
            .group_by(history.contract_type)
            .all()
        )
        return {
            "total_analyses": sum(row[1] for row in rows),
            "total_high": sum(row[2] for row in rows),
            "total_medium": sum(row[3] for row in rows),
            "total_low": sum(row[4] for row in rows),
            "total_insufficient": sum(row[5] for row in rows),
            "by_contract_type": {kind: count for kind, count, *_ in rows if kind is not None},
        }

    def get(self, entry_id: UUID, *, lock: bool = False) -> AnalysisHistory | None:
        query = self.db.query(AnalysisHistory).filter(AnalysisHistory.id == entry_id)
        if lock:
            query = query.with_for_update()
        return query.one_or_none()

    def rename(self, entry: AnalysisHistory, label: str | None) -> AnalysisHistory:
        entry.label = label
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def delete(self, entry: AnalysisHistory) -> None:
        self.db.delete(entry)
        self.db.commit()
