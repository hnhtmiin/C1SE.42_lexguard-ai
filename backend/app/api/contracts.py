"""Nhóm Contract Generation + Upload.

- GET /api/contract-templates
- POST /api/contracts/generate
- POST /api/contracts/upload          (API Contract 3.1)
- GET /api/contracts/{session_id}     (3.2)
- PUT /api/contracts/{session_id}/text (3.3)
- DELETE /api/contracts/{session_id}  (3.4)
"""

from typing import Literal
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.database import get_db
from app.core.errors import AppError, error_response
from app.core.security import decode_access_token
from app.models.user import User
from app.models.analysis import ContractType, SourceType
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.contract import (
    ContractSessionResponse,
    ContractTemplateListResponse,
    ContractTextUpdateRequest,
    ContractTextUpdateResponse,
    ContractUploadResponse,
    GenerateContractRequest,
    GenerateContractResponse,
    AnalyzeDraftRequest,
    ExportContractPdfRequest,
)
from app.services.analysis_service import AnalysisService
from app.services.contract_service import ContractService
from app.services.extraction_service import GIOI_HAN_BYTE
from app.services.contract_pdf_service import generate_contract_pdf
from app.services.report_service import PDFFontNotFoundError

router = APIRouter()

# Dùng Bearer Token trực tiếp thay vì OAuth2 Password Flow.
#
# Lý do:
# /api/auth/login của project nhận JSON:
# {
#     "email": "...",
#     "password": "..."
# }
#
# nên không tương thích với OAuth2PasswordBearer,
# vốn yêu cầu username/password dạng OAuth2 form.
security = HTTPBearer(
    auto_error=True,
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    """Lấy user hiện tại từ Access Token."""

    token = credentials.credentials

    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token không hợp lệ hoặc đã hết hạn.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token không chứa user hợp lệ.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Không tìm thấy tài khoản.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị vô hiệu hóa.",
        )

    return user


@router.get(
    "/contract-templates",
    response_model=ContractTemplateListResponse,
)
def get_contract_templates(
    contract_type: str | None = None,
    _: User = Depends(get_current_user),
):
    """Lấy danh sách template để Flutter dựng form."""

    allowed_types = {
        "labor",
        "lease",
    }

    if (
        contract_type is not None
        and contract_type not in allowed_types
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="contract_type không hợp lệ.",
        )

    templates = ContractService.get_templates(
        contract_type=contract_type,
    )

    return ContractTemplateListResponse(
        items=templates,
    )


@router.post(
    "/contracts/generate",
    response_model=GenerateContractResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_contract(
    request: GenerateContractRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Tạo hợp đồng từ template và dữ liệu user nhập."""

    service = ContractService(db)

    try:
        return service.generate(
            user_id=user.id,
            request=request,
        )

    except ValueError as exc:
        error_code = str(exc)

        if error_code == "TEMPLATE_NOT_FOUND":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy mẫu hợp đồng.",
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_code,
        )

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )


@router.post(
    "/contracts/analyze-draft",
    response_model=ContractSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_generated_draft_session(
    request: AnalyzeDraftRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Chỉ tạo phiên khi người dùng xác nhận Check for risks."""

    if not request.text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nội dung hợp đồng không được để trống.",
        )

    try:
        contract_type = ContractType(request.contract_type)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Loại hợp đồng không hợp lệ.",
        )

    session = AnalysisRepository(db).create_session(
        user_id=user.id,
        contract_type=contract_type,
        source_type=SourceType.generated,
        working_text=request.text,
    )

    return ContractSessionResponse(
        session_id=session.id,
        contract_type=session.contract_type.value,
        status=session.status.value,
        text=session.working_text or "",
        created_at=session.created_at,
        expires_at=session.expires_at,
    )


# =========================================================
# UPLOAD (API Contract nhóm 3)
# =========================================================


@router.post(
    "/contracts/upload",
    response_model=ContractUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_contract(
    file: UploadFile = File(...),
    contract_type: str = Form(...),
    upload_source: Literal["file", "photo_scan"] = Form("file"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Nhận tệp + trích xuất văn bản ngay trong request này rồi tạo phiên phân tích."""

    service = AnalysisService(AnalysisRepository(db))

    try:
        return await run_in_threadpool(
            service.upload_contract,
            user_id=user.id,
            contract_type=contract_type,
            filename=file.filename or "",
            data=await file.read(-1 if upload_source == "photo_scan" else GIOI_HAN_BYTE + 1),
            photo_scan=upload_source == "photo_scan",
        )
    except AppError as err:
        return error_response(err)


@router.get("/contracts/{session_id}", response_model=ContractSessionResponse)
def get_contract_session(
    session_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Lấy lại văn bản + trạng thái phiên (app bị tắt giữa chừng vẫn nối lại được)."""

    service = AnalysisService(AnalysisRepository(db))

    try:
        return service.get_contract_session(session_id=session_id, user_id=user.id)
    except AppError as err:
        return error_response(err)


@router.put("/contracts/{session_id}/text", response_model=ContractTextUpdateResponse)
def update_contract_text(
    session_id: UUID,
    request: ContractTextUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """User sửa lại văn bản OCR trước khi phân tích — ghi đè working_text."""

    service = AnalysisService(AnalysisRepository(db))

    try:
        return service.update_contract_text(
            session_id=session_id,
            user_id=user.id,
            text=request.text,
        )
    except AppError as err:
        return error_response(err)


@router.delete("/contracts/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contract_session(
    session_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Huỷ phiên; điều khoản + trích dẫn của phiên bị xoá theo."""

    service = AnalysisService(AnalysisRepository(db))

    try:
        service.delete_contract_session(session_id=session_id, user_id=user.id)
    except AppError as err:
        return error_response(err)


# =========================================================
# EXPORT GENERATED CONTRACT PDF
# =========================================================


@router.post("/contracts/export-pdf")
def export_contract_pdf(
    request: ExportContractPdfRequest,
    user: User = Depends(get_current_user),
):
    """Export the current generated or edited contract as PDF."""

    try:
        pdf_bytes = generate_contract_pdf(
            contract_type=request.contract_type,
            text=request.text,
        )
    except PDFFontNotFoundError as err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PDF font configuration is unavailable.",
        ) from err
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(err),
        ) from err

    filename = (
        "lexguard-labor-contract.pdf"
        if request.contract_type == "labor"
        else "lexguard-lease-contract.pdf"
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
