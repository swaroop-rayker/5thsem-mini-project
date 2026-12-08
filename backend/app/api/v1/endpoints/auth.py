"""Authentication endpoints: registration, login, and password reset."""

import logging
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db_session
from app.core.email_checks import email_undeliverable_reason
from app.core.envelopes import ResponseEnvelope
from app.core.exceptions import AuthenticationError, ValidationAppError
from app.core.password_policy import password_problems
from app.core.rate_limit import (
    FORGOT_PER_EMAIL,
    FORGOT_PER_IP,
    LOGIN_FAILURES_PER_EMAIL,
    LOGIN_PER_IP,
    REGISTER_PER_IP,
    auth_limiter,
    client_ip,
)
from app.core.security import (
    create_access_token,
    generate_reset_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.password_reset import PasswordResetToken
from app.models.preference import UserPreference
from app.models.user import User
from app.schemas.auth import (
    AuthResponseData,
    ForgotPasswordRequest,
    ForgotPasswordResponseData,
    MessageResponseData,
    ResetPasswordRequest,
    TokenDTO,
    UserDTO,
    UserLoginRequest,
    UserRegisterRequest,
)

logger = logging.getLogger("auth_service")
settings = get_settings()
router = APIRouter()


@router.post(
    "/register",
    response_model=ResponseEnvelope[AuthResponseData],
    status_code=status.HTTP_201_CREATED,
    summary="Register Account",
    description="Creates a new user account with Argon2id password hashing per F1.AC1 and F1.AC2.",
)
async def register(
    payload: UserRegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[AuthResponseData]:
    """Registers a new user and returns JWT token."""
    auth_limiter.hit(f"register:ip:{client_ip(request)}", *REGISTER_PER_IP)
    normalized_email = payload.email.lower().strip()

    if settings.EMAIL_DNS_CHECK:
        reason = await email_undeliverable_reason(normalized_email)
        if reason:
            raise ValidationAppError(
                message=f"This email address cannot receive mail: {reason}",
                code="AUTH_EMAIL_UNDELIVERABLE",
                details={"email": normalized_email},
            )

    stmt = select(User).where(User.email == normalized_email)
    existing_user = (await db.execute(stmt)).scalar_one_or_none()
    if existing_user:
        raise ValidationAppError(
            message="An account with this email address already exists.",
            code="AUTH_EMAIL_EXISTS",
            details={"email": normalized_email},
        )

    hashed_pw = hash_password(payload.password)
    user = User(
        email=normalized_email,
        password_hash=hashed_pw,
        full_name=payload.full_name,
    )
    db.add(user)
    await db.flush()

    # Create default preference entity
    pref = UserPreference(user_id=user.id, theme="dark")
    db.add(pref)
    await db.flush()

    access_token = create_access_token(subject=user.id, email=user.email)

    data = AuthResponseData(
        user=UserDTO(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            created_at=user.created_at.isoformat(),
        ),
        token=TokenDTO(
            access_token=access_token,
            expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
    )
    return ResponseEnvelope[AuthResponseData](data=data)


@router.post(
    "/login",
    response_model=ResponseEnvelope[AuthResponseData],
    summary="Account Login",
    description="Authenticates credentials and returns a signed HS256 JWT access token per F1.AC3.",
)
async def login(
    payload: UserLoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[AuthResponseData]:
    """Authenticates user credentials and issues session token."""
    normalized_email = payload.email.lower().strip()
    failures_key = f"login:fail:{normalized_email}"

    auth_limiter.hit(f"login:ip:{client_ip(request)}", *LOGIN_PER_IP)
    # Locked accounts are refused before the password is even checked.
    auth_limiter.check(failures_key, *LOGIN_FAILURES_PER_EMAIL)

    stmt = select(User).where(User.email == normalized_email)
    user = (await db.execute(stmt)).scalar_one_or_none()

    if not user or not verify_password(payload.password, user.password_hash):
        auth_limiter.record(failures_key, LOGIN_FAILURES_PER_EMAIL[1])
        raise AuthenticationError(
            message="Invalid email or password provided.",
            code="AUTH_INVALID_CREDENTIALS",
        )

    auth_limiter.clear(failures_key)

    if not user.is_active:
        raise AuthenticationError(
            message="This account has been deactivated.",
            code="AUTH_USER_INACTIVE",
        )

    access_token = create_access_token(subject=user.id, email=user.email)

    data = AuthResponseData(
        user=UserDTO(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            created_at=user.created_at.isoformat(),
        ),
        token=TokenDTO(
            access_token=access_token,
            expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
    )
    return ResponseEnvelope[AuthResponseData](data=data)


@router.post(
    "/forgot-password",
    response_model=ResponseEnvelope[ForgotPasswordResponseData],
    summary="Initiate Password Reset",
    description=(
        "Issues a time-limited password reset token logged to the server console per F1.AC4. "
        "The token is returned in the response only when ENVIRONMENT=development."
    ),
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[ForgotPasswordResponseData]:
    """Generates password recovery token and logs the link to the server console."""
    normalized_email = payload.email.lower().strip()
    auth_limiter.hit(f"forgot:ip:{client_ip(request)}", *FORGOT_PER_IP)
    auth_limiter.hit(f"forgot:email:{normalized_email}", *FORGOT_PER_EMAIL)
    stmt = select(User).where(User.email == normalized_email)
    user = (await db.execute(stmt)).scalar_one_or_none()

    dev_token: str | None = None

    if user:
        raw_token = generate_reset_token()
        token_hash = hash_token(raw_token)
        expires_at = datetime.now(UTC) + timedelta(minutes=settings.RESET_TOKEN_EXPIRE_MINUTES)

        reset_record = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        db.add(reset_record)
        await db.flush()

        # Only the server operator sees this (docker logs). It stands in for an email
        # until a mail provider is configured.
        print(f"\n[PASSWORD RESET DISPATCH] User: {user.email}")
        print(f"[PASSWORD RESET TOKEN]: {raw_token}\n")
        if settings.is_development:
            # Never expose the token to the caller outside development: anyone could
            # otherwise reset any account by knowing its email address.
            dev_token = raw_token

    data = ForgotPasswordResponseData(
        message="If an account exists with this email, a password reset link has been dispatched.",
        dev_reset_token=dev_token,
    )
    return ResponseEnvelope[ForgotPasswordResponseData](data=data)


@router.post(
    "/reset-password",
    response_model=ResponseEnvelope[MessageResponseData],
    summary="Complete Password Reset",
    description="Consumes a valid recovery token and establishes a new password per F1.AC5.",
)
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[MessageResponseData]:
    """Verifies reset token, updates password, and marks token consumed."""
    token_hash = hash_token(payload.token)

    stmt = select(PasswordResetToken).where(
        PasswordResetToken.token_hash == token_hash,
        PasswordResetToken.consumed_at.is_(None),
    )
    token_record = (await db.execute(stmt)).scalar_one_or_none()

    if not token_record:
        raise ValidationAppError(
            message="Password reset token is invalid or has already been used.",
            code="RESET_TOKEN_INVALID",
        )

    # Normalize expires_at timezone if naive
    expires = token_record.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)

    if expires < datetime.now(UTC):
        raise ValidationAppError(
            message="Password reset token has expired. Please request a new link.",
            code="RESET_TOKEN_EXPIRED",
        )

    stmt_user = select(User).where(User.id == token_record.user_id)
    user = (await db.execute(stmt_user)).scalar_one_or_none()
    if not user:
        raise ValidationAppError(
            message="User account associated with this token was not found.",
            code="RESET_USER_NOT_FOUND",
        )

    problems = password_problems(payload.new_password, email=user.email)
    if problems:
        raise ValidationAppError(message=problems[0], code="AUTH_WEAK_PASSWORD")

    user.password_hash = hash_password(payload.new_password)
    token_record.consumed_at = datetime.now(UTC)
    await db.flush()

    data = MessageResponseData(
        message="Password successfully reset. You may now log in with the new password."
    )
    return ResponseEnvelope[MessageResponseData](data=data)
