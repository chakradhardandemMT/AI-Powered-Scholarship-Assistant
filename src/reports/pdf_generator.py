"""In-memory PDF preliminary assessment report generator using fpdf2."""

from __future__ import annotations

from fpdf import FPDF

from src.models.ai import AIExplanationResponse
from src.models.document import DocumentAnalysisResult, MissingDocumentSummary
from src.models.eligibility import EligibilityAssessment
from src.models.enums import OverallEligibilityStatus
from src.models.scholarship import ScholarshipDetail
from src.models.student import StudentProfileInput
from src.utils.exceptions import ReportGenerationError
from src.utils.formatting import (
    PRELIMINARY_DISCLAIMER,
    SYNTHETIC_BADGE,
    format_date,
    format_inr,
    format_optional_text,
    sanitize_pdf_text,
)


class _AssessmentPDF(FPDF):
    def header(self) -> None:
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(30, 58, 138)
        self.cell(0, 7, "AI-Powered Scholarship Assistant - Preliminary Assessment Report", align="L")
        self.ln(8)
        self.set_draw_color(200, 210, 225)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(3)

    def footer(self) -> None:
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110, 110, 110)
        self.cell(
            0,
            6,
            f"Preliminary guidance only - Not an official decision | Page {self.page_no()}/{{nb}}",
            align="C",
        )


def _add_section_title(pdf: _AssessmentPDF, title: str) -> None:
    pdf.ln(3)
    pdf.set_fill_color(235, 241, 250)
    pdf.set_text_color(20, 40, 90)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, sanitize_pdf_text(title), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1.5)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "", 9.5)


def _add_kv(pdf: _AssessmentPDF, key: str, value: str) -> None:
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(52, 5.5, sanitize_pdf_text(f"{key}:"))
    pdf.set_font("Helvetica", "", 9.5)
    pdf.multi_cell(0, 5.5, sanitize_pdf_text(value), new_x="LMARGIN", new_y="NEXT")


def _student_input_rows(profile: StudentProfileInput) -> list[tuple[str, str]]:
    mapping = [
        ("Age", str(profile.resolved_age()) if profile.resolved_age() is not None else None),
        ("Date of Birth", profile.date_of_birth.isoformat() if profile.date_of_birth else None),
        ("State of Domicile", profile.domicile_state),
        ("Gender", profile.gender),
        ("Category", profile.category),
        (
            "Minority Status",
            ("Yes" if profile.minority_status else "No") if profile.minority_status is not None else None,
        ),
        (
            "Disability Status",
            ("Yes" if profile.disability_status else "No") if profile.disability_status is not None else None,
        ),
        ("Education Level", profile.education_level),
        ("Course / Stream", profile.course_stream),
        ("Academic Year", str(profile.academic_year) if profile.academic_year is not None else None),
        ("Marks Percentage", f"{profile.marks_percentage:g}%" if profile.marks_percentage is not None else None),
        ("CGPA", f"{profile.cgpa:g}" if profile.cgpa is not None else None),
        (
            "Previous Exam %",
            f"{profile.previous_exam_percentage:g}%" if profile.previous_exam_percentage is not None else None,
        ),
        ("Institution Type", profile.institution_type),
        (
            "Annual Family Income",
            format_inr(profile.annual_family_income, pdf_safe=True)
            if profile.annual_family_income is not None
            else None,
        ),
        ("Income Category", profile.income_category),
    ]
    return [(k, v) for k, v in mapping if v is not None]


