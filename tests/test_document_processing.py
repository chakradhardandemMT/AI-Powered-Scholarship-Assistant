"""Unit tests for PDF validation, PyMuPDF extraction, temp cleanup, and heuristics."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from src.documents.file_validator import sanitize_display_filename, validate_pdf_upload
from src.documents.heuristic_analyzer import (
    detect_document_type_from_text,
    extract_candidate_fields,
)
from src.documents.pdf_extractor import extract_pdf_text
from src.models.enums import DocumentType, ExtractionStatus
from src.utils.exceptions import DocumentValidationError
from tests.conftest import make_blank_pdf_bytes, make_pdf_bytes


def test_validate_pdf_upload_accepts_valid_pdf() -> None:
    pdf_bytes = make_pdf_bytes("Sample marksheet content with percentage 84%.")
    name = validate_pdf_upload("../../folder/marksheet.pdf", pdf_bytes, max_size_mb=10)
    assert name == "marksheet.pdf"
    assert sanitize_display_filename("C:\\secret\\path\\doc.pdf") == "doc.pdf"


def test_validate_pdf_upload_rejects_bad_extension() -> None:
    with pytest.raises(DocumentValidationError):
        validate_pdf_upload("photo.png", b"%PDF-1.4 fake", max_size_mb=10)


def test_validate_pdf_upload_rejects_spoofed_header() -> None:
    with pytest.raises(DocumentValidationError):
        validate_pdf_upload("income.pdf", b"not actually a pdf file", max_size_mb=10)


def test_validate_pdf_upload_rejects_empty_and_oversized() -> None:
    with pytest.raises(DocumentValidationError):
        validate_pdf_upload("empty.pdf", b"", max_size_mb=10)
    huge = b"%PDF-1.4" + b"0" * (2 * 1024 * 1024)
    with pytest.raises(DocumentValidationError):
        validate_pdf_upload("huge.pdf", huge, max_size_mb=1)


def test_validate_pdf_upload_10mb_exact_boundary() -> None:
    ten_mb = 10 * 1024 * 1024
    exact_limit_pdf = b"%PDF-1.4" + b"0" * (ten_mb - len(b"%PDF-1.4"))
    assert len(exact_limit_pdf) == ten_mb
    assert validate_pdf_upload("exact_10mb.pdf", exact_limit_pdf, max_size_mb=10) == "exact_10mb.pdf"

    over_limit_pdf = exact_limit_pdf + b"0"
    with pytest.raises(DocumentValidationError) as exc_info:
        validate_pdf_upload("over_10mb.pdf", over_limit_pdf, max_size_mb=10)
    assert "10 MB" in exc_info.value.user_message


def test_extract_pdf_text_and_cleans_up_temp_files() -> None:
    before = set(Path(tempfile.gettempdir()).glob("scholarship_tmp_*.pdf"))
    pdf_bytes = make_pdf_bytes(
        "Income Certificate. Annual Family Income: Rs. 2,10,000 for Academic Year 2025-26."
    )
    extracted = extract_pdf_text("income.pdf", pdf_bytes, min_text_chars=20)
    after = set(Path(tempfile.gettempdir()).glob("scholarship_tmp_*.pdf"))

    assert extracted.extraction_status == ExtractionStatus.EXTRACTED
    assert "2,10,000" in extracted.extracted_text
    assert extracted.page_count == 1
    assert before == after  # Temp file deleted immediately


def test_extract_blank_pdf_flags_scanned_or_empty() -> None:
    pdf_bytes = make_blank_pdf_bytes()
    extracted = extract_pdf_text("scan.pdf", pdf_bytes, min_text_chars=20)
    assert extracted.extraction_status == ExtractionStatus.SCANNED_OR_EMPTY
    assert "OCR is not supported" in extracted.status_message


def test_extract_corrupted_pdf_cleans_up_temp_file() -> None:
    before = set(Path(tempfile.gettempdir()).glob("scholarship_tmp_*.pdf"))
    extracted = extract_pdf_text("broken.pdf", b"%PDF-1.4 corrupted garbage bytes", min_text_chars=20)
    after = set(Path(tempfile.gettempdir()).glob("scholarship_tmp_*.pdf"))

    assert extracted.extraction_status == ExtractionStatus.CORRUPTED_OR_UNREADABLE
    assert before == after


def test_heuristic_doc_classification_and_field_extraction() -> None:
    text = (
        "Statement of Marks - Semester 4 Examination 2025-26. "
        "Total Percentage: 82.5% CGPA: 8.65."
    )
    assert detect_document_type_from_text(text) == DocumentType.MARKSHEET
    fields = extract_candidate_fields(text)
    labels = {f.label for f in fields}
    assert "Detected Percentage" in labels
    assert "Detected CGPA" in labels
    assert all(not f.is_verified for f in fields)

    income_text = "Income Certificate issued by Tahsildar. Annual Family Income Rs. 1,85,000."
    assert detect_document_type_from_text(income_text) == DocumentType.INCOME_CERTIFICATE
    inc_fields = extract_candidate_fields(income_text)
    assert any("185,000" in f.value for f in inc_fields)
