"""Truy vấn bảng users, refresh_tokens, audit_logs."""

from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.user import (
    AuditLog,
    AuthProvider,
    RefreshToken,
    User,
    UserRole,
)


class UserRepository:
    """
    Repository xử lý các thao tác database liên quan đến
    User, RefreshToken và AuditLog.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        normalized_email = email.strip().lower()

        statement = select(User).where(
            User.email == normalized_email
        )

        return self.db.scalar(statement)

    def get_by_id(self, user_id: str) -> User | None:
        statement = select(User).where(
            User.id == user_id
        )

        return self.db.scalar(statement)

    def get_by_provider_user_id(
        self,
        provider_user_id: str,
        auth_provider: AuthProvider,
    ) -> User | None:
        statement = select(User).where(
            User.provider_user_id == provider_user_id,
            User.auth_provider == auth_provider,
        )

        return self.db.scalar(statement)

    def create_local_user(
        self,
        email: str,
        password_hash: str,
    ) -> User:
        user = User(
            email=email.strip().lower(),
            password_hash=password_hash,
            auth_provider=AuthProvider.local,
            provider_user_id=None,
            role=UserRole.user,
            is_active=True,
        )

        self.db.add(user)
        self.db.flush()

        return user

    def create_google_user(
        self,
        email: str,
        provider_user_id: str,
    ) -> User:
        user = User(
            email=email.strip().lower(),
            password_hash=None,
            auth_provider=AuthProvider.google,
            provider_user_id=provider_user_id,
            role=UserRole.user,
            is_active=True,
        )

        self.db.add(user)
        self.db.flush()

        return user

    def create_refresh_token(
        self,
        user_id: str,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshToken:
        refresh_token = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            revoked=False,
        )

        self.db.add(refresh_token)
        self.db.flush()

        return refresh_token

    def get_refresh_token_by_hash(
        self,
        token_hash: str,
    ) -> RefreshToken | None:
        statement = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked.is_(False),
        )

        return self.db.scalar(statement)

    def revoke_refresh_token(
        self,
        refresh_token: RefreshToken,
    ) -> RefreshToken:
        refresh_token.revoked = True
        self.db.flush()

        return refresh_token

    def revoke_all_refresh_tokens(
        self,
        user_id: str,
    ) -> None:
        statement = (
            RefreshToken.__table__.update()
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked.is_(False),
            )
            .values(revoked=True)
        )

        self.db.execute(statement)
        self.db.flush()

    def delete_user(
        self,
        user: User,
    ) -> None:
        self.db.delete(user)
        self.db.flush()

    def create_audit_log(
        self,
        action: str,
        entity: str,
        user_id: str | None = None,
    ) -> AuditLog:
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            entity=entity,
        )

        self.db.add(audit_log)
        self.db.flush()

        return audit_log