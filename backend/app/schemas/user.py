"""Schemas for user profile management and settings preferences."""

import re

from pydantic import BaseModel, Field, field_validator


class UserProfileDTO(BaseModel):
    """User profile data including cumulative diagnosis count adhering to F5.AC1."""

    id: str
    email: str
    full_name: str | None = None
    total_diagnoses: int = 0
    created_at: str


class PasswordChangeRequest(BaseModel):
    """Payload for authenticated password modification adhering to F5.AC2."""

    current_password: str
    new_password: str = Field(..., min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Enforces complexity requirement: >=8 chars, >=1 uppercase, >=1 digit."""
        if not re.search(r"[A-Z]", v):
            raise ValueError("New password must contain at least one uppercase letter.")
        if not re.search(r"\d", v):
            raise ValueError("New password must contain at least one numeric digit.")
        return v


class UserPreferenceDTO(BaseModel):
    """User appearance preference data representation."""

    theme: str
    updated_at: str


class UserPreferenceUpdateRequest(BaseModel):
    """Payload for updating theme preference adhering to F5.AC3."""

    theme: str = Field(..., description="Theme mode: dark, light, or high-contrast")

    @field_validator("theme")
    @classmethod
    def validate_theme_value(cls, v: str) -> str:
        """Restricts theme to validated design system values."""
        allowed = {"dark", "light", "high-contrast"}
        if v.lower() not in allowed:
            raise ValueError(f"Theme must be one of {allowed}")
        return v.lower()
