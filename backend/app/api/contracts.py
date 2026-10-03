"""Nhóm Contract Generation.

- GET /api/contract-templates
- POST /api/contracts/generate
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User
from app.schemas.contract import (
    ContractTemplateListResponse,
    GenerateContractRequest,
    GenerateContractResponse,
)
from app.services.contract_service import ContractService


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
            headers={"WWW-Authenticate": "Bearer"},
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