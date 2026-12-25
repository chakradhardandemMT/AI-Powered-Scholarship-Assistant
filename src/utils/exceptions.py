"""Custom typed exception hierarchy for clear, user-friendly error handling."""

from __future__ import annotations


class AppError(Exception):
    """Base application exception with a safe, student-facing message."""

    def __init__(self, user_message: str, detail: str | None = None) -> None:
        super().__init__(detail or user_message)
        self.user_message = user_message
        self.detail = detail or user_message


class DatabaseError(AppError):
    """Raised when SQLite initialization, connection, or query execution fails."""


class NotFoundError(AppError):
    """Raised when a requested scholarship or resource does not exist."""


class InputValidationError(AppError):
    """Raised when student or maintainer input fails validation."""

    def __init__(
        self,
        user_message: str,
        field_errors: list[str] | None = None,
        detail: str | None = None,
    ) -> None:
        super().__init__(user_message=user_message, detail=detail)
        self.field_errors = field_errors or []


class DocumentValidationError(AppError):
    """Raised when an uploaded file fails extension, signature, or size validation."""


class DocumentExtractionError(AppError):
    """Raised when text extraction encounters an unexpected fatal error."""


class AIServiceUnavailableError(AppError):
    """Raised when Ollama is offline, unreachable, or times out."""


class AIResponseError(AppError):
    """Raised when Ollama returns an HTTP error or invalid/unparseable structured output."""


class ReportGenerationError(AppError):
    """Raised when generating the downloadable PDF report fails."""
