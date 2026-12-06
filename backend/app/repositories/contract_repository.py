"""Repository cho Contract Generation.

Create Contract không có bảng contracts riêng.
Session hợp đồng được lưu vào analysis_sessions.
"""

from sqlalchemy.orm import Session

from app.models.analysis import (
    AnalysisSession,
    ContractType,
    SessionStatus,
    SourceType,
)
from app.repositories.history_repository import HistoryRepository


class ContractRepository:
    """Thao tác database cho Contract Generation."""

    def __init__(self, db: Session):
        self.db = db

    def create_generated_session(
        self,
        *,
        user_id,
        contract_type: ContractType,
        working_text: str,
    ) -> AnalysisSession:
        """Tạo một analysis session từ template."""

        session = AnalysisSession(
            user_id=user_id,
            contract_type=contract_type,
            source_type=SourceType.generated,
            status=SessionStatus.extracted,
            working_text=working_text,
        )

        self.db.add(session)
        self.db.flush()
        HistoryRepository(self.db).add_generated_draft(session)
        self.db.commit()
        self.db.refresh(session)

        return session
