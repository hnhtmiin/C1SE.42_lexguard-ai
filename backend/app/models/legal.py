"""Bảng legal_documents, legal_chunks — nội dung gốc điều luật.
KHÔNG có cột vector/embedding ở đây: vector nằm trong FAISS (backend/data/*.faiss),
quan hệ dẫn chiếu nằm trong Neo4j (node Article). Cả hai liên kết ngược về
đây qua chunk_id = legal_chunks.id. Chi tiết: docs/thiet-ke/GRAPHRAG_SPEC.md mục 2.
"""
import enum

from sqlalchemy import Boolean, Column, Date, ForeignKey, Index, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.core.database import Base


class LawType(str, enum.Enum):
    labor = "labor"
    civil = "civil"


LawTypeEnum = SAEnum(LawType, name="law_type")


class LegalDocument(Base):
    """Danh mục văn bản luật — mỗi dòng là MỘT bộ luật (không phải từng điều)."""

    __tablename__ = "legal_documents"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    title = Column(String(255), nullable=False)
    law_type = Column(LawTypeEnum, nullable=False)
    version = Column(String(50), nullable=True)
    effective_date = Column(Date, nullable=True)
    source = Column(String(255), nullable=True)


class LegalChunk(Base):
    """Từng điều luật đã cắt nhỏ — "trái tim" của RAG."""

    __tablename__ = "legal_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    legal_document_id = Column(
        UUID(as_uuid=True), ForeignKey("legal_documents.id", ondelete="CASCADE"), nullable=False
    )
    chapter = Column(String(100), nullable=True)
    article_number = Column(String(50), nullable=False)
    title = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    # KHÔNG có cột vector: embedding nằm trong chỉ mục FAISS (file .faiss),
    # liên kết ngược về dòng này qua cột id.

    __table_args__ = (Index("idx_chunks_article", "legal_document_id", "article_number"),)

    
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    law_title_snapshot = Column(
        String(255),
        nullable=True,
    )
