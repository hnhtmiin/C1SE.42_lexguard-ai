"""Bảng analysis_sessions, analysis_clauses, clause_citations, analysis_messages."""
import enum

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.sql import func

from app.core.database import Base


class ContractType(str, enum.Enum):
    labor = "labor"
    lease = "lease"


class SourceType(str, enum.Enum):
    uploaded = "uploaded"
    generated = "generated"


class SessionStatus(str, enum.Enum):
    extracted = "extracted"
    analyzing = "analyzing"
    completed = "completed"
    failed = "failed"


class AssessmentStatus(str, enum.Enum):
    ASSESSED = "ASSESSED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class RiskLevel(str, enum.Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class MessageRole(str, enum.Enum):
    user = "user"
    assistant = "assistant"


class AnswerStatus(str, enum.Enum):
    ANSWERED = "ANSWERED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"


# Instance dùng chung — tránh Alembic tạo trùng kiểu ENUM khi bảng khác (stats.py) cũng dùng.
ContractTypeEnum = SAEnum(ContractType, name="contract_type")
SourceTypeEnum = SAEnum(SourceType, name="source_type")
SessionStatusEnum = SAEnum(SessionStatus, name="session_status")
AssessmentStatusEnum = SAEnum(AssessmentStatus, name="assessment_status")
RiskLevelEnum = SAEnum(RiskLevel, name="risk_level")
MessageRoleEnum = SAEnum(MessageRole, name="message_role")
AnswerStatusEnum = SAEnum(AnswerStatus, name="answer_status")


class AnalysisSession(Base):
    """Một lượt người dùng phân tích hợp đồng. id CHÍNH LÀ id của lượt analysis đó."""

    __tablename__ = "analysis_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    contract_type = Column(ContractTypeEnum, nullable=False)
    source_type = Column(SourceTypeEnum, nullable=False, server_default=SourceType.uploaded.value)
    status = Column(SessionStatusEnum, nullable=False, server_default=SessionStatus.extracted.value)
    working_text = Column(Text, nullable=True)
    analysis_started_at = Column(DateTime, nullable=True)  # để tính processing_time
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    # API Contract 3.3 trả updated_at khi user sửa lại văn bản OCR
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
    expires_at = Column(DateTime, nullable=False, server_default=text("now() + INTERVAL '24 hours'"))


class AnalysisClause(Base):
    """Kết quả phân tích từng điều khoản của một phiên. ON DELETE CASCADE theo session."""

    __tablename__ = "analysis_clauses"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    session_id = Column(
        UUID(as_uuid=True), ForeignKey("analysis_sessions.id", ondelete="CASCADE"), nullable=False
    )
    clause_no = Column(Integer, nullable=True)  # "Điều 3" — số user nhìn thấy
    content = Column(Text, nullable=True)
    assessment_status = Column(
        AssessmentStatusEnum, nullable=False, server_default=AssessmentStatus.ASSESSED.value
    )
    risk_level = Column(RiskLevelEnum, nullable=True)  # NULL khi INSUFFICIENT_EVIDENCE
    is_violation = Column(Boolean, nullable=True)  # NULL khi INSUFFICIENT_EVIDENCE
    reason = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)


class ClauseCitation(Base):
    """Trích dẫn căn cứ pháp lý cho từng điều khoản — cầu nối chống AI bịa luật."""

    __tablename__ = "clause_citations"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    clause_id = Column(
        UUID(as_uuid=True), ForeignKey("analysis_clauses.id", ondelete="CASCADE"), nullable=False
    )
    legal_chunk_id = Column(
        UUID(as_uuid=True), ForeignKey("legal_chunks.id", ondelete="SET NULL"), nullable=True
    )
    law = Column(String(255), nullable=True)
    article = Column(String(50), nullable=True)
    quote = Column(Text, nullable=True)


class AnalysisMessage(Base):
    """Hội thoại hỏi thêm về một điều khoản. Thread = (session_id, clause_id)."""

    __tablename__ = "analysis_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    session_id = Column(
        UUID(as_uuid=True), ForeignKey("analysis_sessions.id", ondelete="CASCADE"), nullable=False
    )
    clause_id = Column(
        UUID(as_uuid=True), ForeignKey("analysis_clauses.id", ondelete="CASCADE"), nullable=False
    )
    role = Column(MessageRoleEnum, nullable=False)
    content = Column(Text, nullable=False)
    answer_status = Column(AnswerStatusEnum, nullable=True)  # chỉ có ở role='assistant'
    citation_chunk_ids = Column(JSONB, nullable=True)  # ["uuid", ...] để khôi phục trích dẫn
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    __table_args__ = (Index("idx_messages_thread", "session_id", "clause_id", "created_at"),)
