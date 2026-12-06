"""Nhóm 6 — Lịch sử cá nhân: danh sách, đặt tên riêng, xoá, tổng quan."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy.orm import Session

from app.api.contracts import get_current_user
from app.core.database import get_db
from app.models.analysis import ContractType
from app.models.stats import AnalysisHistory
from app.models.user import User
from app.repositories.history_repository import HistoryRepository


router = APIRouter()


class HistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    label: str | None
    contract_type: ContractType | None
    risk_high_count: int
    risk_medium_count: int
    risk_low_count: int
    insufficient_count: int
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def with_timezone(cls, value: datetime) -> datetime:
        return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


class HistoryPage(BaseModel):
    items: list[HistoryItem]
    page: int
    page_size: int
    total: int


class HistorySummary(BaseModel):
    total_analyses: int
    total_high: int
    total_medium: int
    total_low: int
    total_insufficient: int
    by_contract_type: dict[ContractType, int]


class RenameHistoryRequest(BaseModel):
    label: str


def owned_entry(repo: HistoryRepository, entry_id: UUID, user: User) -> AnalysisHistory:
    entry = repo.get(entry_id, lock=True)
    if entry is None:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Không tìm thấy mục lịch sử."})
    if entry.user_id != user.id:
        raise HTTPException(403, detail={"code": "FORBIDDEN", "message": "Bạn không có quyền sửa mục lịch sử này."})
    return entry


@router.get("", response_model=HistoryPage)
def list_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    contract_type: ContractType | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items, total = HistoryRepository(db).list_page(user.id, contract_type, page, page_size)
    return {"items": items, "page": page, "page_size": page_size, "total": total}


@router.get("/summary", response_model=HistorySummary)
def history_summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return HistoryRepository(db).summary(user.id)


@router.patch("/{entry_id}", response_model=HistoryItem)
def rename_history(
    entry_id: UUID,
    request: RenameHistoryRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if len(request.label) > 255:
        raise HTTPException(400, detail={"code": "VALIDATION_ERROR", "message": "Nhãn tối đa 255 ký tự."})
    repo = HistoryRepository(db)
    return repo.rename(owned_entry(repo, entry_id, user), request.label.strip() or None)


@router.delete("/{entry_id}", status_code=204)
def delete_history(entry_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    repo = HistoryRepository(db)
    repo.delete(owned_entry(repo, entry_id, user))
    return Response(status_code=204)
