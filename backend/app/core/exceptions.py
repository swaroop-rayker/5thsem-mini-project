"""Typed application exception hierarchy for deterministic error handling."""

from typing import Any


class AppError(Exception):
    """Base application exception for all domain and operational errors."""

    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_SERVER_ERROR",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class EntityNotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    def __init__(
        self,
        message: str = "Requested resource not found.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code="NOT_FOUND",
            status_code=404,
            details=details,
        )


class AuthenticationError(AppError):
    """Raised when authentication credentials or tokens are invalid."""

    def __init__(
        self,
        message: str = "Invalid authentication credentials.",
        code: str = "AUTH_UNAUTHORIZED",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code=code,
            status_code=401,
            details=details,
        )


class ValidationAppError(AppError):
    """Raised when domain-level payload validation fails."""

    def __init__(
        self,
        message: str = "Provided payload failed business validation.",
        code: str = "VALIDATION_ERROR",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code=code,
            status_code=422,
            details=details,
        )


class InferenceAppError(AppError):
    """Raised when model loading, tensor processing, or inference fails."""

    def __init__(
        self,
        message: str = "Deep learning inference service failure.",
        code: str = "INFERENCE_FAILED",
        status_code: int = 503,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code=code,
            status_code=status_code,
            details=details,
        )
