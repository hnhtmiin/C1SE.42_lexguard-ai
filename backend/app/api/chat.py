"""Nhóm 5 — Hỏi thêm về điều khoản và khôi phục hội thoại (tính năng mở rộng)."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError, error_response
from app.core.security import get_current_user_id
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.analysis import ChatAskRequest, ChatMessagesPageOut, ChatReplyOut
from app.services.chat_service import ChatService

router = APIRouter(prefix="/api", tags=["chat"])


@router.post(
    "/analysis/{session_id}/clauses/{clause_id}/chat",
    response_model=ChatReplyOut,
)
def ask_clause_chat(
    session_id: UUID,
    clause_id: UUID,
    payload: ChatAskRequest,
    db: Session = Depends(get_db),
    user_id: UUID = Depends(get_current_user_id),
):
    service = ChatService(AnalysisRepository(db))
    try:
        return service.send_message(
            session_id=session_id,
            clause_id=clause_id,
            user_id=user_id,
            message=payload.message,
        )
    except AppError as err:
        return error_response(err)


@router.get(
    "/analysis/{session_id}/clauses/{clause_id}/messages",
    response_model=ChatMessagesPageOut,
)
def get_clause_messages(
    session_id: UUID,
    clause_id: UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user_id: UUID = Depends(get_current_user_id),
):
    service = ChatService(AnalysisRepository(db))
    try:
        return service.get_messages(
            session_id=session_id,
            clause_id=clause_id,
            user_id=user_id,
            page=page,
            page_size=page_size,
        )
    except AppError as err:
        return error_response(err)
