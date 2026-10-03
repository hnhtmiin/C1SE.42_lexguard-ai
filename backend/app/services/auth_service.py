"""Xử lý nghiệp vụ đăng ký, đăng nhập, Google Login, logout và xóa tài khoản."""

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