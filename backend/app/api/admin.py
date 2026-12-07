
"""Admin API endpoints for statistics, accounts, analyses, and legal corpus."""

from datetime import date
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_admin
from app.models.analysis import ContractType, SessionStatus
from app.models.legal import LawType
from app.models.user import User, UserRole
from app.schemas.admin import (
    AdminAccountListOut,
    AdminAccountStatusUpdateIn,
    AdminAccountStatusOut,
)
from app.schemas.analysis import AdminAnalysisListOut
from app.schemas.legal import (
    AdminLegalSummaryOut,
    AdminLegalDocumentListOut,
    AdminLegalChunkListOut,
    AdminLegalPreviewOut,
)
from app.services import (
    admin_account_service,
    admin_analysis_service,
    admin_legal_service,
    stats_service,
)
from app.services.legal_corpus_extraction_service import (
    extract_legal_corpus_file,
)
from app.services.legal_corpus_persistence_service import (
    LegalCorpusConflictError,
)
from app.services.legal_corpus_preview_service import (
    preview_legal_corpus,
)
from app.schemas.auth import (
    ChangePasswordRequest,
    MessageResponse,
    ProfileResponse,
    UpdateProfileRequest,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/admin")


# ---------- ADMIN STATISTICS ----------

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


# ---------- ADMIN ANALYSES ----------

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


# ---------- ADMIN ACCOUNTS ----------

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

@router.patch(
    "/accounts/{account_id}/status",
    response_model=AdminAccountStatusOut,
)
def update_admin_account_status(
    account_id: UUID,
    payload: AdminAccountStatusUpdateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Activate or deactivate a user account."""

    return admin_account_service.update_account_status(
        db,
        account_id=account_id,
        is_active=payload.is_active,
        current_admin_id=admin.id,
    )

# ---------- ADMIN SETTINGS ----------

@router.get(
    "/settings/profile",
    response_model=ProfileResponse,
)
def get_admin_settings_profile(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Get the current administrator's profile."""

    service = AuthService(db)

    return ProfileResponse(**service.get_profile(admin))


@router.put(
    "/settings/profile",
    response_model=ProfileResponse,
)
def update_admin_settings_profile(
    payload: UpdateProfileRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Update the current administrator's profile."""

    service = AuthService(db)

    try:
        profile = service.update_profile(
            user=admin,
            name=payload.name,
            gender=payload.gender,
            birth_date=payload.birth_date,
        )

        return ProfileResponse(**profile)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update administrator profile.",
        ) from exc


@router.patch(
    "/settings/password",
    response_model=MessageResponse,
)
def change_admin_settings_password(
    payload: ChangePasswordRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Change the current administrator's password."""

    service = AuthService(db)

    try:
        service.change_password(
            user=admin,
            current_password=payload.current_password,
            new_password=payload.new_password,
        )

        return MessageResponse(
            message="Administrator password changed successfully."
        )

    except ValueError as exc:
        error_code = str(exc)

        errors = {
            "GOOGLE_ACCOUNT_PASSWORD_UNAVAILABLE": (
                400,
                "Google accounts cannot change passwords here.",
            ),
            "PASSWORD_NOT_AVAILABLE": (
                400,
                "Password is not available for this account.",
            ),
            "INVALID_CURRENT_PASSWORD": (
                401,
                "Current password is incorrect.",
            ),
        }

        if error_code in errors:
            status_code, message = errors[error_code]
            raise HTTPException(
                status_code=status_code,
                detail=message,
            ) from exc

        raise HTTPException(
            status_code=400,
            detail=error_code,
        ) from exc

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to change administrator password.",
        ) from exc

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


@router.post(
    "/legal-corpus/preview",
    response_model=AdminLegalPreviewOut,
)
async def preview_admin_legal_corpus(
    file: UploadFile = File(...),
    title: str = Form(..., min_length=1, max_length=255),
    law_type: LawType = Form(...),
    version: str = Form(..., min_length=1, max_length=50),
    effective_date: date | None = Form(default=None),
    source: str | None = Form(default=None, max_length=255),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Extract, validate, and compare a legal document without writing data."""

    title = title.strip()
    version = version.strip()
    source = source.strip() if source else None

    if not title:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_LEGAL_TITLE",
                "message": "Legal document title must not be empty.",
            },
        )

    if not version:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_LEGAL_VERSION",
                "message": "Legal document version must not be empty.",
            },
        )

    if source == "":
        source = None

    if file.filename is None:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "MISSING_FILENAME",
                "message": "An uploaded filename is required.",
            },
        )

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024

    try:
        file_data = await file.read(max_bytes + 1)

        extraction = extract_legal_corpus_file(
            file.filename,
            file_data,
        )

        try:
            result = preview_legal_corpus(
                db,
                filename=extraction.filename,
                file_type=extraction.file_type,
                title=title,
                law_type=law_type.value,
                version=version,
                effective_date=effective_date,
                source=source,
                articles=extraction.chunks,
                appendices=extraction.appendices,
                warnings=extraction.warnings,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "LEGAL_CORPUS_CONFLICT",
                    "message": str(exc),
                },
            ) from exc

        return result

    finally:
        await file.close()


@router.post("/legal-corpus/save")
async def save_admin_legal_corpus(
    file: UploadFile = File(...),
    title: str = Form(..., min_length=1, max_length=255),
    law_type: LawType = Form(...),
    version: str = Form(..., min_length=1, max_length=50),
    mode: str = Form(...),
    effective_date: date | None = Form(default=None),
    source: str | None = Form(default=None, max_length=255),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Extract and save a legal document to PostgreSQL only."""

    title = title.strip()
    version = version.strip()
    source = source.strip() if source else None

    if not title:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_LEGAL_TITLE",
                "message": "Legal document title must not be empty.",
            },
        )

    if not version:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_LEGAL_VERSION",
                "message": "Legal document version must not be empty.",
            },
        )

    if mode not in {"add", "replace"}:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_SAVE_MODE",
                "message": "Mode must be 'add' or 'replace'.",
            },
        )

    if file.filename is None:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "MISSING_FILENAME",
                "message": "An uploaded filename is required.",
            },
        )

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024

    try:
        file_data = await file.read(max_bytes + 1)

        extraction = extract_legal_corpus_file(
            file.filename,
            file_data,
        )

        document_data = {
            "title": title,
            "law_type": law_type.value,
            "version": version,
            "effective_date": effective_date,
            "source": source,
            "articles": extraction.chunks,
            "appendices": extraction.appendices,
        }

        try:
            result = admin_legal_service.save_legal_document(
                db,
                document_data,
                mode=mode,
            )

        except LegalCorpusConflictError as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "LEGAL_CORPUS_CONFLICT",
                    "message": str(exc),
                },
            ) from exc

        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "INVALID_LEGAL_CORPUS",
                    "message": str(exc),
                },
            ) from exc

        except IntegrityError as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "LEGAL_CORPUS_DATABASE_CONFLICT",
                    "message": (
                        "Database conflict while saving the legal document. "
                        "Please refresh and try again."
                    ),
                },
            ) from exc

        return {
            **result,
            "filename": extraction.filename,
            "file_type": extraction.file_type,
            "warnings": extraction.warnings,
        }

    finally:
        await file.close()
