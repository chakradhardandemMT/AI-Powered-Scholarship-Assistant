"""Application service wrapping PDF assessment report generation."""

from __future__ import annotations

from src.models.ai import AIExplanationResponse
from src.models.document import DocumentAnalysisResult, MissingDocumentSummary
from src.models.eligibility import EligibilityAssessment
from src.models.scholarship import ScholarshipDetail
from src.models.student import StudentProfileInput
from src.reports.pdf_generator import generate_assessment_pdf_bytes


class ReportService:
    """Produces downloadable PDF bytes from authoritative assessment objects."""

    def generate_pdf_report(
        self,
        scholarship: ScholarshipDetail,
        student_input: StudentProfileInput,
        assessment: EligibilityAssessment,
        missing_docs: MissingDocumentSummary | None = None,
        document_results: list[DocumentAnalysisResult] | None = None,
        ai_explanation: AIExplanationResponse | None = None,
    ) -> bytes:
        return generate_assessment_pdf_bytes(
            scholarship=scholarship,
            student_input=student_input,
            assessment=assessment,
            missing_docs=missing_docs,
            document_results=document_results,
            ai_explanation=ai_explanation,
        )
