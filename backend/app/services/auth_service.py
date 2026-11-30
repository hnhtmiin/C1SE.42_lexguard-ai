"""Xử lý nghiệp vụ đăng ký, đăng nhập, Google Login, đặt lại mật khẩu, logout và xóa tài khoản."""

import hashlib
import secrets
from datetime import date, datetime, timedelta

from fastapi import BackgroundTasks
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_refresh_token_expiry,
    hash_password,
    hash_refresh_token,
    verify_password,
    verify_refresh_token,
)
from app.models.user import AuthProvider, User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.email_service import send_password_reset_otp

# OTP hết hạn sau 15 phút (chuẩn bảo mật).
RESET_TOKEN_TTL_MINUTES = 15


class AuthError(Exception):
    """Lỗi nghiệp vụ xác thực và đặt lại mật khẩu."""

    def __init__(self, code: str, message: str, status_code: int):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _hash_otp(raw_otp: str, email: str) -> str:
    """Hash OTP, kết hợp email để mã không dùng chéo giữa các tài khoản."""
    return hashlib.sha256(
        f"{email.strip().lower()}:{raw_otp}".encode()
    ).hexdigest()


class AuthService:
    """Xử lý nghiệp vụ xác thực người dùng."""

    def __init__(self, db: Session):
        self.repository = UserRepository(db)

    # =========================================================
    # ĐĂNG KÝ
    # =========================================================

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
            self.repository.db.commit()
            self.repository.db.refresh(user)

        except IntegrityError:
            self.repository.db.rollback()
            raise ValueError("EMAIL_ALREADY_EXISTS")

        return user

    # =========================================================
    # ĐĂNG NHẬP EMAIL / PASSWORD
    # =========================================================

    def login(self, request: LoginRequest) -> dict:
        email = request.email.strip().lower()
        user = self.repository.get_by_email(email)

        if user is None:
            raise ValueError("INVALID_CREDENTIALS")

        if not user.is_active:
            raise ValueError("FORBIDDEN")

        if not user.password_hash:
            raise ValueError("INVALID_CREDENTIALS")

        if not verify_password(request.password, user.password_hash):
            raise ValueError("INVALID_CREDENTIALS")

        return self._create_token_pair(user)

    # =========================================================
    # ĐĂNG NHẬP GOOGLE
    # =========================================================

    def google_login(self, google_id_token: str) -> dict:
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

        user = self.repository.get_by_provider_user_id(
            provider_user_id=google_sub,
            auth_provider=AuthProvider.google,
        )

        if user is not None:
            if not user.is_active:
                raise ValueError("FORBIDDEN")

            return self._create_token_pair(user)

        existing_user = self.repository.get_by_email(email)

        if existing_user is not None:
            raise ValueError("GOOGLE_EMAIL_ALREADY_EXISTS")

        try:
            user = self.repository.create_google_user(
                email=email,
                provider_user_id=google_sub,
            )
            self.repository.db.commit()
            self.repository.db.refresh(user)

        except IntegrityError:
            self.repository.db.rollback()

            user = self.repository.get_by_provider_user_id(
                provider_user_id=google_sub,
                auth_provider=AuthProvider.google,
            )

            if user is None:
                raise ValueError("GOOGLE_ACCOUNT_ALREADY_EXISTS")

        return self._create_token_pair(user)

    # =========================================================
    # USER HIỆN TẠI / LOGOUT / XÓA TÀI KHOẢN
    # =========================================================

    def get_current_user(self, user_id: str) -> User:
        """Lấy user hiện tại từ ID đã được xác thực bằng JWT."""

        user = self.repository.get_by_id(user_id)

        if user is None:
            raise ValueError("USER_NOT_FOUND")

        if not user.is_active:
            raise ValueError("FORBIDDEN")

        return user

    def logout(self, user: User) -> None:
        """
        Đăng xuất tài khoản.

        Access token hiện tại là JWT stateless nên không thể thu hồi trực tiếp
        bằng DB. Ta thu hồi toàn bộ refresh token của user.
        Flutter đồng thời phải xóa access token khỏi session.
        """

        self.repository.revoke_all_refresh_tokens(
            user_id=str(user.id),
        )

        self.repository.create_audit_log(
            action="LOGOUT",
            entity="users",
            user_id=str(user.id),
        )

        self.repository.db.commit()

    def delete_account(self, user: User) -> None:
        """
        Xóa tài khoản hiện tại.

        Các bảng có FK ON DELETE CASCADE sẽ được PostgreSQL xử lý:
        - refresh_tokens
        - analysis_sessions
        - các dữ liệu phụ thuộc analysis_sessions

        audit_logs dùng ON DELETE SET NULL nên log vẫn được giữ lại
        nhưng user_id sẽ trở thành NULL.
        """

        user_id = str(user.id)

        self.repository.create_audit_log(
            action="DELETE_ACCOUNT",
            entity="users",
            user_id=user_id,
        )

        self.repository.delete_user(user)

        self.repository.db.commit()

    # =========================================================
    # TẠO ACCESS TOKEN VÀ REFRESH TOKEN
    # =========================================================

    def _create_token_pair(self, user: User) -> dict:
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
            user_id=user.id,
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

    def refresh_access_token(self, refresh_token: str) -> dict:
        """Đổi refresh token còn hạn lấy access token mới (API Contract 2.4)."""
        token_hash = hash_refresh_token(refresh_token)

        row = self.repository.get_refresh_token_by_hash(token_hash)

        if row is None or not verify_refresh_token(refresh_token, row.token_hash):
            raise AuthError(
                code="INVALID_REFRESH_TOKEN",
                message="Refresh token không hợp lệ hoặc đã bị thu hồi.",
                status_code=401,
            )

        if row.expires_at < datetime.utcnow():
            raise AuthError(
                code="REFRESH_TOKEN_EXPIRED",
                message="Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.",
                status_code=401,
            )

        user = self.repository.get_by_id(row.user_id)

        if user is None or not user.is_active:
            raise AuthError(
                code="INVALID_REFRESH_TOKEN",
                message="Refresh token không hợp lệ hoặc đã bị thu hồi.",
                status_code=401,
            )

        return {
            "access_token": create_access_token(
                subject=str(user.id),
                extra_claims={"role": user.role.value},
            ),
            "expires_in": settings.ACCESS_TOKEN_MINUTES * 60,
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
        self, 
        email: str, 
        background_tasks: BackgroundTasks | None = None
    ) -> None:
        email = email.strip().lower()
        user = self.repository.get_by_email(email)
        if user is None:
            return

        # Không gửi OTP cho tài khoản Google.
        if user.auth_provider != AuthProvider.local:
            return

        try:
            # Vô hiệu hóa các OTP cũ.
            self.repository.invalidate_all_reset_tokens(user.id)

            # Tạo OTP gồm 6 chữ số.
            raw_otp = f"{secrets.randbelow(1_000_000):06d}"
            token_hash = _hash_otp(raw_otp, email)

            expires_at = datetime.utcnow() + timedelta(
                minutes=RESET_TOKEN_TTL_MINUTES
            )

            self.repository.create_reset_token(
                user.id,
                token_hash,
                expires_at,
            )

            # Ghi nhật ký bảo mật.
            self.repository.create_audit_log(
                action="password_reset_requested",
                entity="users",
                user_id=str(user.id),
            )

            self.repository.db.commit()

        except Exception:
            self.repository.db.rollback()
            raise

        # Gửi email sau khi OTP đã được lưu thành công.
        if background_tasks is not None:
            background_tasks.add_task(
                send_password_reset_otp,
                user.email,
                raw_otp,
            )
        else:
            send_password_reset_otp(user.email, raw_otp)

    # =========================================================
    # XÁC MINH OTP
    # =========================================================

    def verify_reset_otp(self, email: str, code: str) -> None:
        email = email.strip().lower()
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

        self.repository.write_audit_log(
            record.user_id,
            "password_reset_otp_verified",
        )

        self.repository.db.commit()

    # =========================================================
    # ĐẶT LẠI MẬT KHẨU
    # =========================================================

    def reset_password(
        self,
        email: str,
        code: str,
        new_password: str,
    ) -> None:
        email = email.strip().lower()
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

        if user is None:
            raise AuthError(
                code="USER_NOT_FOUND",
                message="Không tìm thấy tài khoản.",
                status_code=404,
            )

        try:
            new_password_hash = hash_password(new_password)

            self.repository.update_password_hash(
                user,
                new_password_hash,
            )

            # Đánh dấu OTP đã sử dụng.
            self.repository.mark_reset_token_used(record)

            # Thu hồi toàn bộ refresh token cũ.
            self.repository.revoke_all_refresh_tokens(user.id)

            # Ghi nhật ký bảo mật.
            self.repository.write_audit_log(
                user.id,
                "password_reset_completed",
            )

            self.repository.db.commit()

        except Exception:
            self.repository.db.rollback()
            raise

    # =========================================================
    # HỒ SƠ CÁ NHÂN
    # =========================================================

    def get_profile(self, user: User) -> dict:
        """Lấy thông tin hồ sơ cá nhân."""

        return {
            "id": str(user.id),
            "email": user.email,
            "role": user.role.value,
            "name": user.name,
            "gender": user.gender,
            "birth_date": (
                user.birth_date.isoformat()
                if user.birth_date
                else None
            ),
        }

    def update_profile(
        self,
        user: User,
        name: str,
        gender: str | None,
        birth_date: str | None,
    ) -> dict:
        """Cập nhật thông tin hồ sơ cá nhân."""

        try:
            parsed_birth_date = (
                date.fromisoformat(birth_date)
                if birth_date
                else None
            )

            self.repository.update_profile(
                user=user,
                name=name.strip(),
                gender=gender,
                birth_date=parsed_birth_date,
            )

            self.repository.write_audit_log(
                user.id,
                "profile_updated",
            )

            self.repository.db.commit()
            self.repository.db.refresh(user)

            return self.get_profile(user)

        except Exception:
            self.repository.db.rollback()
            raise

    # =========================================================
    # ĐỔI MẬT KHẨU KHI ĐÃ ĐĂNG NHẬP
    # =========================================================

    def change_password(
        self,
        user: User,
        current_password: str,
        new_password: str,
    ) -> None:
        """Đổi mật khẩu bằng mật khẩu hiện tại."""

        if user.auth_provider != AuthProvider.local:
            raise ValueError("GOOGLE_ACCOUNT_PASSWORD_UNAVAILABLE")

        if not user.password_hash:
            raise ValueError("PASSWORD_NOT_AVAILABLE")

        if not verify_password(
            current_password,
            user.password_hash,
        ):
            raise ValueError("INVALID_CURRENT_PASSWORD")

        try:
            new_password_hash = hash_password(new_password)

            self.repository.update_password_hash(
                user,
                new_password_hash,
            )

            self.repository.revoke_all_refresh_tokens(user.id)

            self.repository.write_audit_log(
                user.id,
                "password_changed",
            )

            self.repository.db.commit()

        except Exception:
            self.repository.db.rollback()
            raise
