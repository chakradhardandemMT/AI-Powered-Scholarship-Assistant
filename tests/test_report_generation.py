"""Unit tests for in-memory PDF preliminary assessment report generation."""

from __future__ import annotations

import fitz

from src.database.repository import ScholarshipRepository
from src.models.ai import AIExplanationResponse
from src.models.document import DocumentAnalysisResult
from src.models.enums import DocumentType, ExtractionStatus, OverallEligibilityStatus
from src.models.student import StudentProfileInput
from src.services.eligibility_engine import EligibilityEngine
from src.services.missing_doc_matcher import MissingDocumentMatcher
from src.services.report_service import ReportService


def _extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        return "\n".join(page.get_text("text") for page in doc)
    finally:
        doc.close()


def test_generate_full_pdf_report_reflects_python_assessment(repo: ScholarshipRepository) -> None:
    scholarship = repo.get_scholarship_detail("SYN-CENT-001")
    student = StudentProfileInput(
        education_level="Undergraduate",
        marks_percentage=55.0,  # fails >= 60%
        annual_family_income=200000,
        # age omitted -> UNKNOWN
    )
    assessment = EligibilityEngine().evaluate(scholarship, student)
    assert assessment.overall_status == OverallEligibilityStatus.NOT_ELIGIBLE

    doc_result = DocumentAnalysisResult(
        file_name="marksheet_sample.pdf",
        file_size_bytes=2048,
        page_count=1,
        char_count=180,
        extraction_status=ExtractionStatus.EXTRACTED,
        status_message="OK",
        detected_doc_type=DocumentType.MARKSHEET,
        summary="Sample marksheet summary.",
    )
    missing_docs = MissingDocumentMatcher().compare(scholarship, [doc_result])
    ai_explanation = AIExplanationResponse(
        summary="You did not meet the minimum 60% marks requirement.",
        next_steps=["Verify official rules for any relaxations."],
    )

    pdf_bytes = ReportService().generate_pdf_report(
        scholarship=scholarship,
        student_input=student,
        assessment=assessment,
        missing_docs=missing_docs,
        document_results=[doc_result],
        ai_explanation=ai_explanation,
    )
    assert pdf_bytes.startswith(b"%PDF-")
    extracted = " ".join(_extract_text_from_pdf_bytes(pdf_bytes).split())
    assert "NOT ELIGIBLE" in extracted
    assert "SAMPLE / SYNTHETIC" in extracted
    assert "Minimum Academic Percentage" in extracted
    assert "Applicant Age Range" in extracted
    assert "Annual Family Income Certificate" in extracted
    assert "Rs. 2,00,000" in extracted
    assert "NOT an official scholarship approval" in extracted
    assert "You did not meet the minimum 60% marks" in extracted


def test_generate_pdf_report_without_ai_or_documents(repo: ScholarshipRepository) -> None:
    scholarship = repo.get_scholarship_detail("SYN-STAT-002")
    student = StudentProfileInput(
        domicile_state="Karnataka",
        gender="Female",
        marks_percentage=72.0,
        annual_family_income=250000,
    )
    assessment = EligibilityEngine().evaluate(scholarship, student)
    pdf_bytes = ReportService().generate_pdf_report(
        scholarship=scholarship,
        student_input=student,
        assessment=assessment,
    )
    assert pdf_bytes.startswith(b"%PDF-")
    extracted = _extract_text_from_pdf_bytes(pdf_bytes)
    assert "LIKELY ELIGIBLE" in extracted
    assert "Document check was not run" in extracted
