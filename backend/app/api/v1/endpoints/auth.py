"""Authentication endpoints: registration, email verification, login, and password reset."""

import logging
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db_session
from app.core.email_checks import email_undeliverable_reason
from app.core.envelopes import ResponseEnvelope
from app.core.exceptions import AppError, AuthenticationError, ValidationAppError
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
from app.models.email_verification import EmailVerificationToken
from app.models.password_reset import PasswordResetToken
from app.models.preference import UserPreference
from app.models.user import User
from app.schemas.auth import (
    AuthResponseData,
    ForgotPasswordRequest,
    ForgotPasswordResponseData,
    MessageResponseData,
    ResendVerificationRequest,
    ResendVerificationResponseData,
    ResetPasswordRequest,
    TokenDTO,
    UserDTO,
    UserLoginRequest,
    UserRegisterRequest,
    VerifyEmailRequest,
)
from app.services.email_sender import send_password_reset_email, send_verification_email

logger = logging.getLogger("auth_service")
settings = get_settings()
router = APIRouter()

GENERIC_RESEND_MESSAGE = (
    "If an unverified account exists with this email, a new verification link has been sent."
)


def _user_dto(user: User) -> UserDTO:
    return UserDTO(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_verified=user.is_verified,
        created_at=user.created_at.isoformat(),
    )


def _session_token(user: User) -> TokenDTO:
    return TokenDTO(
        access_token=create_access_token(subject=user.id, email=user.email),
        expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def _as_aware(moment: datetime) -> datetime:
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment


async def _issue_verification(db: AsyncSession, user: User) -> tuple[str, bool]:
    """Stores a hashed verification token and emails it. Returns (raw token, emailed?)."""
    raw_token = generate_reset_token()
    db.add(
        EmailVerificationToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(UTC) + timedelta(hours=settings.VERIFY_TOKEN_EXPIRE_HOURS),
        )
    )
    await db.flush()

    emailed = await send_verification_email(user.email, raw_token)
    if not emailed:
        # Operator-only fallback (docker logs): no provider, or the provider failed.
        print(f"\n[EMAIL VERIFICATION] User: {user.email}")
        print(f"[EMAIL VERIFICATION TOKEN]: {raw_token}\n")
    return raw_token, emailed


