"""Dynamic Eligibility Checker & AI Explanation page (BR-05, BR-06, BR-11)."""

from __future__ import annotations

from datetime import date

import streamlit as st

from src.models.enums import StudentFieldName
from src.models.student import (
    CATEGORY_OPTIONS,
    EDUCATION_LEVEL_OPTIONS,
    GENDER_OPTIONS,
    INCOME_CATEGORY_OPTIONS,
    INDIAN_STATES_AND_UTS,
    INSTITUTION_TYPE_OPTIONS,
)
from src.ui.components import (
    ServiceContainer,
    criterion_status_badge,
    render_disclaimer_banner,
    render_overall_status_banner,
    render_scholarship_selector,
    render_synthetic_warning,
)
from src.ui.state import PAGE_DOCUMENTS, PAGE_REPORT, navigate_to
from src.utils.exceptions import AppError, InputValidationError

_OPT_BLANK = "Prefer not to say / Unknown"


def _render_field_widget(field: StudentFieldName) -> object:
    """Render only inputs required by the selected scholarship (blank allowed -> None)."""
    if field == StudentFieldName.EDUCATION_LEVEL:
        val = st.selectbox("Current Education Level", [_OPT_BLANK, *EDUCATION_LEVEL_OPTIONS])
        return None if val == _OPT_BLANK else val

    if field == StudentFieldName.DOMICILE_STATE:
        val = st.selectbox("State of Domicile", [_OPT_BLANK, *INDIAN_STATES_AND_UTS])
        return None if val == _OPT_BLANK else val

    if field == StudentFieldName.GENDER:
        val = st.selectbox("Gender", [_OPT_BLANK, *GENDER_OPTIONS])
        return None if val == _OPT_BLANK else val

    if field == StudentFieldName.CATEGORY:
        val = st.selectbox("Category", [_OPT_BLANK, *CATEGORY_OPTIONS])
        return None if val == _OPT_BLANK else val

    if field == StudentFieldName.INSTITUTION_TYPE:
        val = st.selectbox("Institution Type", [_OPT_BLANK, *INSTITUTION_TYPE_OPTIONS])
        return None if val == _OPT_BLANK else val

    if field == StudentFieldName.INCOME_CATEGORY:
        val = st.selectbox("Income Category", [_OPT_BLANK, *INCOME_CATEGORY_OPTIONS])
        return None if val == _OPT_BLANK else val

    if field == StudentFieldName.COURSE_STREAM:
        val = st.text_input("Course / Stream (leave blank if unsure)", placeholder="e.g., Engineering, Science")
        return val.strip() or None

    if field == StudentFieldName.MINORITY_STATUS:
        val = st.selectbox("Notified Minority Community Status", [_OPT_BLANK, "Yes", "No"])
        return None if val == _OPT_BLANK else (val == "Yes")

    if field == StudentFieldName.DISABILITY_STATUS:
        val = st.selectbox("Person with Disability Status", [_OPT_BLANK, "Yes", "No"])
        return None if val == _OPT_BLANK else (val == "Yes")

    if field == StudentFieldName.AGE:
        raw = st.text_input("Age (years, leave blank if unknown)", placeholder="e.g., 20")
        if not raw.strip():
            return None
        try:
            return int(raw.strip())
        except ValueError:
            return raw.strip()  # Let Pydantic report clear validation error

    if field == StudentFieldName.DATE_OF_BIRTH:
        val = st.date_input("Date of Birth (optional)", value=None, max_value=date.today())
        return val

    if field == StudentFieldName.ACADEMIC_YEAR:
        raw = st.text_input("Current Academic Year (1–10)", placeholder="e.g., 2")
        if not raw.strip():
            return None
        try:
            return int(raw.strip())
        except ValueError:
            return raw.strip()

    if field == StudentFieldName.MARKS_PERCENTAGE:
        raw = st.text_input(
            "Marks Percentage (0–100, leave blank if you only have CGPA)",
            placeholder="e.g., 78.5",
        )
        return float(raw.strip()) if _is_float(raw) else (raw.strip() or None)

    if field == StudentFieldName.PREVIOUS_EXAM_PERCENTAGE:
        raw = st.text_input("Previous Qualifying Exam Percentage (0–100)", placeholder="e.g., 72.0")
        return float(raw.strip()) if _is_float(raw) else (raw.strip() or None)

    if field == StudentFieldName.CGPA:
        raw = st.text_input(
            "CGPA (10-point scale, leave blank if you only have percentage)",
            placeholder="e.g., 8.4",
        )
        return float(raw.strip()) if _is_float(raw) else (raw.strip() or None)

    if field == StudentFieldName.ANNUAL_FAMILY_INCOME:
        raw = st.text_input("Annual Family Income in INR (leave blank if unknown)", placeholder="e.g., 250000")
        cleaned = raw.replace(",", "").strip()
        return float(cleaned) if _is_float(cleaned) else (cleaned or None)

    return None


def _is_float(text: str) -> bool:
    if not text or not text.strip():
        return False
    try:
        float(text.strip())
        return True
    except ValueError:
        return False


