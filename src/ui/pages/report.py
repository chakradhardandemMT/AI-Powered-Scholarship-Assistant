"""Assessment Report preview and in-memory PDF download page (BR-12)."""

from __future__ import annotations

import streamlit as st

from src.ui.components import (
    ServiceContainer,
    render_disclaimer_banner,
    render_overall_status_banner,
    render_synthetic_warning,
)
from src.ui.state import PAGE_ELIGIBILITY, navigate_to
from src.utils.exceptions import AppError


def render_report_page(services: ServiceContainer) -> None:
    st.title("📥 Preliminary Assessment Report")
    st.caption("Download an in-memory PDF summarizing your authoritative Python eligibility assessment.")

    assessment = st.session_state.get("eligibility_assessment")
    student_input = st.session_state.get("student_input")
    if assessment is None or student_input is None:
        st.info("No eligibility assessment has been completed in this session yet.")
        if st.button("Go to Eligibility Checker", type="primary"):
            navigate_to(PAGE_ELIGIBILITY)
            st.rerun()
        return

    try:
        scholarship = services.scholarship_service.get_scholarship_detail(assessment.scholarship_id)
    except AppError as exc:
        st.error(exc.user_message)
        return

    render_synthetic_warning(scholarship.is_synthetic)
    render_overall_status_banner(assessment.overall_status, assessment.summary_message)
    render_disclaimer_banner()

    missing_docs = st.session_state.get("missing_doc_summary")
    doc_results = st.session_state.get("uploaded_doc_results", [])
    ai_explanation = st.session_state.get("ai_explanation")

    s1, s2, s3 = st.columns(3)
    s1.metric("Mandatory Criteria Failed", len(assessment.failed_criteria))
    s2.metric("Mandatory Criteria Unknown", len(assessment.unknown_criteria))
    s3.metric(
        "Missing Mandatory Docs",
        len(missing_docs.missing_mandatory_docs) if missing_docs is not None else "Not checked",
    )

    st.markdown("**Included in PDF Report:**")
    st.write(
        "- Assessment date & selected scholarship details\n"
        "- Relevant student-provided information (ephemeral)\n"
        "- Authoritative Python overall status & criterion-wise evaluation\n"
        "- Failed & unknown mandatory criteria\n"
        "- Missing required documents & document analysis summary (when available)\n"
        "- AI plain-language explanation (when generated)\n"
        "- Official source URL, last verified date, and preliminary assessment disclaimer"
    )

    try:
        pdf_bytes = services.report_service.generate_pdf_report(
            scholarship=scholarship,
            student_input=student_input,
            assessment=assessment,
            missing_docs=missing_docs,
            document_results=doc_results if doc_results else None,
            ai_explanation=ai_explanation,
        )
        file_name = f"scholarship_assessment_{scholarship.scholarship_id.lower()}.pdf"
        st.download_button(
            label="📥 Download Assessment Report (PDF)",
            data=pdf_bytes,
            file_name=file_name,
            mime="application/pdf",
            type="primary",
            width="stretch",
        )
    except AppError as exc:
        st.error(exc.user_message)
