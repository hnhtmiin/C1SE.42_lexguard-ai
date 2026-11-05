
"""Admin statistics API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_admin
from app.schemas.admin import AdminAccountListOut
from app.services import admin_account_service
from app.services import stats_service

from app.models.user import User, UserRole
from app.models.analysis import ContractType, SessionStatus
from app.schemas.analysis import AdminAnalysisListOut
from app.services import admin_analysis_service

from uuid import UUID

from app.models.legal import LawType
from app.schemas.legal import (
    AdminLegalSummaryOut,
    AdminLegalDocumentListOut,
    AdminLegalChunkListOut,
)
from app.services import admin_legal_service

router = APIRouter(prefix="/api/admin")


@router.get("/stats/overview")
def get_admin_stats_overview(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get anonymous analysis overview."""

    return stats_service.get_overview(db)


@router.get("/stats/risks")
def get_admin_stats_risks(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get clause counts grouped by risk level."""

    return stats_service.get_risks(db)


@router.get("/stats/contracts")
def get_admin_stats_contracts(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get analysis counts grouped by contract type."""

    return stats_service.get_contracts(db)


@router.get("/stats/trends")
def get_admin_stats_trends(
    period: str = Query(default="day"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get analysis trends grouped by day, week, or month."""

    if period not in {"day", "week", "month"}:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_PERIOD",
                "message": "Period must be day, week, or month.",
            },
        )

    return stats_service.get_trends(db, period)


@router.get("/stats/violations")
def get_admin_stats_violations(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get recorded violation counts grouped by category."""

    return stats_service.get_violations(db)

@router.get("/analyses", response_model=AdminAnalysisListOut)
def get_admin_analyses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    search: str | None = Query(default=None, max_length=100),
    status: SessionStatus | None = Query(default=None),
    contract_type: ContractType | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get paginated analysis sessions for administrators."""

    return admin_analysis_service.get_analyses(
        db,
        page=page,
        page_size=page_size,
        search=search,
        status=status.value if status else None,
        contract_type=contract_type.value if contract_type else None,
    )

@router.get("/accounts", response_model=AdminAccountListOut)
def get_admin_accounts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    search: str | None = Query(default=None, max_length=255),
    role: UserRole | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get paginated user accounts for administrators."""

    return admin_account_service.get_accounts(
        db,
        page=page,
        page_size=page_size,
        search=search,
        role=role,
        is_active=is_active,
    )

# ---------- ADMIN LEGAL CORPUS ----------

@router.get(
    "/legal-corpus/summary",
    response_model=AdminLegalSummaryOut,
)
def get_admin_legal_summary(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get legal corpus statistics."""

    return admin_legal_service.get_summary(db)


@router.get(
    "/legal-corpus/documents",
    response_model=AdminLegalDocumentListOut,
)
def get_admin_legal_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    search: str | None = Query(default=None, max_length=255),
    law_type: LawType | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get paginated legal documents."""

    return admin_legal_service.get_documents(
        db,
        page=page,
        page_size=page_size,
        search=search,
        law_type=law_type.value if law_type else None,
    )


@router.get(
    "/legal-corpus/documents/{document_id}/chunks",
    response_model=AdminLegalChunkListOut,
)
def get_admin_legal_document_chunks(
    document_id: UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    search: str | None = Query(default=None, max_length=255),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get legal chunks belonging to a legal document."""

    result = admin_legal_service.get_document_chunks(
        db,
        document_id=document_id,
        page=page,
        page_size=page_size,
        search=search,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "LEGAL_DOCUMENT_NOT_FOUND",
                "message": "Legal document was not found.",
            },
        )

    return result
