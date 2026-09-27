"""Đăng ký/đăng nhập, cấp và thu hồi token, xử lý tài khoản Google.

TODO (người làm task đăng ký/đăng nhập): thêm register(), login(),
login_google(), refresh(), logout() theo mục 2.1–2.5 của API Contract.

Nếu file này ĐÃ có code, đừng ghi đè — chỉ thêm 2 phương thức
request_password_reset() / reset_password() và class AuthError dưới đây vào
class AuthService đã có (đổi tên constructor cho khớp __init__ đã có sẵn).
"""
import hashlib
import secrets
from datetime import datetime, timedelta

from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.repositories.user_repository import UserRepository
from app.services.email_service import send_password_reset_otp

RESET_TOKEN_TTL_MINUTES = 15  # đọc từ .env qua core/config.py nếu team đã cấu hình

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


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
    def __init__(self, db: Session):
        self.db = db
        self.repo = UserRepository(db)

    def verify_reset_otp(self, email: str, code: str) -> None:
        token_hash = _hash_otp(code, email)
        record = self.repo.get_valid_reset_token(token_hash)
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
        self.repo.write_audit_log(record.user_id, "password_reset_otp_verified")

    # --- mục 2.9 — POST /auth/forgot-password ---
    def request_password_reset(self, email: str) -> None:
        """Luôn thành công về phía client, kể cả khi email không tồn tại hoặc là
        tài khoản Google — chống dò email (user enumeration)."""
        user = self.repo.get_by_email(email)
        if user is None:
            return
        if getattr(user, "auth_provider", "local") != "local":
            return

        self.repo.invalidate_all_reset_tokens(user.id)

        raw_otp = f"{secrets.randbelow(1_000_000):06d}"
        token_hash = _hash_otp(raw_otp, email)
        expires_at = datetime.utcnow() + timedelta(minutes=RESET_TOKEN_TTL_MINUTES)
        self.repo.create_reset_token(user.id, token_hash, expires_at)

        send_password_reset_otp(user.email, raw_otp)
        self.repo.write_audit_log(user.id, "password_reset_requested")

    # --- mục 2.10 — POST /auth/reset-password ---
    def reset_password(self, email: str, code: str, new_password: str) -> None:
        token_hash = _hash_otp(code, email)
        record = self.repo.get_valid_reset_token(token_hash)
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

        user = self.repo.get_by_id(record.user_id)
        hashed = _pwd_context.hash(new_password)
        self.repo.update_password_hash(user, hashed)
        self.repo.mark_reset_token_used(record)

        # Cùng quy tắc bảo mật với PATCH /auth/password (mục 2.7).
        self.repo.revoke_all_refresh_tokens(user.id)
        self.repo.write_audit_log(user.id, "password_reset_completed")