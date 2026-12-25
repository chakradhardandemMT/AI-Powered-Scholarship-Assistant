"""Ephemeral Streamlit session-state management (zero persistent student storage)."""

from __future__ import annotations

import streamlit as st

PAGE_HOME = "Home"
PAGE_EXPLORER = "Scholarship Explorer"
PAGE_ELIGIBILITY = "Eligibility Checker"
PAGE_DOCUMENTS = "Document Analyzer"
PAGE_ASSISTANT = "AI Assistant"
PAGE_REPORT = "Assessment Report"

ALL_PAGES = (
    PAGE_HOME,
    PAGE_EXPLORER,
    PAGE_ELIGIBILITY,
    PAGE_DOCUMENTS,
    PAGE_ASSISTANT,
    PAGE_REPORT,
)


def init_session_state() -> None:
    """Initialize ephemeral session keys if not already present."""
    defaults: dict[str, object] = {
        "active_page": PAGE_HOME,
        "selected_scholarship_id": None,
        "student_input": None,
        "eligibility_assessment": None,
        "ai_explanation": None,
        "uploaded_doc_results": [],
        "missing_doc_summary": None,
        "assistant_history": [],
        "cached_pdf_bytes": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def navigate_to(page: str, scholarship_id: str | None = None) -> None:
    """Navigate to another page and optionally pre-select a scholarship."""
    if scholarship_id is not None and scholarship_id != st.session_state.get("selected_scholarship_id"):
        st.session_state["selected_scholarship_id"] = scholarship_id
        # Reset scholarship-specific assessment artifacts when switching scholarships
        st.session_state["eligibility_assessment"] = None
        st.session_state["ai_explanation"] = None
        st.session_state["missing_doc_summary"] = None
        st.session_state["cached_pdf_bytes"] = None
    st.session_state["active_page"] = page


def clear_student_session_data() -> None:
    """Erase all ephemeral student inputs, documents, and assessment results from memory."""
    st.session_state["student_input"] = None
    st.session_state["eligibility_assessment"] = None
    st.session_state["ai_explanation"] = None
    st.session_state["uploaded_doc_results"] = []
    st.session_state["missing_doc_summary"] = None
    st.session_state["assistant_history"] = []
    st.session_state["cached_pdf_bytes"] = None
