"""Bảng users, refresh_tokens, audit_logs."""
import enum

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, Index, String, text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.core.database import Base


class UserRole(str, enum.Enum):
    user = "user"
    admin = "admin"


class AuthProvider(str, enum.Enum):
    local = "local"
    google = "google"


UserRoleEnum = SAEnum(UserRole, name="user_role")
AuthProviderEnum = SAEnum(AuthProvider, name="auth_provider")


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=True)  # NULL khi auth_provider = 'google'
    auth_provider = Column(AuthProviderEnum, nullable=False, server_default=AuthProvider.local.value)
    provider_user_id = Column(String(255), nullable=True)  # mã Google cấp (sub); NULL với tài khoản local
    role = Column(UserRoleEnum, nullable=False, server_default=UserRole.user.value)
    is_active = Column(Boolean, nullable=False, server_default="true")
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "(auth_provider = 'local' AND password_hash IS NOT NULL) OR "
            "(auth_provider = 'google' AND provider_user_id IS NOT NULL)",
            name="chk_auth_consistency",
        ),
        Index(
            "idx_users_provider",
            "auth_provider",
            "provider_user_id",
            unique=True,
            postgresql_where=text("provider_user_id IS NOT NULL"),
        ),
    )


class RefreshToken(Base):
    """Vé đăng nhập dài hạn — một user có thể có nhiều token (nhiều thiết bị)."""

    __tablename__ = "refresh_tokens"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash = Column(String(255), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, nullable=False, server_default="false")


class AuditLog(Base):
    """Nhật ký hoạt động — phục vụ bảo mật (NFR04)."""

    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(100), nullable=False)
    entity = Column(String(100), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
