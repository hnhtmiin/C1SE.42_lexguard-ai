
"""Nhóm 1 — Xác thực: register, login, google và password reset."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.auth import (
    ForgotPasswordRequest,
    GoogleLoginRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    RegisterResponse,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
    VerifyResetOtpRequest,
)
from app.services.auth_service import AuthError, AuthService


router = APIRouter()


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
            role=user.role.value,
            is_active=user.is_active,
        ),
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
            role=user.role.value,
            is_active=user.is_active,
        ),
    )


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    service = AuthService(db)

    service.request_password_reset(payload.email)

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
