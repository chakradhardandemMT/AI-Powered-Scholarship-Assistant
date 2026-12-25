"""Security validation for uploaded supporting documents (MVP: PDF only)."""

from __future__ import annotations

from pathlib import Path

from src.utils.exceptions import DocumentValidationError

PDF_MAGIC_HEADER = b"%PDF-"


def sanitize_display_filename(raw_name: str) -> str:
    """Strip directory components to produce a safe display-only filename."""
    cleaned = Path(raw_name or "uploaded_document.pdf").name.strip()
    return cleaned or "uploaded_document.pdf"


def validate_pdf_upload(
    file_name: str,
    file_bytes: bytes,
    max_size_mb: int = 10,
) -> str:
    """Validate extension, non-empty content, max size, and PDF magic bytes.

    Returns a sanitized display-only filename. Never use it as a disk path.
    """
    display_name = sanitize_display_filename(file_name)
    if not display_name.lower().endswith(".pdf"):
        raise DocumentValidationError(
            user_message=(
                f"'{display_name}' is not a PDF file. In this MVP, only selectable-text PDF "
                "documents (.pdf) are supported."
            )
        )

    if not file_bytes or len(file_bytes) == 0:
        raise DocumentValidationError(
            user_message=f"'{display_name}' is empty. Please upload a valid PDF document."
        )

    max_bytes = max_size_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        size_mb = len(file_bytes) / (1024 * 1024)
        raise DocumentValidationError(
            user_message=(
                f"'{display_name}' is {size_mb:.1f} MB, which exceeds the {max_size_mb} MB "
                "upload limit. Please upload a smaller PDF."
            )
        )

    if PDF_MAGIC_HEADER not in file_bytes[:16]:
        raise DocumentValidationError(
            user_message=(
                f"'{display_name}' does not appear to be a valid PDF file (missing PDF header). "
                "Please export or save the document as a standard PDF and try again."
            )
        )

    return display_name
