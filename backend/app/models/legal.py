
"""Models for legal documents, articles, and appendices."""

import enum

from sqlalchemy import Boolean, Column, Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.core.database import Base


class LawType(str, enum.Enum):
    labor = "labor"
    civil = "civil"
    housing = "housing"


LawTypeEnum = SAEnum(LawType, name="law_type")


class LegalDocument(Base):
    """A legal document, representing one version of a law."""

    __tablename__ = "legal_documents"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    title = Column(String(255), nullable=False)
    law_type = Column(LawTypeEnum, nullable=False)
    version = Column(String(50), nullable=True)
    effective_date = Column(Date, nullable=True)
    source = Column(String(255), nullable=True)

    # Phase 1 metadata (nullable: old records backfilled by migration 0007).
    document_code = Column(String(50), nullable=True)
    document_type = Column(String(20), nullable=True)
    issuing_body = Column(String(255), nullable=True)
    effective_from = Column(Date, nullable=True)
    effective_to = Column(Date, nullable=True)
    status = Column(String(20), nullable=True)
    amended_by = Column(String(50), nullable=True)
    replaced_by = Column(String(50), nullable=True)
    source_url = Column(String(500), nullable=True)


class LegalChunk(Base):
    """An article chunk used by the existing legal retrieval pipeline."""

    __tablename__ = "legal_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    legal_document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("legal_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    chapter = Column(String(100), nullable=True)
    article_number = Column(String(50), nullable=False)
    title = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    law_title_snapshot = Column(String(255), nullable=True)

    article_no = Column(Integer, nullable=True)
    is_substantive = Column(Boolean, nullable=False, default=True, server_default="true")
    parent_article = Column(String(50), nullable=True)

    __table_args__ = (
        Index("idx_chunks_article", "legal_document_id", "article_number"),
    )


class LegalAppendix(Base):
    """An appendix stored separately from article chunks and RAG data."""

    __tablename__ = "legal_appendices"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    legal_document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("legal_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    appendix_number = Column(String(50), nullable=False)
    title = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    law_title_snapshot = Column(String(255), nullable=True)

    __table_args__ = (
        Index(
            "idx_legal_appendices_document_number",
            "legal_document_id",
            "appendix_number",
        ),
    )
