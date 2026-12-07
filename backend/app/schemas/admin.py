
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr


class AdminAccountItemOut(BaseModel):
    id: UUID
    email: EmailStr
    role: str
    auth_provider: str
    is_active: bool
    created_at: datetime


class AdminAccountListOut(BaseModel):
    items: list[AdminAccountItemOut]
    page: int
    page_size: int
    total: int
    total_pages: int


class AdminAccountStatusUpdateIn(BaseModel):
    is_active: bool


class AdminAccountStatusOut(BaseModel):
    id: UUID
    is_active: bool
