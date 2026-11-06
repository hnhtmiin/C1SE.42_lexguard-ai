"""Schema kết quả phân tích + chat theo điều khoản."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ErrorPayload(BaseModel):
    code: str
    message: str


class CitationOut(BaseModel):
    legal_chunk_id: UUID
    law: str
    article: str
    quote: str


class ClauseOut(BaseModel):
    clause_id: UUID
    clause_no: int | None
    content: str
    assessment_status: str
    risk_level: str | None
    is_violation: bool | None
    reason: str
    confidence: float | None
    citations: list[CitationOut]


class SummaryOut(BaseModel):
    total_clauses: int
    high: int
    medium: int
    low: int
    insufficient: int


class AnalysisResultOut(BaseModel):
    session_id: UUID
    contract_type: str | None = None
    status: str
    summary: SummaryOut | None = None
    processing_time_ms: int | None = None
    clauses: list[ClauseOut] = Field(default_factory=list)
    error: ErrorPayload | None = None


class AnalyzeAcceptedOut(BaseModel):
    """Response 202 của POST /api/contracts/{session_id}/analyze (API Contract 4.1)."""

    session_id: UUID
    status: str


class ChatAskRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatReplyOut(BaseModel):
    message_id: UUID
    answer_status: str
    answer: str
    citations: list[CitationOut] = Field(default_factory=list)
    remaining_questions: int


class ChatMessageOut(BaseModel):
    id: UUID
    role: str
    content: str
    answer_status: str | None = None
    citations: list[CitationOut] = Field(default_factory=list)
    created_at: datetime


class ChatMessagesPageOut(BaseModel):
    session_id: UUID
    clause_id: UUID
    remaining_questions: int
    page: int
    page_size: int
    total: int
    items: list[ChatMessageOut]


class LegalChunkOut(BaseModel):
    id: UUID
    law: str
    law_type: str
    chapter: str | None = None
    article_number: str
    title: str | None = None
    content: str
    effective_date: str | None = None
    source: str | None = None

class AdminAnalysisItemOut(BaseModel):
    session_id: UUID
    contract_type: str
    source_type: str
    status: str
    created_at: datetime
    completed_at: datetime | None = None
    total_clauses: int
    high_risk: int
    medium_risk: int
    low_risk: int


class AdminAnalysisListOut(BaseModel):
    items: list[AdminAnalysisItemOut]
    page: int
    page_size: int
    total: int
    total_pages: int