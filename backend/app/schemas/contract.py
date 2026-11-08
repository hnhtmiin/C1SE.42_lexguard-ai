"""Schema cho Contract Generation và Contract Upload.

Nhóm API:
- GET /api/contract-templates
- POST /api/contracts/generate
- POST /api/contracts/upload
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ContractFieldOption(BaseModel):
    """Một lựa chọn của field dạng select."""

    value: str
    label: str


class ContractField(BaseModel):
    """Mô tả một field để Flutter dựng form động."""

    key: str
    label: str
    type: str
    required: bool = False

    max_length: int | None = None
    min: float | None = None
    max: float | None = None
    options: list[ContractFieldOption] | None = None


class ContractTemplate(BaseModel):
    """Thông tin một mẫu hợp đồng."""

    id: str
    name: str
    contract_type: str
    description: str
    fields: list[ContractField]


class ContractTemplateListResponse(BaseModel):
    """Response danh sách template."""

    items: list[ContractTemplate]


class GenerateContractRequest(BaseModel):
    """Request tạo hợp đồng từ template."""

    template_id: str = Field(min_length=1)
    contract_type: str = Field(min_length=1)
    data: dict[str, Any] = Field(default_factory=dict)


class GenerateContractResponse(BaseModel):
    """Response sau khi render hợp đồng."""

    session_id: str
    contract_type: str
    source_type: str
    status: str
    text: str
    expires_at: datetime


# =========================================================
# UPLOAD (nhóm 3) — API Contract 3.1 → 3.4
# =========================================================

class ContractUploadResponse(BaseModel):
    """Response 201 của POST /api/contracts/upload."""

    session_id: UUID
    filename: str
    extraction_method: str  # "pdf" | "docx" | "ocr"
    contract_type: str
    text: str
    ocr_confidence: float | None = None
    status: str
    expires_at: datetime


class ContractSessionResponse(BaseModel):
    """Response 200 của GET /api/contracts/{session_id}."""

    session_id: UUID
    contract_type: str
    status: str
    text: str
    created_at: datetime
    expires_at: datetime


class ContractTextUpdateRequest(BaseModel):
    """Request của PUT /api/contracts/{session_id}/text."""

    text: str


class ContractTextUpdateResponse(BaseModel):
    """Response 200 của PUT /api/contracts/{session_id}/text."""

    session_id: UUID
    text: str
    status: str
    updated_at: datetime


class ContractSummary(BaseModel):
    id: str
    filename: str
    status: str  # ví dụ: 'HIGH RISK', 'LOW RISK', 'ANALYZING...'
    created_at: datetime


class RecentContractsResponse(BaseModel):
    success: bool
    data: list[ContractSummary]