@router.post(
    "/register",
    response_model=ResponseEnvelope[AuthResponseData],
    status_code=status.HTTP_201_CREATED,
    summary="Register Account",
    description=(
        "Creates a new user account with Argon2id password hashing per F1.AC1 and F1.AC2. "
        "With an email provider configured, no session is issued until the mailbox is verified."
    ),
)
async def register(
    payload: UserRegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[AuthResponseData]:
    """Registers a new user, issues a verification token, and (without a provider) a session."""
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

    user = User(
        email=normalized_email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        is_verified=False,
    )
    db.add(user)
    await db.flush()

    db.add(UserPreference(user_id=user.id, theme="dark"))
    await db.flush()

    raw_token, emailed = await _issue_verification(db, user)

    if settings.email_enabled:
        data = AuthResponseData(
            user=_user_dto(user),
            token=None,
            verification_required=True,
            verification_email_sent=emailed,
        )
    else:
        data = AuthResponseData(
            user=_user_dto(user),
            token=_session_token(user),
            dev_verification_token=raw_token if settings.is_development else None,
        )
    return ResponseEnvelope[AuthResponseData](data=data)


@router.post(
    "/verify-email",
    response_model=ResponseEnvelope[AuthResponseData],
    summary="Verify Email Address",
    description="Consumes the single-use token from the verification email and signs the user in.",
)
async def verify_email(
    payload: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[AuthResponseData]:
    """Marks the mailbox verified and returns a session token."""
    stmt = select(EmailVerificationToken).where(
        EmailVerificationToken.token_hash == hash_token(payload.token),
        EmailVerificationToken.consumed_at.is_(None),
    )
    record = (await db.execute(stmt)).scalar_one_or_none()
    if not record:
        raise ValidationAppError(
            message="This verification link is invalid or has already been used.",
            code="VERIFY_TOKEN_INVALID",
        )
    if _as_aware(record.expires_at) < datetime.now(UTC):
        raise ValidationAppError(
            message="This verification link has expired. Please request a new one.",
            code="VERIFY_TOKEN_EXPIRED",
        )

    user = (await db.execute(select(User).where(User.id == record.user_id))).scalar_one_or_none()
    if not user or not user.is_active:
        raise ValidationAppError(
            message="The account for this verification link is unavailable.",
            code="VERIFY_USER_NOT_FOUND",
        )

    record.consumed_at = datetime.now(UTC)
    user.is_verified = True
    await db.flush()

    data = AuthResponseData(user=_user_dto(user), token=_session_token(user))
    return ResponseEnvelope[AuthResponseData](data=data)


@router.post(
    "/resend-verification",
    response_model=ResponseEnvelope[ResendVerificationResponseData],
    summary="Resend Verification Email",
    description=(
        "Sends a fresh verification link. The response never reveals whether the account exists."
    ),
)
async def resend_verification(
    payload: ResendVerificationRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[ResendVerificationResponseData]:
    """Issues a new verification token for an unverified account."""
    normalized_email = payload.email.lower().strip()
    auth_limiter.hit(f"verify:ip:{client_ip(request)}", *FORGOT_PER_IP)
    auth_limiter.hit(f"verify:email:{normalized_email}", *FORGOT_PER_EMAIL)

    stmt = select(User).where(User.email == normalized_email)
    user = (await db.execute(stmt)).scalar_one_or_none()

    dev_token: str | None = None
    if user and user.is_active and not user.is_verified:
        raw_token, emailed = await _issue_verification(db, user)
        if settings.is_development and not emailed:
            dev_token = raw_token

    data = ResendVerificationResponseData(
        message=GENERIC_RESEND_MESSAGE, dev_verification_token=dev_token
    )
    return ResponseEnvelope[ResendVerificationResponseData](data=data)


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

    # Only enforced when emails can actually be delivered.
    if settings.email_enabled and not user.is_verified:
        raise AppError(
            message="Please confirm your email address first. Check your inbox for the link.",
            code="AUTH_EMAIL_NOT_VERIFIED",
            status_code=403,
            details={"email": user.email},
        )

    data = AuthResponseData(user=_user_dto(user), token=_session_token(user))
    return ResponseEnvelope[AuthResponseData](data=data)


@router.post(
    "/forgot-password",
    response_model=ResponseEnvelope[ForgotPasswordResponseData],
    summary="Initiate Password Reset",
    description=(
        "Emails a time-limited reset link when a provider is configured (F1.AC4). Without one, "
        "the token is logged to the server console and returned only when "
        "ENVIRONMENT=development."
    ),
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[ForgotPasswordResponseData]:
    """Generates a password recovery token and delivers it by email (or logs it)."""
    normalized_email = payload.email.lower().strip()
    auth_limiter.hit(f"forgot:ip:{client_ip(request)}", *FORGOT_PER_IP)
    auth_limiter.hit(f"forgot:email:{normalized_email}", *FORGOT_PER_EMAIL)
    stmt = select(User).where(User.email == normalized_email)
    user = (await db.execute(stmt)).scalar_one_or_none()

    dev_token: str | None = None

    if user:
        raw_token = generate_reset_token()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=datetime.now(UTC)
                + timedelta(minutes=settings.RESET_TOKEN_EXPIRE_MINUTES),
            )
        )
        await db.flush()

        emailed = await send_password_reset_email(user.email, raw_token)
        if not emailed:
            # Operator-only fallback (docker logs): no provider, or the provider failed.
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
    stmt = select(PasswordResetToken).where(
        PasswordResetToken.token_hash == hash_token(payload.token),
        PasswordResetToken.consumed_at.is_(None),
    )
    token_record = (await db.execute(stmt)).scalar_one_or_none()

    if not token_record:
        raise ValidationAppError(
            message="Password reset token is invalid or has already been used.",
            code="RESET_TOKEN_INVALID",
        )

    if _as_aware(token_record.expires_at) < datetime.now(UTC):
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
    if settings.email_enabled:
        # The token arrived by email, which proves the user controls the mailbox.
        user.is_verified = True
    await db.flush()

    data = MessageResponseData(
        message="Password successfully reset. You may now log in with the new password."
    )
    return ResponseEnvelope[MessageResponseData](data=data)
