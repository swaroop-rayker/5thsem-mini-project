"""Schemas for authentication, registration, and password recovery."""

import re

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRegisterRequest(BaseModel):
    """Payload for registering a new user account adhering to F1.AC1."""

    email: EmailStr
    password: str = Field(
        ...,
        min_length=8,
        description="Minimum 8 characters, at least 1 uppercase letter and 1 digit.",
    )
    full_name: str | None = Field(default=None, max_length=120)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Enforces complexity requirement: >=8 chars, >=1 uppercase, >=1 digit."""
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter.")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one numeric digit.")
        return v


class UserLoginRequest(BaseModel):
    """Payload for authenticating user credentials adhering to F1.AC3."""

    email: EmailStr
    password: str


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
    created_at: str


class AuthResponseData(BaseModel):
    """Data payload for registration and login success responses."""

    user: UserDTO
    token: TokenDTO


class ForgotPasswordRequest(BaseModel):
    """Payload for requesting password recovery reset link adhering to F1.AC4."""

    email: EmailStr


class ForgotPasswordResponseData(BaseModel):
    """Response payload for password reset initiation."""

    message: str
    dev_reset_token: str | None = None


class ResetPasswordRequest(BaseModel):
    """Payload for submitting new password with reset token adhering to F1.AC5."""

    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_new_password_strength(cls, v: str) -> str:
        """Enforces complexity requirement: >=8 chars, >=1 uppercase, >=1 digit."""
        if not re.search(r"[A-Z]", v):
            raise ValueError("New password must contain at least one uppercase letter.")
        if not re.search(r"\d", v):
            raise ValueError("New password must contain at least one numeric digit.")
        return v


class MessageResponseData(BaseModel):
    """Generic confirmation message payload."""

    message: str
