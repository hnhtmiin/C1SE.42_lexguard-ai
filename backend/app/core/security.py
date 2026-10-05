from datetime import datetime, timedelta, timezone
import secrets
from typing import Any
from uuid import UUID

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.core.config import settings

# Dependency đọc Bearer token. auto_error=False để tự trả khuôn lỗi thống nhất
# (mục 1.5 API Contract) thay vì để FastAPI trả {"detail": "Not authenticated"}.
_bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError("Mật khẩu không được vượt quá 72 bytes.")

    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)

    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    password_bytes = password.encode("utf-8")
    hash_bytes = password_hash.encode("utf-8")

    if len(password_bytes) > 72:
        return False

    try:
        return bcrypt.checkpw(password_bytes, hash_bytes)
    except (ValueError, TypeError):
        return False


def create_access_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(
        minutes=settings.ACCESS_TOKEN_MINUTES
    )

    payload = {
        "sub": subject,
        "type": "access",
        "iat": now,
        "exp": expire,
    }

    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(
        payload,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )

        if payload.get("type") != "access":
            return None

        if not payload.get("sub"):
            return None

        return payload

    except JWTError:
        return None


def create_refresh_token() -> str:
    """
    Tạo refresh token ngẫu nhiên.

    32 bytes = 256-bit entropy.
    token_urlsafe(32) tạo chuỗi đủ dài cho refresh token
    nhưng vẫn nằm trong giới hạn 72 bytes của bcrypt.
    """
    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> str:
    token_bytes = token.encode("utf-8")

    if len(token_bytes) > 72:
        raise ValueError("Refresh token quá dài.")

    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(token_bytes, salt)

    return hashed.decode("utf-8")


def verify_refresh_token(
    token: str,
    token_hash: str,
) -> bool:
    token_bytes = token.encode("utf-8")
    hash_bytes = token_hash.encode("utf-8")

    if len(token_bytes) > 72:
        return False

    try:
        return bcrypt.checkpw(
            token_bytes,
            hash_bytes,
        )
    except (ValueError, TypeError):
        return False


def get_refresh_token_expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_DAYS
    )


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> UUID:
    """Dependency FastAPI: lấy user_id từ access token.

    Dùng cho mọi endpoint cần đăng nhập (nhóm analysis, chat...).
    Raise HTTPException với khuôn lỗi thống nhất; main.py có handler
    chuyển thành {"error": {code, message, details}}.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHENTICATED", "message": "Bạn chưa đăng nhập."},
        )

    payload = decode_access_token(credentials.credentials)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "UNAUTHENTICATED",
                "message": "Token không hợp lệ hoặc đã hết hạn.",
            },
        )

    try:
        return UUID(str(payload["sub"]))
    except (KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "UNAUTHENTICATED",
                "message": "Token không hợp lệ hoặc đã hết hạn.",
            },
        )