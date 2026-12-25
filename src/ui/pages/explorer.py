"""Scholarship Explorer, Search/Filter & Detail View (BR-02, BR-03, BR-04)."""

from __future__ import annotations

import streamlit as st

from src.models.enums import ProviderType
from src.models.scholarship import ScholarshipFilter
from src.ui.components import ServiceContainer, render_synthetic_warning
from src.ui.state import PAGE_ASSISTANT, PAGE_DOCUMENTS, PAGE_ELIGIBILITY, navigate_to
from src.utils.exceptions import AppError
from src.utils.formatting import (
    SYNTHETIC_BADGE,
    format_date,
    format_list,
    format_optional_text,
    is_valid_http_url,
)


def _render_scholarship_detail(services: ServiceContainer, scholarship_id: str) -> None:
    try:
        detail = services.scholarship_service.get_scholarship_detail(scholarship_id)
    except AppError as exc:
        st.error(exc.user_message)
        return

    st.divider()
    st.subheader(detail.name)
    render_synthetic_warning(detail.is_synthetic)

    meta1, meta2, meta3, meta4 = st.columns(4)
    meta1.metric("Provider Type", detail.provider_type.label)
    meta2.metric("Status", "Active" if detail.is_active else "Inactive")
    meta3.metric("Closing Date", format_date(detail.closing_date))
    meta4.metric("Last Verified", format_date(detail.last_verified_date))

    st.markdown(f"**Scholarship ID:** `{detail.scholarship_id}`")
    st.markdown(f"**Provider:** {detail.provider_name}")
    st.markdown(f"**Description:** {detail.description}")
    st.markdown(f"**Financial Benefits / Amount:** {format_optional_text(detail.amount_benefits)}")

    d1, d2 = st.columns(2)
    with d1:
        st.markdown(f"**Education Levels:** {format_list(detail.education_levels)}")
        st.markdown(f"**Eligible States:** {format_list(detail.eligible_states)}")
        st.markdown(f"**Application Start:** {format_date(detail.start_date)}")
    with d2:
        st.markdown(f"**Courses / Streams:** {format_list(detail.courses_streams)}")
        st.markdown(f"**Target Categories:** {format_list(detail.target_categories)}")
        st.markdown(f"**Application Closing:** {format_date(detail.closing_date)}")

    st.markdown(f"**Eligibility Summary:** {detail.eligibility_summary}")

    st.markdown("#### Structured Eligibility Criteria")
    if detail.criteria:
        rows = [
            {
                "Criterion": c.criterion_label,
                "Requirement": f"{c.operator.value} {c.expected_value} {c.unit or ''}".strip(),
                "Mandatory": "Yes" if c.is_mandatory else "Optional",
                "Notes": c.explanation_template or "Not specified",
            }
            for c in detail.criteria
        ]
        st.dataframe(rows, width="stretch", hide_index=True)
    else:
        st.info("No structured eligibility criteria are configured. Manual review on the official source is required.")

    st.markdown("#### Required Documents")
    if detail.required_documents:
        doc_rows = [
            {
                "Document": d.doc_label,
                "Type": d.doc_type.label,
                "Mandatory": "Yes" if d.is_mandatory else "Optional",
                "Notes": format_optional_text(d.description),
            }
            for d in detail.required_documents
        ]
        st.dataframe(doc_rows, width="stretch", hide_index=True)
    else:
        st.info("Required document list is not specified.")

    st.markdown("#### Official Sources & Links")
    if is_valid_http_url(detail.official_source_url):
        label = (
            "Placeholder Synthetic URL (Not a Live Official Site)"
            if detail.is_synthetic
            else "Visit Official Source Website"
        )
        st.link_button(label, detail.official_source_url)  # type: ignore[arg-type]
    else:
        st.write("**Official Source URL:** Not specified")

    if is_valid_http_url(detail.application_url):
        app_label = (
            "Placeholder Synthetic Application Link"
            if detail.is_synthetic
            else "Go to Official Application Portal"
        )
        st.link_button(app_label, detail.application_url)  # type: ignore[arg-type]
    else:
        st.write("**Application URL:** Not specified")

    st.markdown("#### Next Steps for This Scholarship")
    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button("✅ Check My Eligibility", width="stretch", type="primary"):
            navigate_to(PAGE_ELIGIBILITY, detail.scholarship_id)
            st.rerun()
    with b2:
        if st.button("📄 Analyze Documents", width="stretch"):
            navigate_to(PAGE_DOCUMENTS, detail.scholarship_id)
            st.rerun()
    with b3:
        if st.button("💬 Ask AI Assistant", width="stretch"):
            navigate_to(PAGE_ASSISTANT, detail.scholarship_id)
            st.rerun()


