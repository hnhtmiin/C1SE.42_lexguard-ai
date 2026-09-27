"""Thêm/tìm/sửa user, quản lý refresh token, ghi audit log.

TODO (người làm task đăng ký/đăng nhập): thêm create_user(), find/revoke một
refresh token cụ thể (không chỉ revoke toàn bộ)... theo mục 2.1–2.5.

Nếu file này ĐÃ có code, đừng ghi đè — chỉ thêm các phương thức dưới đây vào
class UserRepository đã có, và thêm import PasswordResetToken nếu chưa có.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.user import AuditLog, PasswordResetToken, RefreshToken, User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    # --- User ---
    def get_by_email(self, email: str) -> Optional[User]:
        return self.db.query(User).filter(User.email == email).first()

    def get_by_id(self, user_id: UUID) -> Optional[User]:
        return self.db.query(User).filter(User.id == user_id).first()

    def update_password_hash(self, user: User, password_hash: str) -> None:
        user.password_hash = password_hash
        self.db.commit()

    # --- Refresh token ---
    def revoke_all_refresh_tokens(self, user_id: UUID) -> None:
        """Dùng sau khi đổi mật khẩu (mục 2.7) hoặc đặt lại mật khẩu (mục 2.10) —
        buộc đăng nhập lại trên mọi thiết bị."""
        self.db.query(RefreshToken).filter(
            RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False)
        ).update({"revoked": True})
        self.db.commit()

    # --- Audit log ---
    def write_audit_log(self, user_id: Optional[UUID], action: str) -> None:
        self.db.add(AuditLog(user_id=user_id, action=action))
        self.db.commit()

    # --- Password reset tokens — mục 2.9/2.10 (đề xuất) ---
    def create_reset_token(
        self, user_id: UUID, token_hash: str, expires_at: datetime
    ) -> PasswordResetToken:
        record = PasswordResetToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def get_valid_reset_token(self, token_hash: str) -> Optional[PasswordResetToken]:
        return (
            self.db.query(PasswordResetToken)
            .filter(
                PasswordResetToken.token_hash == token_hash,
                PasswordResetToken.used.is_(False),
                PasswordResetToken.expires_at > datetime.utcnow(),
            )
            .first()
        )

    def mark_reset_token_used(self, record: PasswordResetToken) -> None:
        record.used = True
        self.db.commit()

    def invalidate_all_reset_tokens(self, user_id: UUID) -> None:
        self.db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user_id, PasswordResetToken.used.is_(False)
        ).update({"used": True})
        self.db.commit()