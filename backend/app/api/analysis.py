"""Nhóm 4 — Trạng thái/kết quả phân tích và xem điều luật."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError, error_response
from app.core.security import get_current_user_id
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.analysis import AnalysisResultOut, LegalChunkOut
from app.services.analysis_service import AnalysisService

router = APIRouter(prefix="/api", tags=["analysis"])


@router.get("/analysis/{session_id}", response_model=AnalysisResultOut)
def get_analysis(session_id: UUID, db: Session = Depends(get_db), user_id: UUID = Depends(get_current_user_id)):
    service = AnalysisService(AnalysisRepository(db))
    try:
        return service.get_analysis_result(session_id=session_id, user_id=user_id)
    except AppError as err:
        return error_response(err)


@router.get("/legal-chunks/{chunk_id}", response_model=LegalChunkOut)
def get_legal_chunk(chunk_id: UUID, db: Session = Depends(get_db), _: UUID = Depends(get_current_user_id)):
    service = AnalysisService(AnalysisRepository(db))
    try:
        return service.get_legal_chunk(chunk_id)
    except AppError as err:
        return error_response(err)


@router.post("/analysis/{session_id}/re-analyze", status_code=202)
def re_analyze(
    session_id: UUID,
    db: Session = Depends(get_db),
    user_id: UUID = Depends(get_current_user_id),
):
    service = AnalysisService(AnalysisRepository(db))
    try:
        return service.re_analyze(session_id=session_id, user_id=user_id)
    except AppError as err:
        return error_response(err)