def generate_assessment_pdf_bytes(
    scholarship: ScholarshipDetail,
    student_input: StudentProfileInput,
    assessment: EligibilityAssessment,
    missing_docs: MissingDocumentSummary | None = None,
    document_results: list[DocumentAnalysisResult] | None = None,
    ai_explanation: AIExplanationResponse | None = None,
) -> bytes:
    """Render the full preliminary assessment report as in-memory PDF bytes."""
    try:
        pdf = _AssessmentPDF(orientation="P", unit="mm", format="A4")
        pdf.alias_nb_pages()
        pdf.set_auto_page_break(auto=True, margin=16)
        pdf.add_page()

        # Overall status banner
        status_colors = {
            OverallEligibilityStatus.LIKELY_ELIGIBLE: (220, 245, 226, 20, 95, 45),
            OverallEligibilityStatus.NOT_ELIGIBLE: (252, 225, 225, 140, 25, 25),
            OverallEligibilityStatus.NEEDS_REVIEW: (255, 243, 210, 130, 85, 0),
        }
        br, bg, bb, tr, tg, tb = status_colors[assessment.overall_status]
        pdf.set_fill_color(br, bg, bb)
        pdf.set_text_color(tr, tg, tb)
        pdf.set_font("Helvetica", "B", 13)
        status_banner = f"Overall Preliminary Result: {assessment.overall_status.label.upper()}"
        pdf.cell(0, 10, sanitize_pdf_text(status_banner), fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
        pdf.set_text_color(40, 40, 40)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(0, 5.5, sanitize_pdf_text(assessment.summary_message), new_x="LMARGIN", new_y="NEXT")

        # Section 1: Scholarship Details
        _add_section_title(pdf, "1. Scholarship Details")
        title_text = (
            f"{scholarship.name} {SYNTHETIC_BADGE}" if scholarship.is_synthetic else scholarship.name
        )
        _add_kv(pdf, "Scholarship", title_text)
        _add_kv(pdf, "Scholarship ID", scholarship.scholarship_id)
        _add_kv(pdf, "Provider", f"{scholarship.provider_name} ({scholarship.provider_type.label})")
        _add_kv(pdf, "Assessment Date (UTC)", assessment.assessed_at.strftime("%d %b %Y %H:%M UTC"))
        _add_kv(pdf, "Benefits / Amount", format_optional_text(scholarship.amount_benefits))
        _add_kv(
            pdf,
            "Application Window",
            f"{format_date(scholarship.start_date)} to {format_date(scholarship.closing_date)}",
        )
        _add_kv(pdf, "Official Source URL", format_optional_text(scholarship.official_source_url))
        _add_kv(pdf, "Application URL", format_optional_text(scholarship.application_url))
        _add_kv(pdf, "Last Verified Date", format_date(scholarship.last_verified_date))

        # Section 2: Student-Provided Information
        _add_section_title(pdf, "2. Relevant Student-Provided Information (Ephemeral)")
        rows = _student_input_rows(student_input)
        if rows:
            for k, v in rows:
                _add_kv(pdf, k, v)
        else:
            pdf.multi_cell(0, 5.5, "No student attributes were provided.", new_x="LMARGIN", new_y="NEXT")

        # Section 3: Criterion-Wise Evaluation
        _add_section_title(pdf, "3. Criterion-Wise Evaluation (Authoritative Python Engine)")
        if not assessment.criterion_results:
            pdf.multi_cell(
                0,
                5.5,
                "No structured criteria were defined for this scholarship. Verify manually on the official source.",
                new_x="LMARGIN",
                new_y="NEXT",
            )
        else:
            for item in assessment.criterion_results:
                req_tag = "Mandatory" if item.is_mandatory else "Optional"
                header = f"[{item.status.value}] {item.criterion_label} ({req_tag})"
                pdf.set_font("Helvetica", "B", 9.5)
                pdf.multi_cell(0, 5.2, sanitize_pdf_text(header), new_x="LMARGIN", new_y="NEXT")
                pdf.set_font("Helvetica", "", 9)
                detail_line = (
                    f"  Expected: {item.expected_value_display} | Provided: {item.student_value_display}\n"
                    f"  Reason: {item.reason}"
                )
                pdf.multi_cell(0, 4.8, sanitize_pdf_text(detail_line), new_x="LMARGIN", new_y="NEXT")
                pdf.ln(1)

        # Section 4: Failed & Unknown Mandatory Criteria Summary
        _add_section_title(pdf, "4. Failed & Unknown Mandatory Criteria")
        if assessment.failed_criteria:
            pdf.set_font("Helvetica", "B", 9.5)
            pdf.cell(0, 5.5, "Failed Mandatory Criteria:", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 9)
            for c in assessment.failed_criteria:
                pdf.multi_cell(0, 4.8, sanitize_pdf_text(f"  - {c.criterion_label}: {c.reason}"), new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.multi_cell(0, 5, "Failed Mandatory Criteria: None", new_x="LMARGIN", new_y="NEXT")

        if assessment.unknown_criteria:
            pdf.set_font("Helvetica", "B", 9.5)
            pdf.cell(0, 5.5, "Unknown Criteria Requiring Review:", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 9)
            for c in assessment.unknown_criteria:
                pdf.multi_cell(0, 4.8, sanitize_pdf_text(f"  - {c.criterion_label}: {c.reason}"), new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.multi_cell(0, 5, "Unknown Mandatory Criteria: None", new_x="LMARGIN", new_y="NEXT")

        # Section 5: Missing Required Documents
        _add_section_title(pdf, "5. Missing Required Documents Check")
        if missing_docs is None:
            pdf.multi_cell(
                0,
                5,
                "Document check was not run in this session. Review the scholarship's required document list before applying.",
                new_x="LMARGIN",
                new_y="NEXT",
            )
        else:
            _add_kv(
                pdf,
                "Missing Mandatory",
                ", ".join(missing_docs.missing_mandatory_docs) if missing_docs.missing_mandatory_docs else "None",
            )
            _add_kv(
                pdf,
                "Missing Optional",
                ", ".join(missing_docs.missing_optional_docs) if missing_docs.missing_optional_docs else "None",
            )
            _add_kv(
                pdf,
                "Identified Docs",
                ", ".join(missing_docs.identified_docs) if missing_docs.identified_docs else "None",
            )
            if missing_docs.manual_review_files:
                _add_kv(pdf, "Manual Review Files", ", ".join(missing_docs.manual_review_files))
            if missing_docs.unidentified_files:
                _add_kv(pdf, "Unidentified Files", ", ".join(missing_docs.unidentified_files))

        # Section 6: Document Analysis Summary
        if document_results:
            _add_section_title(pdf, "6. Uploaded Document Analysis Summary (Unverified)")
            for doc in document_results:
                line = (
                    f"- {doc.file_name} | Extraction: {doc.extraction_status.value} | "
                    f"Resolved Type: {doc.resolved_doc_type.label}"
                )
                pdf.multi_cell(0, 5, sanitize_pdf_text(line), new_x="LMARGIN", new_y="NEXT")
                if doc.summary:
                    pdf.set_font("Helvetica", "I", 9)
                    pdf.multi_cell(0, 4.6, sanitize_pdf_text(f"  Summary: {doc.summary}"), new_x="LMARGIN", new_y="NEXT")
                    pdf.set_font("Helvetica", "", 9.5)

        # Section 7: AI Explanation (Optional)
        if ai_explanation is not None:
            _add_section_title(pdf, "7. AI-Generated Plain-Language Explanation")
            pdf.multi_cell(0, 5.2, sanitize_pdf_text(ai_explanation.summary), new_x="LMARGIN", new_y="NEXT")
            if ai_explanation.next_steps:
                pdf.ln(1)
                pdf.set_font("Helvetica", "B", 9.5)
                pdf.cell(0, 5, "Suggested Next Steps:", new_x="LMARGIN", new_y="NEXT")
                pdf.set_font("Helvetica", "", 9)
                for step in ai_explanation.next_steps:
                    pdf.multi_cell(0, 4.8, sanitize_pdf_text(f"  - {step}"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "I", 8.5)
            pdf.multi_cell(0, 4.5, sanitize_pdf_text(ai_explanation.disclaimer), new_x="LMARGIN", new_y="NEXT")

        # Disclaimer
        _add_section_title(pdf, "Disclaimer")
        if scholarship.is_synthetic:
            pdf.set_font("Helvetica", "B", 9)
            pdf.multi_cell(
                0,
                5,
                sanitize_pdf_text(
                    "NOTE: This scholarship record is marked [SAMPLE / SYNTHETIC] for development "
                    "and demonstration only and does not represent a real live scheme."
                ),
                new_x="LMARGIN",
                new_y="NEXT",
            )
            pdf.ln(1)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 5, sanitize_pdf_text(PRELIMINARY_DISCLAIMER), new_x="LMARGIN", new_y="NEXT")

        return bytes(pdf.output())
    except ReportGenerationError:
        raise
    except Exception as exc:
        raise ReportGenerationError(
            user_message="Could not generate the PDF assessment report. Please try again.",
            detail=f"PDF generation failure: {exc}",
        ) from exc
