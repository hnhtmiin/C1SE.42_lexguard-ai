"""Repository xử lý User, RefreshToken, PasswordResetToken và AuditLog."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.user import (
    AuditLog,
    AuthProvider,
    PasswordResetToken,
    RefreshToken,
    User,
    UserRole,
)


class UserRepository:
    """Repository xử lý database liên quan đến xác thực người dùng."""

    def __init__(self, db: Session):
        self.db = db

    # ==================== USER ====================

    def get_by_email(self, email: str) -> User | None:
        normalized_email = email.strip().lower()
        statement = select(User).where(User.email == normalized_email)
        return self.db.scalar(statement)

    def get_by_id(self, user_id: str | UUID) -> User | None:
        statement = select(User).where(User.id == user_id)
        return self.db.scalar(statement)

    def list_admin_accounts(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        role: UserRole | None = None,
        is_active: bool | None = None,
    ):
        """List user accounts for administrator management."""

        query = self.db.query(User)

        if search:
            query = query.filter(User.email.ilike(f"%{search.strip()}%"))

        if role is not None:
            query = query.filter(User.role == role)

        if is_active is not None:
            query = query.filter(User.is_active == is_active)

        total = query.count()

        items = (
            query
            .order_by(User.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return items, total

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

    def update_password_hash(
        self,
        user: User,
        password_hash: str,
    ) -> None:
        user.password_hash = password_hash
        self.db.flush()

    def update_account_status(
        self,
        user: User,
        is_active: bool,
    ) -> User:
        user.is_active = is_active

        if not is_active:
            self.revoke_all_refresh_tokens(user.id)

        self.db.flush()
        return user

    def update_profile(
        self,
        user: User,
        name: str,
        gender: str | None,
        birth_date,
    ) -> User:
        user.name = name
        user.gender = gender
        user.birth_date = birth_date

        self.db.flush()
        return user

    def delete_user(
        self,
        user: User,
    ) -> None:
        self.db.delete(user)
        self.db.flush()

    # ==================== REFRESH TOKEN ====================

    def create_refresh_token(
        self,
        user_id: str | UUID,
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

    def revoke_all_refresh_tokens(self, user_id: str | UUID) -> None:
        statement = (
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked.is_(False),
            )
            .values(revoked=True)
        )
        self.db.execute(statement)
        self.db.flush()

    # ==================== PASSWORD RESET ====================

    def create_reset_token(
        self,
        user_id: str | UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> PasswordResetToken:
        record = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            used=False,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def get_valid_reset_token(
        self,
        token_hash: str,
    ) -> PasswordResetToken | None:
        statement = select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used.is_(False),
            PasswordResetToken.expires_at > datetime.utcnow(),
        )
        return self.db.scalar(statement)

    def mark_reset_token_used(
        self,
        record: PasswordResetToken,
    ) -> None:
        record.used = True
        self.db.flush()

    def invalidate_all_reset_tokens(self, user_id: str | UUID) -> None:
        statement = (
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used.is_(False),
            )
            .values(used=True)
        )
        self.db.execute(statement)
        self.db.flush()

    # ==================== AUDIT LOG ====================

    def create_audit_log(
        self,
        action: str,
        entity: str,
        user_id: str | UUID | None = None,
    ) -> AuditLog:
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            entity=entity,
        )
        self.db.add(audit_log)
        self.db.flush()
        return audit_log

    def write_audit_log(
        self,
        user_id: str | UUID | None,
        action: str,
    ) -> AuditLog:
        return self.create_audit_log(
            action=action,
            entity="user",
            user_id=user_id,
        )
