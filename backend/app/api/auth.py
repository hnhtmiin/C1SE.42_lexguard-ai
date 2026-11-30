"""Nhóm 1 — Xác thực: register, login, google, password reset, logout, me, delete."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    GoogleLoginRequest,
    LoginRequest,
    MessageResponse,
    ProfileResponse,
    RefreshRequest,
    RefreshResponse,
    RegisterRequest,
    RegisterResponse,
    ResetPasswordRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserResponse,
    VerifyResetOtpRequest,
)
from app.services.auth_service import AuthError, AuthService


router = APIRouter()

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    """
    Xác thực Bearer access token và trả về user hiện tại.

    Flutter không cần gửi user_id/email.
    User được xác định từ claim `sub` trong JWT.
    """

    token = credentials.credentials

    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token không hợp lệ hoặc đã hết hạn.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token không chứa thông tin người dùng.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    service = AuthService(db)

    try:
        return service.get_current_user(user_id)

    except ValueError as exc:
        error_code = str(exc)

        if error_code == "USER_NOT_FOUND":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Tài khoản không tồn tại.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if error_code == "FORBIDDEN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tài khoản đã bị vô hiệu hóa.",
            )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Không thể xác thực tài khoản.",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db),
):
    service = AuthService(db)

    try:
        user = service.register(request)
    except ValueError as exc:
        if str(exc) == "EMAIL_ALREADY_EXISTS":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email đã được sử dụng.",
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    return RegisterResponse(
        id=str(user.id),
        email=user.email,
        role=user.role.value,
        message="Đăng ký tài khoản thành công.",
    )


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    service = AuthService(db)

    try:
        result = service.login(request)
    except ValueError as exc:
        error_code = str(exc)

        if error_code == "INVALID_CREDENTIALS":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email hoặc mật khẩu không chính xác.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if error_code == "FORBIDDEN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tài khoản đã bị vô hiệu hóa.",
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_code,
        )

    user = result["user"]

    return TokenResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        token_type="bearer",
        expires_in=result["expires_in"],
        user=UserResponse(
            id=str(user.id),
            email=user.email,
            auth_provider=user.auth_provider.value,
            role=user.role.value,
            is_active=user.is_active,
            created_at=user.created_at.isoformat() if user.created_at else "",
        ),
    )


@router.post(
    "/refresh",
    response_model=RefreshResponse,
)
def refresh(
    request: RefreshRequest,
    db: Session = Depends(get_db),
):
    service = AuthService(db)

    try:
        result = service.refresh_access_token(request.refresh_token)
    except AuthError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": {},
                }
            },
        )

    return RefreshResponse(
        access_token=result["access_token"],
        expires_in=result["expires_in"],
    )


@router.post(
    "/google",
    response_model=TokenResponse,
)
def google_login(
    request: GoogleLoginRequest,
    db: Session = Depends(get_db),
):
    service = AuthService(db)

    try:
        result = service.google_login(request.id_token)
    except ValueError as exc:
        error_code = str(exc)

        errors = {
            "INVALID_GOOGLE_TOKEN": (
                status.HTTP_401_UNAUTHORIZED,
                "Google ID token không hợp lệ hoặc đã hết hạn.",
            ),
            "GOOGLE_EMAIL_NOT_FOUND": (
                status.HTTP_401_UNAUTHORIZED,
                "Không lấy được email từ tài khoản Google.",
            ),
            "GOOGLE_EMAIL_NOT_VERIFIED": (
                status.HTTP_401_UNAUTHORIZED,
                "Email Google chưa được xác thực.",
            ),
            "GOOGLE_EMAIL_ALREADY_EXISTS": (
                status.HTTP_409_CONFLICT,
                "Email Google đã tồn tại dưới dạng tài khoản đăng ký bằng email và mật khẩu.",
            ),
            "GOOGLE_ACCOUNT_ALREADY_EXISTS": (
                status.HTTP_409_CONFLICT,
                "Tài khoản Google đã tồn tại.",
            ),
            "GOOGLE_AUTH_NOT_CONFIGURED": (
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                "Google Login chưa được cấu hình trên Backend.",
            ),
            "FORBIDDEN": (
                status.HTTP_403_FORBIDDEN,
                "Tài khoản đã bị vô hiệu hóa.",
            ),
        }

        if error_code in errors:
            code, message = errors[error_code]
            raise HTTPException(status_code=code, detail=message)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_code,
        )

    user = result["user"]

    return TokenResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        token_type="bearer",
        expires_in=result["expires_in"],
        user=UserResponse(
            id=str(user.id),
            email=user.email,
            auth_provider=user.auth_provider.value,
            role=user.role.value,
            is_active=user.is_active,
            created_at=user.created_at.isoformat() if user.created_at else "",
        ),
    )

@router.post("/forgot-password", response_model=MessageResponse, status_code=200)
def forgot_password(
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    service = AuthService(db)
    service.request_password_reset(payload.email, background_tasks=background_tasks)
    return MessageResponse(
        message="Nếu email tồn tại, chúng tôi đã gửi mã xác nhận đặt lại mật khẩu."
    )


@router.post(
    "/reset-password",
    status_code=status.HTTP_204_NO_CONTENT,
)
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    service = AuthService(db)

    try:
        service.reset_password(
            payload.email,
            payload.code,
            payload.new_password,
        )
    except AuthError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": {},
                }
            },
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/verify-reset-otp",
    status_code=status.HTTP_204_NO_CONTENT,
)
def verify_reset_otp(
    payload: VerifyResetOtpRequest,
    db: Session = Depends(get_db),
):
    service = AuthService(db)

    try:
        service.verify_reset_otp(
            payload.email,
            payload.code,
        )
    except AuthError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": {},
                }
            },
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_me(
    user=Depends(get_current_user),
):
    """Lấy thông tin tài khoản hiện tại."""

    return UserResponse(
        id=str(user.id),
        email=user.email,
        auth_provider=user.auth_provider.value,
        role=user.role.value,
        is_active=user.is_active,
        created_at=user.created_at.isoformat() if user.created_at else "",
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
)
def logout(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Đăng xuất tài khoản hiện tại."""

    service = AuthService(db)

    service.logout(user)

    return MessageResponse(
        message="Đăng xuất thành công.",
    )


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_account(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Xóa vĩnh viễn tài khoản hiện tại."""

    service = AuthService(db)

    try:
        service.delete_account(user)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Không thể xóa tài khoản.",
        )

    return None
# =========================================================
# HỒ SƠ CÁ NHÂN
# =========================================================

@router.get(
    "/profile",
    response_model=ProfileResponse,
)
def get_profile(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lấy hồ sơ cá nhân của người dùng đang đăng nhập."""

    service = AuthService(db)

    return ProfileResponse(
        **service.get_profile(user)
    )


@router.put(
    "/profile",
    response_model=ProfileResponse,
)
def update_profile(
    payload: UpdateProfileRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cập nhật hồ sơ cá nhân."""

    service = AuthService(db)

    try:
        profile = service.update_profile(
            user=user,
            name=payload.name,
            gender=payload.gender,
            birth_date=payload.birth_date,
        )

        return ProfileResponse(**profile)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Không thể cập nhật hồ sơ.",
        )


# =========================================================
# ĐỔI MẬT KHẨU
# =========================================================

@router.patch(
    "/password",
    response_model=MessageResponse,
)
def change_password(
    payload: ChangePasswordRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Đổi mật khẩu khi người dùng đã đăng nhập."""

    service = AuthService(db)

    try:
        service.change_password(
            user=user,
            current_password=payload.current_password,
            new_password=payload.new_password,
        )

        return MessageResponse(
            message="Đổi mật khẩu thành công."
        )

    except ValueError as exc:
        error_code = str(exc)

        errors = {
            "GOOGLE_ACCOUNT_PASSWORD_UNAVAILABLE": (
                status.HTTP_400_BAD_REQUEST,
                "Tài khoản Google không thể đổi mật khẩu tại đây.",
            ),
            "PASSWORD_NOT_AVAILABLE": (
                status.HTTP_400_BAD_REQUEST,
                "Tài khoản chưa có mật khẩu.",
            ),
            "INVALID_CURRENT_PASSWORD": (
                status.HTTP_401_UNAUTHORIZED,
                "Mật khẩu hiện tại không chính xác.",
            ),
        }

        if error_code in errors:
            code, message = errors[error_code]

            raise HTTPException(
                status_code=code,
                detail=message,
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_code,
        )

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Không thể đổi mật khẩu.",
        )