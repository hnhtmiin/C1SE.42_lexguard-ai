from datetime import datetime, timedelta, timezone
import secrets
from typing import Any

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings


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