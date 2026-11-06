
"""Pydantic schemas for Admin Legal Corpus management."""

from datetime import date
from uuid import UUID

from pydantic import BaseModel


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
