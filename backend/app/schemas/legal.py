
"""Pydantic schemas for Admin Legal Corpus management."""

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class AdminLegalSummaryOut(BaseModel):
    total_documents: int
    total_chunks: int
    labor_documents: int
    civil_documents: int


class AdminLegalDocumentItemOut(BaseModel):
    id: UUID
    title: str
    law_type: str
    version: str | None = None
    effective_date: date | None = None
    source: str | None = None
    total_chunks: int


class AdminLegalDocumentListOut(BaseModel):
    items: list[AdminLegalDocumentItemOut]
    page: int
    page_size: int
    total: int
    total_pages: int


class AdminLegalChunkItemOut(BaseModel):
    id: UUID
    legal_document_id: UUID
    chapter: str | None = None
    article_number: str
    title: str | None = None
    content: str


class AdminLegalChunkListOut(BaseModel):
    items: list[AdminLegalChunkItemOut]
    page: int
    page_size: int
    total: int
    total_pages: int


class AdminLegalPreviewArticleOut(BaseModel):
    chapter: str | None = None
    article_number: str
    title: str
    content: str


class AdminLegalPreviewAppendixOut(BaseModel):
    appendix_number: str
    title: str | None = None
    content: str


class AdminLegalPreviewCountsOut(BaseModel):
    # Article comparison
    them: int = 0
    cap_nhat: int = 0
    khong_doi: int = 0
    xoa: int = 0

    # Appendix comparison
    phu_luc_them: int = 0
    phu_luc_cap_nhat: int = 0
    phu_luc_khong_doi: int = 0
    phu_luc_xoa: int = 0


class AdminLegalPreviewOut(BaseModel):
    filename: str
    file_type: str

    title: str
    law_type: str
    version: str
    effective_date: date | None = None
    source: str | None = None

    total_articles: int
    total_chunks: int

    articles: list[AdminLegalPreviewArticleOut]

    # Additive fields: existing callers may omit appendix data.
    total_appendices: int = 0
    appendices: list[AdminLegalPreviewAppendixOut] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)

    version_exists: bool
    suggested_action: Literal["add", "replace"]

    changes: AdminLegalPreviewCountsOut
