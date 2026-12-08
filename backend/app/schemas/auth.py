"""Schemas for authentication, registration, and password recovery."""

from pydantic import BaseModel, EmailStr, Field, ValidationInfo, field_validator

from app.core.password_policy import MAX_PASSWORD_LENGTH, ensure_strong_password


class UserRegisterRequest(BaseModel):
    """Payload for registering a new user account adhering to F1.AC1."""

    email: EmailStr
    password: str = Field(
        ...,
        description=(
            "8-128 characters with at least 1 uppercase letter, 1 lowercase letter and 1 digit. "
            "Common passwords and passwords containing the email username are rejected."
        ),
    )
    full_name: str | None = Field(default=None, max_length=120)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str, info: ValidationInfo) -> str:
        """Applies the shared password policy, including the email-username check."""
        return ensure_strong_password(v, email=info.data.get("email"))


class UserLoginRequest(BaseModel):
    """Payload for authenticating user credentials adhering to F1.AC3."""

    email: EmailStr
    password: str = Field(..., max_length=MAX_PASSWORD_LENGTH)


class TokenDTO(BaseModel):
    """JWT access token representation."""

    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int = 3600


class UserDTO(BaseModel):
    """Public user identity representation."""

    id: str
    email: str
    full_name: str | None = None
    is_verified: bool = False
    created_at: str


class AuthResponseData(BaseModel):
    """Data payload for registration, login and email-verification success responses.

    When an email provider is configured, registration returns token=None and
    verification_required=True: the session starts only after the mailbox link is clicked.
    """

    user: UserDTO
    token: TokenDTO | None = None
    verification_required: bool = False
    verification_email_sent: bool = False
    # Populated only when ENVIRONMENT=development and no email provider is configured.
    dev_verification_token: str | None = None


class VerifyEmailRequest(BaseModel):
    """Payload carrying the single-use token from the verification email link."""

    token: str = Field(..., min_length=10, max_length=256)


class ResendVerificationRequest(BaseModel):
    """Payload for requesting a fresh verification email."""

    email: EmailStr


class ResendVerificationResponseData(BaseModel):
    """Generic response (identical whether or not the account exists)."""

    message: str
    dev_verification_token: str | None = None


class ForgotPasswordRequest(BaseModel):
    """Payload for requesting password recovery reset link adhering to F1.AC4."""

    email: EmailStr


class ForgotPasswordResponseData(BaseModel):
    """Response payload for password reset initiation.

    dev_reset_token is only populated when ENVIRONMENT=development; in any other
    environment returning it would let anyone reset any account's password.
    """

    message: str
    dev_reset_token: str | None = None


class ResetPasswordRequest(BaseModel):
    """Payload for submitting new password with reset token adhering to F1.AC5."""

    token: str = Field(..., min_length=10, max_length=256)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password_strength(cls, v: str) -> str:
        """Applies the shared password policy (email check happens in the endpoint)."""
        return ensure_strong_password(v)


class MessageResponseData(BaseModel):
    """Generic confirmation message payload."""

    message: str
