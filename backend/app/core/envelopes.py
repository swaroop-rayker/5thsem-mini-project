"""Typed JSON envelope definitions for API success and error responses."""

from datetime import UTC, datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


def current_utc_iso() -> str:
    """Returns current UTC timestamp formatted as ISO-8601 string."""
    return datetime.now(UTC).isoformat()


class ResponseMetadata(BaseModel):
    """Metadata attached to successful API responses."""

    timestamp: str = Field(default_factory=current_utc_iso)


class ResponseEnvelope(BaseModel, Generic[T]):
    """Standard success wrapper adhering to API-001 specification."""

    success: bool = True
    data: T
    metadata: ResponseMetadata = Field(default_factory=ResponseMetadata)


class ErrorDetail(BaseModel):
    """Detailed error object embedded in ErrorEnvelope."""

    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=current_utc_iso)


class ErrorEnvelope(BaseModel):
    """Standard error wrapper adhering to API-001 specification."""

    success: bool = False
    error: ErrorDetail