def render_eligibility_page(services: ServiceContainer) -> None:
    st.title("✅ Preliminary Eligibility Checker")
    st.caption(
        "Python business rules deterministically evaluate each criterion. "
        "Missing details are always marked `UNKNOWN` (never assumed satisfied)."
    )
    render_disclaimer_banner()

    selected_id = render_scholarship_selector(services, key_prefix="elig")
    if not selected_id:
        return

    try:
        scholarship = services.scholarship_service.get_scholarship_detail(selected_id)
    except AppError as exc:
        st.error(exc.user_message)
        return

    render_synthetic_warning(scholarship.is_synthetic)
    st.markdown(f"**Eligibility Summary:** {scholarship.eligibility_summary}")

    required_fields = services.assessment_service.get_required_input_fields(scholarship)
    raw_input: dict[str, object] = {}

    with st.form(key=f"elig_form_{scholarship.scholarship_id}"):
        st.subheader("Enter Relevant Student Information")
        if not required_fields:
            st.info(
                "This scholarship has no structured criteria in the database. "
                "Submitting will return `NEEDS_REVIEW` directing you to verify official guidelines."
            )
        else:
            st.caption(
                "Only fields referenced by this scholarship's rules are shown. "
                "Leave any field blank if unknown — no account or permanent storage is used."
            )
            cols = st.columns(2)
            for idx, field in enumerate(required_fields):
                with cols[idx % 2]:
                    raw_input[field.value] = _render_field_widget(field)

            # Offer alternate academic scale input transparently so users know no conversion occurs
            if (
                StudentFieldName.MARKS_PERCENTAGE in required_fields
                and StudentFieldName.CGPA not in required_fields
            ):
                alt_cgpa = st.text_input(
                    "Optional: CGPA (Note — NOT auto-converted to percentage)",
                    placeholder="e.g., 8.5",
                )
                if alt_cgpa.strip():
                    raw_input["cgpa"] = float(alt_cgpa.strip()) if _is_float(alt_cgpa) else alt_cgpa.strip()

            if (
                StudentFieldName.CGPA in required_fields
                and StudentFieldName.MARKS_PERCENTAGE not in required_fields
            ):
                alt_pct = st.text_input(
                    "Optional: Marks Percentage (Note — NOT auto-converted to CGPA)",
                    placeholder="e.g., 82",
                )
                if alt_pct.strip():
                    raw_input["marks_percentage"] = float(alt_pct.strip()) if _is_float(alt_pct) else alt_pct.strip()

        submitted = st.form_submit_button("Evaluate Preliminary Eligibility", type="primary")

    if submitted:
        try:
            _, student, assessment = services.assessment_service.evaluate_eligibility(
                scholarship.scholarship_id,
                raw_input,
            )
            st.session_state["student_input"] = student
            st.session_state["eligibility_assessment"] = assessment
            st.session_state["ai_explanation"] = None
            st.session_state["cached_pdf_bytes"] = None
        except InputValidationError as exc:
            st.error(exc.user_message)
            for err in exc.field_errors:
                st.write(f"- {err}")
        except AppError as exc:
            st.error(exc.user_message)

    assessment = st.session_state.get("eligibility_assessment")
    if assessment is None or assessment.scholarship_id != scholarship.scholarship_id:
        return

    st.divider()
    st.subheader("Assessment Results (Authoritative Python Engine)")
    render_overall_status_banner(assessment.overall_status, assessment.summary_message)

    if assessment.criterion_results:
        table_rows = [
            {
                "Status": criterion_status_badge(c.status),
                "Criterion": c.criterion_label,
                "Type": "Mandatory" if c.is_mandatory else "Optional",
                "Expected": c.expected_value_display,
                "Your Input": c.student_value_display,
                "Explanation": c.reason,
            }
            for c in assessment.criterion_results
        ]
        st.dataframe(table_rows, width="stretch", hide_index=True)

    c_left, c_right = st.columns(2)
    with c_left:
        st.markdown("#### Failed Mandatory Criteria")
        if assessment.failed_criteria:
            for item in assessment.failed_criteria:
                st.error(f"**{item.criterion_label}** — {item.reason}")
        else:
            st.write("None.")
    with c_right:
        st.markdown("#### Unknown Criteria Requiring Review")
        if assessment.unknown_criteria:
            for item in assessment.unknown_criteria:
                st.warning(f"**{item.criterion_label}** — {item.reason}")
        else:
            st.write("None.")

    st.divider()
    st.subheader("Optional Plain-Language Explanation (Local Llama / Ollama)")
    st.caption("AI explanations only clarify the locked Python results above and cannot change them.")
    if st.button("Generate AI Explanation"):
        with st.spinner("Contacting local Ollama model..."):
            try:
                explanation = services.assessment_service.explain_assessment(assessment)
                st.session_state["ai_explanation"] = explanation
                st.session_state["cached_pdf_bytes"] = None
            except AppError as exc:
                st.warning(exc.user_message)

    ai_exp = st.session_state.get("ai_explanation")
    if ai_exp is not None:
        st.markdown(ai_exp.summary)
        if ai_exp.next_steps:
            st.markdown("**Suggested Next Steps:**")
            for step in ai_exp.next_steps:
                st.write(f"- {step}")
        st.caption(ai_exp.disclaimer)

    st.divider()
    nav1, nav2 = st.columns(2)
    with nav1:
        if st.button("📄 Proceed to Document Analyzer", width="stretch"):
            navigate_to(PAGE_DOCUMENTS, scholarship.scholarship_id)
            st.rerun()
    with nav2:
        if st.button("📥 Go to Assessment Report", width="stretch", type="primary"):
            navigate_to(PAGE_REPORT, scholarship.scholarship_id)
            st.rerun()
