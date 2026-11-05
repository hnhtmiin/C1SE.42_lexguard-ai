"""Xử lý nghiệp vụ đăng ký, đăng nhập và Google Login."""

import hashlib
import secrets
from datetime import datetime, timedelta

from fastapi import BackgroundTasks
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_refresh_token_expiry,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.user import AuthProvider, User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.email_service import send_password_reset_otp

# OTP hết hạn sau 15 phút (chuẩn bảo mật).
RESET_TOKEN_TTL_MINUTES = 15


class AuthError(Exception):
    """Router bắt lỗi này và chuyển thành khuôn lỗi thống nhất (mục 1.5 contract)."""

    def __init__(self, code: str, message: str, status_code: int):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _hash_otp(raw_otp: str, email: str) -> str:
    # Trộn email vào hash để một mã không dùng chéo được cho user khác dù trùng số.
    return hashlib.sha256(f"{email}:{raw_otp}".encode()).hexdigest()



class AuthService:
    """Xử lý nghiệp vụ xác thực người dùng."""

    def __init__(self, db: Session):
        self.repository = UserRepository(db)

    def register(self, request: RegisterRequest) -> User:
        email = request.email.strip().lower()

        existing_user = self.repository.get_by_email(email)

        if existing_user is not None:
            raise ValueError("EMAIL_ALREADY_EXISTS")

        password_hash = hash_password(request.password)

        try:
            user = self.repository.create_local_user(
                email=email,
                password_hash=password_hash,
            )
        except IntegrityError:
            self.repository.db.rollback()
            raise ValueError("EMAIL_ALREADY_EXISTS")

        self.repository.db.commit()
        self.repository.db.refresh(user)

        return user

    def login(self, request: LoginRequest) -> dict:
        email = request.email.strip().lower()

        user = self.repository.get_by_email(email)

        if user is None:
            raise ValueError("INVALID_CREDENTIALS")

        if not user.is_active:
            raise ValueError("FORBIDDEN")

        if not user.password_hash:
            raise ValueError("INVALID_CREDENTIALS")

        if not verify_password(
            request.password,
            user.password_hash,
        ):
            raise ValueError("INVALID_CREDENTIALS")

        return self._create_token_pair(user)

    def google_login(self, google_id_token: str) -> dict:
        """
        Xác thực Google ID token, sau đó tìm hoặc tạo tài khoản Google.
        """

        if not settings.GOOGLE_CLIENT_ID:
            raise ValueError("GOOGLE_AUTH_NOT_CONFIGURED")

        try:
            google_user = id_token.verify_oauth2_token(
                google_id_token,
                google_requests.Request(),
                settings.GOOGLE_CLIENT_ID,
            )
        except ValueError:
            raise ValueError("INVALID_GOOGLE_TOKEN")

        google_sub = google_user.get("sub")
        email = google_user.get("email")
        email_verified = google_user.get("email_verified")

        if not google_sub:
            raise ValueError("INVALID_GOOGLE_TOKEN")

        if not email:
            raise ValueError("GOOGLE_EMAIL_NOT_FOUND")

        if email_verified is not True:
            raise ValueError("GOOGLE_EMAIL_NOT_VERIFIED")

        email = email.strip().lower()

        # 1. Tìm theo Google provider_user_id.
        user = self.repository.get_by_provider_user_id(
            provider_user_id=google_sub,
            auth_provider=AuthProvider.google,
        )

        if user is not None:
            if not user.is_active:
                raise ValueError("FORBIDDEN")

            return self._create_token_pair(user)

        # 2. Kiểm tra email đã tồn tại trong hệ thống.
        existing_user = self.repository.get_by_email(email)

        if existing_user is not None:
            # Không tự động liên kết Google với tài khoản local.
            raise ValueError("GOOGLE_EMAIL_ALREADY_EXISTS")

        # 3. Tạo tài khoản Google mới.
        try:
            user = self.repository.create_google_user(
                email=email,
                provider_user_id=google_sub,
            )
        except IntegrityError:
            self.repository.db.rollback()

            # Trường hợp request đồng thời tạo cùng Google account.
            user = self.repository.get_by_provider_user_id(
                provider_user_id=google_sub,
                auth_provider=AuthProvider.google,
            )

            if user is None:
                raise ValueError("GOOGLE_ACCOUNT_ALREADY_EXISTS")

        self.repository.db.commit()
        self.repository.db.refresh(user)

        return self._create_token_pair(user)

    def _create_token_pair(self, user: User) -> dict:
        """Tạo access token + refresh token cho user."""

        access_token = create_access_token(
            subject=str(user.id),
            extra_claims={
                "role": user.role.value,
            },
        )

        refresh_token = create_refresh_token()
        refresh_token_hash = hash_refresh_token(refresh_token)
        refresh_token_expiry = get_refresh_token_expiry()

        self.repository.create_refresh_token(
            user_id=str(user.id),
            token_hash=refresh_token_hash,
            expires_at=refresh_token_expiry,
        )

        self.repository.db.commit()

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_in": settings.ACCESS_TOKEN_MINUTES * 60,
            "user": user,
        }

    def verify_reset_otp(self, email: str, code: str) -> None:
        token_hash = _hash_otp(code, email)
        record = self.repository.get_valid_reset_token(token_hash)
        if record is None:
            raise AuthError(
                code="RESET_TOKEN_INVALID",
                message="Mã xác nhận không đúng hoặc đã được sử dụng.",
                status_code=401,
            )
        if record.expires_at < datetime.utcnow():
            raise AuthError(
                code="RESET_TOKEN_EXPIRED",
                message="Mã xác nhận đã hết hạn. Vui lòng yêu cầu mã mới.",
                status_code=410,
            )
        self.repository.create_audit_log(
            action="password_reset_otp_verified",
            entity="users",
            user_id=str(record.user_id),
        )
        self.repository.db.commit()

    # --- muc 2.9 — POST /auth/forgot-password ---
    def request_password_reset(
        self, email: str, background_tasks: BackgroundTasks | None = None
    ) -> None:
        """Luôn thành công về phía client, kể cả khi email không tồn tại hoặc là
        tài khoản Google — chống dò email (user enumeration)."""
        user = self.repository.get_by_email(email)
        if user is None:
            return
        if getattr(user, "auth_provider", "local") != "local":
            return

        self.repository.invalidate_all_reset_tokens(user.id)

        raw_otp = f"{secrets.randbelow(1_000_000):06d}"
        token_hash = _hash_otp(raw_otp, email)
        expires_at = datetime.utcnow() + timedelta(minutes=RESET_TOKEN_TTL_MINUTES)
        self.repository.create_reset_token(user.id, token_hash, expires_at)
        self.repository.db.commit()

        if background_tasks is not None:
            background_tasks.add_task(send_password_reset_otp, user.email, raw_otp)
        else:
            send_password_reset_otp(user.email, raw_otp)

        self.repository.create_audit_log(
            action="password_reset_requested",
            entity="users",
            user_id=str(user.id),
        )
        self.repository.db.commit()

    # --- mục 2.10 — POST /auth/reset-password ---
    def reset_password(self, email: str, code: str, new_password: str) -> None:
        token_hash = _hash_otp(code, email)
        record = self.repository.get_valid_reset_token(token_hash)
        if record is None:
            raise AuthError(
                code="RESET_TOKEN_INVALID",
                message="Mã xác nhận không đúng hoặc đã được sử dụng.",
                status_code=401,
            )
        if record.expires_at < datetime.utcnow():
            raise AuthError(
                code="RESET_TOKEN_EXPIRED",
                message="Mã xác nhận đã hết hạn. Vui lòng yêu cầu mã mới.",
                status_code=410,
            )

        user = self.repository.get_by_id(record.user_id)
        hashed = hash_password(new_password)
        self.repository.update_password_hash(user, hashed)
        self.repository.mark_reset_token_used(record)

        # Cùng quy tắc bảo mật với PATCH /auth/password (mục 2.7).
        self.repository.revoke_all_refresh_tokens(user.id)
        self.repository.create_audit_log(
            action="password_reset_completed",
            entity="users",
            user_id=str(user.id),
        )
        self.repository.db.commit()