def render_explorer_page(services: ServiceContainer) -> None:
    st.title("🔍 Scholarship Explorer")
    st.caption(
        "Search and filter scholarships directly from the local SQLite catalogue (no LLM required)."
    )

    try:
        opts = services.scholarship_service.get_filter_options()
    except AppError as exc:
        st.error(exc.user_message)
        return

    with st.expander("Search & Filters", expanded=True):
        query = st.text_input("Search by scholarship or provider name", placeholder="e.g., Merit, Karnataka, STEM")
        f1, f2, f3 = st.columns(3)
        with f1:
            provider_choices = ["All"] + [p.value for p in opts.provider_types]
            provider_raw = st.selectbox(
                "Provider Type",
                options=provider_choices,
                format_func=lambda v: "All" if v == "All" else ProviderType(v).label,
            )
            education = st.selectbox("Education Level", options=["All"] + opts.education_levels)
        with f2:
            state = st.selectbox("State / Coverage", options=["All"] + opts.states)
            course = st.selectbox("Course / Stream", options=["All"] + opts.courses_streams)
        with f3:
            category = st.selectbox("Target Category", options=["All"] + opts.categories)
            active_only = st.checkbox("Active scholarships only", value=True)

    filters = ScholarshipFilter(
        query=query or None,
        provider_type=ProviderType(provider_raw) if provider_raw != "All" else None,
        education_level=None if education == "All" else education,
        state=None if state == "All" else state,
        course_stream=None if course == "All" else course,
        category=None if category == "All" else category,
        active_only=active_only,
    )

    try:
        results = services.scholarship_service.list_scholarships(filters)
    except AppError as exc:
        st.error(exc.user_message)
        return

    st.write(f"Showing **{len(results)}** scholarship record(s).")
    if not results:
        st.info("No scholarships matched your filters. Try broadening or clearing your search filters.")
        return

    selected_id = st.session_state.get("selected_scholarship_id")
    for item in results:
        is_selected = selected_id == item.scholarship_id
        with st.container(border=True):
            header_cols = st.columns([4, 1])
            with header_cols[0]:
                badge = f" `{SYNTHETIC_BADGE}`" if item.is_synthetic else ""
                active_tag = "" if item.is_active else " `[INACTIVE]`"
                st.markdown(f"**{item.name}**{badge}{active_tag}")
                st.caption(
                    f"{item.provider_type.label} · {item.provider_name} · "
                    f"States: {format_list(item.eligible_states)} · "
                    f"Levels: {format_list(item.education_levels)}"
                )
                st.write(f"Benefits: {format_optional_text(item.amount_benefits)} | Closing: {format_date(item.closing_date)}")
            with header_cols[1]:
                btn_label = "Hide Details" if is_selected else "View Details"
                btn_type = "primary" if is_selected else "secondary"
                if st.button(btn_label, key=f"detail_{item.scholarship_id}", type=btn_type, width="stretch"):
                    if is_selected:
                        st.session_state["selected_scholarship_id"] = None
                    else:
                        st.session_state["selected_scholarship_id"] = item.scholarship_id
                        # Reset scholarship-specific assessment artifacts when switching scholarships
                        st.session_state["eligibility_assessment"] = None
                        st.session_state["ai_explanation"] = None
                        st.session_state["missing_doc_summary"] = None
                        st.session_state["cached_pdf_bytes"] = None
                    st.rerun()

            if is_selected:
                _render_scholarship_detail(services, item.scholarship_id)
