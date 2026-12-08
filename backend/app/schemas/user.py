"""Schemas for user profile management and settings preferences."""

from pydantic import BaseModel, Field, field_validator

from app.core.password_policy import MAX_PASSWORD_LENGTH, ensure_strong_password


class UserProfileDTO(BaseModel):
    """User profile data including cumulative diagnosis count adhering to F5.AC1."""

    id: str
    email: str
    full_name: str | None = None
    is_verified: bool = False
    total_diagnoses: int = 0
    created_at: str


class PasswordChangeRequest(BaseModel):
    """Payload for authenticated password modification adhering to F5.AC2."""

    current_password: str = Field(..., max_length=MAX_PASSWORD_LENGTH)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Applies the shared password policy (email check happens in the endpoint)."""
        return ensure_strong_password(v)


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
