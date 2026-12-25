"""Unit tests for MissingDocumentMatcher including filename-spoofing prevention."""

from __future__ import annotations

from src.database.repository import ScholarshipRepository
from src.models.document import DocumentAnalysisResult
from src.models.enums import DocumentType, ExtractionStatus, MissingDocStatus
from src.services.missing_doc_matcher import MissingDocumentMatcher


def test_filename_spoofing_is_not_accepted_as_match(repo: ScholarshipRepository) -> None:
    scholarship = repo.get_scholarship_detail("SYN-CENT-001")
    # Student uploads a file named "income_certificate.pdf", but text was unrelated -> UNKNOWN.
    spoofed = DocumentAnalysisResult(
        file_name="income_certificate.pdf",
        file_size_bytes=1024,
        page_count=1,
        char_count=120,
        extraction_status=ExtractionStatus.EXTRACTED,
        status_message="Extracted.",
        detected_doc_type=DocumentType.UNKNOWN,
    )
    summary = MissingDocumentMatcher().compare(scholarship, [spoofed])
    assert "Annual Family Income Certificate" in summary.missing_mandatory_docs
    assert "income_certificate.pdf" in summary.unidentified_files
    assert summary.identified_docs == []


def test_content_matched_and_optional_docs_handled(repo: ScholarshipRepository) -> None:
    scholarship = repo.get_scholarship_detail("SYN-CENT-001")
    docs = [
        DocumentAnalysisResult(
            file_name="upload1.pdf",
            file_size_bytes=2000,
            page_count=1,
            char_count=200,
            extraction_status=ExtractionStatus.EXTRACTED,
            status_message="OK",
            detected_doc_type=DocumentType.MARKSHEET,
        ),
        DocumentAnalysisResult(
            file_name="upload2.pdf",
            file_size_bytes=2000,
            page_count=1,
            char_count=200,
            extraction_status=ExtractionStatus.EXTRACTED,
            status_message="OK",
            detected_doc_type=DocumentType.INCOME_CERTIFICATE,
        ),
        DocumentAnalysisResult(
            file_name="upload3.pdf",
            file_size_bytes=2000,
            page_count=1,
            char_count=200,
            extraction_status=ExtractionStatus.EXTRACTED,
            status_message="OK",
            detected_doc_type=DocumentType.BONAFIDE_CERTIFICATE,
        ),
    ]
    summary = MissingDocumentMatcher().compare(scholarship, docs)
    assert summary.missing_mandatory_docs == []
    assert len(summary.missing_optional_docs) == 1  # Disability cert is optional
    assert len(summary.identified_docs) == 3


def test_scanned_pdf_flagged_for_manual_review(repo: ScholarshipRepository) -> None:
    scholarship = repo.get_scholarship_detail("SYN-PRIV-002")
    scanned = DocumentAnalysisResult(
        file_name="scanned_marksheet.pdf",
        file_size_bytes=5000,
        page_count=1,
        char_count=0,
        extraction_status=ExtractionStatus.SCANNED_OR_EMPTY,
        status_message="Scanned.",
        detected_doc_type=DocumentType.UNKNOWN,
    )
    summary = MissingDocumentMatcher().compare(scholarship, [scanned])
    assert "scanned_marksheet.pdf" in summary.manual_review_files
    assert all(item.status == MissingDocStatus.NEEDS_MANUAL_REVIEW for item in summary.required_items)


def test_student_manual_confirmation_resolves_match(repo: ScholarshipRepository) -> None:
    scholarship = repo.get_scholarship_detail("SYN-PRIV-002")
    reviewed = DocumentAnalysisResult(
        file_name="scan_ok.pdf",
        file_size_bytes=3000,
        page_count=1,
        char_count=0,
        extraction_status=ExtractionStatus.SCANNED_OR_EMPTY,
        status_message="Scanned.",
        detected_doc_type=DocumentType.UNKNOWN,
        student_confirmed_doc_type=DocumentType.MARKSHEET,
    )
    summary = MissingDocumentMatcher().compare(scholarship, [reviewed])
    assert "CGPA Grade Sheet / Marksheet" in summary.identified_docs
    assert "Bonafide Certificate" in summary.missing_mandatory_docs
