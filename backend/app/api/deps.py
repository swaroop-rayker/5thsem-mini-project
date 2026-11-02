"""FastAPI dependency injection utilities for authentication and database sessions."""

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.exceptions import AuthenticationError
from app.core.security import decode_access_token
from app.models.user import User


async def get_current_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db_session),
) -> User:
    """Extracts, decodes, and validates JWT access token from Authorization header."""
    if not authorization:
        raise AuthenticationError(
            message="Authorization credentials missing. Please supply a Bearer token.",
            code="AUTH_UNAUTHORIZED",
        )

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthenticationError(
            message="Invalid Authorization header format. Expected 'Bearer <token>'.",
            code="AUTH_MALFORMED_HEADER",
        )

    token = parts[1]
    payload = decode_access_token(token)
    user_id: str | None = payload.get("sub")

    if not user_id:
        raise AuthenticationError(
            message="Malformed session token payload.",
            code="AUTH_INVALID_TOKEN",
        )

    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None:
        raise AuthenticationError(
            message="User account associated with this token no longer exists.",
            code="AUTH_USER_NOT_FOUND",
        )

    if not user.is_active:
        raise AuthenticationError(
            message="User account has been deactivated.",
            code="AUTH_USER_INACTIVE",
        )

    return user
