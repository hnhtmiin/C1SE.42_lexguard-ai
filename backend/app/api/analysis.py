
"""Nhóm 4 — Trạng thái/kết quả phân tích và xem điều luật."""
from __future__ import annotations

from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Response,
)
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError, error_response
from app.core.security import get_current_user_id
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.analysis import AnalysisResultOut, AnalyzeAcceptedOut, LegalChunkOut
from app.services.analysis_service import AnalysisService, run_analysis
from app.services.report_service import (
    PDFFontNotFoundError,
    generate_analysis_report_pdf,
)

router = APIRouter(prefix="/api", tags=["analysis"])


@router.post(
    "/contracts/{session_id}/analyze",
    response_model=AnalyzeAcceptedOut,
    status_code=202,
)
def start_analysis(
    session_id: UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user_id: UUID = Depends(get_current_user_id),
):
    """Bắt đầu phân tích phiên (API Contract 4.1) — trả 202 rồi app poll GET /analysis/{id}."""
    service = AnalysisService(AnalysisRepository(db))
    try:
        accepted = service.start_analysis(
            session_id=session_id,
            user_id=user_id,
        )
    except AppError as err:
        return error_response(err)

    background_tasks.add_task(run_analysis, session_id)
    return accepted


@router.get("/analysis/{session_id}", response_model=AnalysisResultOut)
def get_analysis(
    session_id: UUID,
    db: Session = Depends(get_db),
    user_id: UUID = Depends(get_current_user_id),
):
    service = AnalysisService(AnalysisRepository(db))
    try:
        return service.get_analysis_result(
            session_id=session_id,
            user_id=user_id,
        )
    except AppError as err:
        return error_response(err)


@router.get("/legal-chunks/{chunk_id}", response_model=LegalChunkOut)
def get_legal_chunk(
    chunk_id: UUID,
    db: Session = Depends(get_db),
    _: UUID = Depends(get_current_user_id),
):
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
        return service.re_analyze(
            session_id=session_id,
            user_id=user_id,
        )
    except AppError as err:
        return error_response(err)


@router.get("/analysis/{session_id}/report.pdf")
def export_analysis_report(
    session_id: UUID,
    db: Session = Depends(get_db),
    user_id: UUID = Depends(get_current_user_id),
):
    """Xuất báo cáo phân tích rủi ro hợp đồng dưới dạng PDF."""

    service = AnalysisService(AnalysisRepository(db))

    try:
        # Kiểm tra quyền sở hữu và thời hạn session thông qua service hiện tại.
        result = service.get_analysis_result(
            session_id=session_id,
            user_id=user_id,
        )

        # Chỉ xuất PDF khi phiên đã hoàn tất.
        if result.status != "completed":
            raise HTTPException(
                status_code=409,
                detail="Chỉ xuất báo cáo khi phân tích đã hoàn tất.",
            )

        pdf_bytes = generate_analysis_report_pdf(result)
    except PDFFontNotFoundError as err:
        raise HTTPException(
            status_code=503,
            detail="Dịch vụ xuất PDF hiện chưa được cấu hình font hỗ trợ tiếng Việt.",
    ) from err
    except AppError as err:
        return error_response(err)

    except ValueError as err:
        raise HTTPException(
            status_code=409,
            detail=str(err),
        ) from err

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="lexguard-analysis-{session_id}.pdf"'
            ),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
