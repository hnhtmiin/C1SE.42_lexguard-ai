"""Schema cho Contract Generation và Contract Upload.

Nhóm API:
- GET /api/contract-templates
- POST /api/contracts/generate
- POST /api/contracts/upload
"""

from datetime import datetime
from typing import Any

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
# UPLOAD / LỊCH SỬ (từ nhánh Thanh)
# =========================================================

class ContractUploadResponse(BaseModel):
    session_id: str
    filename: str
    contract_type: str
    status: str
    message: str


class ContractSummary(BaseModel):
    id: str
    filename: str
    status: str  # ví dụ: 'HIGH RISK', 'LOW RISK', 'ANALYZING...'
    created_at: datetime


class RecentContractsResponse(BaseModel):
    success: bool
    data: list[ContractSummary]