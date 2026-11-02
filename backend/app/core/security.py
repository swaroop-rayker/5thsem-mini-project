"""Security utilities: Argon2id password hashing, JWT operations, and cryptographic tokens."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError

settings = get_settings()

# Initialize Argon2id password hasher with OWASP parameters
_pwd_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,  # 64 MB
    parallelism=4,
    hash_len=32,
    salt_len=16,
)


def hash_password(password: str) -> str:
    """Hashes a plaintext password using salted Argon2id."""
    return _pwd_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against an Argon2id hash."""
    try:
        return _pwd_hasher.verify(hashed_password, plain_password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def create_access_token(
    subject: str,
    email: str,
    expires_delta: timedelta | None = None,
) -> str:
    """Generates an HS256 signed JWT access token."""
    expire = datetime.now(UTC) + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "email": email,
        "exp": expire,
        "iat": datetime.now(UTC),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decodes and validates an HS256 JWT access token."""
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        return payload
    except jwt.ExpiredSignatureError as err:
        raise AuthenticationError(
            message="Session token has expired. Please log in again.",
            code="AUTH_TOKEN_EXPIRED",
        ) from err
    except jwt.InvalidTokenError as err:
        raise AuthenticationError(
            message="Invalid or malformed session token.",
            code="AUTH_TOKEN_INVALID",
        ) from err


def generate_reset_token() -> str:
    """Generates a high-entropy URL-safe cryptographic reset token."""
    return secrets.token_urlsafe(32)


def hash_token(raw_token: str) -> str:
    """Computes a SHA-256 hex digest of a token for secure database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
