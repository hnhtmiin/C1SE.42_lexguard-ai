"""Bảng analysis_history, analysis_stats."""
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.analysis import ContractTypeEnum, RiskLevelEnum
from app.models.legal import LawTypeEnum


class AnalysisHistory(Base):
    """Lịch sử phân tích riêng của từng user — tên riêng + số liệu tóm tắt, KHÔNG có nội dung điều khoản."""

    __tablename__ = "analysis_history"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    label = Column(String(255), nullable=True)  # tên riêng do user đặt (có thể để trống)
    contract_type = Column(ContractTypeEnum, nullable=True)
    risk_high_count = Column(Integer, nullable=False, server_default="0")
    risk_medium_count = Column(Integer, nullable=False, server_default="0")
    risk_low_count = Column(Integer, nullable=False, server_default="0")
    insufficient_count = Column(Integer, nullable=False, server_default="0")  # số điều khoản "Không đủ căn cứ"
    created_at = Column(DateTime, nullable=False, server_default=func.now())


class AnalysisStats(Base):
    """Số liệu thống kê ẩn danh cho admin — KHÔNG FK tới user/session."""

    __tablename__ = "analysis_stats"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    anonymous_analysis_id = Column(UUID(as_uuid=True), nullable=False)  # nhóm các dòng cùng một lượt phân tích
    contract_type = Column(ContractTypeEnum, nullable=True)
    law_type = Column(LawTypeEnum, nullable=True)
    violation_category = Column(String(100), nullable=True)
    risk_level = Column(RiskLevelEnum, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
