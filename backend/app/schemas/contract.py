
"""Pydantic schemas for contract generation and contract sessions."""

from datetime import datetime
from typing import Any
from uuid import UUID
from typing import Any, Literal

from pydantic import BaseModel, Field


class ContractFieldOption(BaseModel):
    value: str
    label: str


class ContractField(BaseModel):
    """Metadata used by Flutter to render a dynamic contract form."""

    key: str
    label: str
    type: str
    required: bool = False
    max_length: int | None = None
    min: float | None = None
    max: float | None = None
    options: list[ContractFieldOption] | None = None


class ContractTemplate(BaseModel):
    id: str
    name: str
    contract_type: str
    description: str
    fields: list[ContractField]


class ContractTemplateListResponse(BaseModel):
    items: list[ContractTemplate]


class GenerateContractRequest(BaseModel):
    """Request used to render a draft without persisting it."""

    template_id: str = Field(min_length=1)
    contract_type: str = Field(min_length=1)
    data: dict[str, Any] = Field(default_factory=dict)


class GenerateContractResponse(BaseModel):
    """Generated draft response; intentionally contains no session ID."""

    contract_type: str
    text: str


class AnalyzeDraftRequest(BaseModel):
    """A reviewed draft submitted only when the user starts risk analysis."""

    contract_type: str = Field(min_length=1)
    text: str = Field(min_length=1)

class ExportContractPdfRequest(BaseModel):
    """Request to export the current contract draft as PDF."""

    contract_type: Literal["labor", "lease"]
    text: str = Field(min_length=1)

# Existing Upload / History session response models are kept unchanged.
class OCRReviewOut(BaseModel):
    needs_review: bool
    retake_suggested: bool
    quality: list[str]
    fields: list[str]


class ContractUploadResponse(BaseModel):
    session_id: UUID
    filename: str
    extraction_method: str
    contract_type: str
    text: str
    ocr_confidence: float | None = None
    ocr_review: OCRReviewOut | None = None
    status: str
    expires_at: datetime


class ContractSessionResponse(BaseModel):
    session_id: UUID
    contract_type: str
    status: str
    text: str
    created_at: datetime
    expires_at: datetime


class ContractTextUpdateRequest(BaseModel):
    text: str


class ContractTextUpdateResponse(BaseModel):
    session_id: UUID
    text: str
    status: str
    updated_at: datetime


class ContractSummary(BaseModel):
    id: str
    filename: str
    status: str
    created_at: datetime


class RecentContractsResponse(BaseModel):
    success: bool
    data: list[ContractSummary]
