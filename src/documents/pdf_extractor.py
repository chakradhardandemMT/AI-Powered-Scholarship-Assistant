"""Temporary-file PDF text extraction using PyMuPDF with guaranteed cleanup."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import fitz

from src.models.document import ExtractedDocument
from src.models.enums import ExtractionStatus
from src.utils.logger import get_logger

logger = get_logger(__name__)


def extract_pdf_text(
    display_name: str,
    file_bytes: bytes,
    min_text_chars: int = 20,
) -> ExtractedDocument:
    """Write bytes to an isolated temp file, extract selectable text, and delete immediately."""
    temp_path: Path | None = None
    doc: fitz.Document | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix="scholarship_tmp_",
            suffix=".pdf",
            delete=False,
        ) as tmp:
            tmp.write(file_bytes)
            temp_path = Path(tmp.name)

        try:
            doc = fitz.open(str(temp_path))
        except Exception as exc:
            logger.warning("PyMuPDF failed to open uploaded PDF (size=%d bytes): %s", len(file_bytes), type(exc).__name__)
            return ExtractedDocument(
                file_name=display_name,
                file_size_bytes=len(file_bytes),
                page_count=0,
                char_count=0,
                extraction_status=ExtractionStatus.CORRUPTED_OR_UNREADABLE,
                extracted_text="",
                status_message=(
                    "This PDF could not be opened or appears corrupted/unreadable. "
                    "Please re-export the file or verify it manually."
                ),
            )

        if doc.needs_pass:
            return ExtractedDocument(
                file_name=display_name,
                file_size_bytes=len(file_bytes),
                page_count=len(doc),
                char_count=0,
                extraction_status=ExtractionStatus.CORRUPTED_OR_UNREADABLE,
                extracted_text="",
                status_message=(
                    "This PDF is password-protected and cannot be read automatically. "
                    "Please upload an unlocked copy or review it manually."
                ),
            )

        page_count = len(doc)
        pages_text: list[str] = []
        for page in doc:
            pages_text.append(page.get_text("text") or "")

        combined_text = "\n".join(pages_text).strip()
        non_ws_len = len("".join(combined_text.split()))

        if non_ws_len < min_text_chars:
            return ExtractedDocument(
                file_name=display_name,
                file_size_bytes=len(file_bytes),
                page_count=page_count,
                char_count=non_ws_len,
                extraction_status=ExtractionStatus.SCANNED_OR_EMPTY,
                extracted_text=combined_text,
                status_message=(
                    "No sufficient selectable text was found in this PDF. It appears to be "
                    "scanned, image-only, or blank. OCR is not supported in this MVP, so "
                    "please review this document manually."
                ),
            )

        logger.info("Extracted text from uploaded PDF (pages=%d, chars=%d)", page_count, non_ws_len)
        return ExtractedDocument(
            file_name=display_name,
            file_size_bytes=len(file_bytes),
            page_count=page_count,
            char_count=non_ws_len,
            extraction_status=ExtractionStatus.EXTRACTED,
            extracted_text=combined_text,
            status_message=f"Successfully extracted selectable text from {page_count} page(s).",
        )
    finally:
        if doc is not None:
            try:
                doc.close()
            except Exception:
                pass
        if temp_path is not None and temp_path.exists():
            try:
                os.unlink(temp_path)
            except OSError:
                logger.error("Failed to remove temporary PDF file: %s", temp_path.name)
