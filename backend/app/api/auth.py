"""Nhóm 1 — Xác thực: register, login, google, refresh, logout, me, password, delete."""
"""8 endpoint xác thực: đăng ký, đăng nhập, đăng nhập Google, làm mới token,
đăng xuất, xem thông tin, đổi mật khẩu, xoá tài khoản.

+ Đề xuất thêm 2 endpoint quên mật khẩu (mục 2.9/2.10 — xem
docs/CONTRACT_ADDENDUM_forgot_password.md, chờ 3 nhóm duyệt trước khi ghi
chính thức vào API_CONTRACT_LexGuardAI.md v1.6).

Nếu file này ĐÃ có `router = APIRouter(...)` và các route khác, đừng ghi đè —
chỉ thêm 2 hàm forgot_password() / reset_password() dưới đây vào cuối file,
dùng lại đúng biến `router` đã có.
"""
from fastapi import APIRouter, Depends, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.auth import (
                            ForgotPasswordRequest, MessageResponse, ResetPasswordRequest,
                             VerifyResetOtpRequest,
                         )
from app.services.auth_service import AuthError, AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])

# TODO (người làm task đăng ký/đăng nhập): thêm các route sau theo mục 2.1–2.8:
#   POST   /register        (2.1)
#   POST   /login            (2.2)
#   POST   /google           (2.3)
#   POST   /refresh          (2.4)
#   POST   /logout           (2.5)
#   GET    /me                (2.6)
#   PATCH  /password         (2.7)
#   DELETE /me                (2.8)


@router.post("/forgot-password", response_model=MessageResponse, status_code=200)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    service.request_password_reset(payload.email)
    return MessageResponse(
        message="Nếu email tồn tại, chúng tôi đã gửi mã xác nhận đặt lại mật khẩu."
    )


@router.post("/reset-password", status_code=204)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    try:
        service.reset_password(payload.email, payload.code, payload.new_password)
    except AuthError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message, "details": {}}},
        )
    return Response(status_code=204)

@router.post("/verify-reset-otp", status_code=204)
def verify_reset_otp(payload: VerifyResetOtpRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    try:
        service.verify_reset_otp(payload.email, payload.code)
    except AuthError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message, "details": {}}},
        )
    return Response(status_code=204)