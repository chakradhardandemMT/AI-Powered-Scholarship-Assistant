"""Main Streamlit entrypoint for the AI-Powered Scholarship Assistant."""

from __future__ import annotations

import streamlit as st

from src.ui.components import get_services
from src.ui.pages.assistant import render_assistant_page
from src.ui.pages.documents import render_documents_page
from src.ui.pages.eligibility import render_eligibility_page
from src.ui.pages.explorer import render_explorer_page
from src.ui.pages.home import render_home_page
from src.ui.pages.report import render_report_page
from src.ui.state import (
    ALL_PAGES,
    PAGE_ASSISTANT,
    PAGE_DOCUMENTS,
    PAGE_ELIGIBILITY,
    PAGE_EXPLORER,
    PAGE_HOME,
    PAGE_REPORT,
    clear_student_session_data,
    init_session_state,
)

st.set_page_config(
    page_title="AI-Powered Scholarship Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    init_session_state()
    services = get_services()

    with st.sidebar:
        st.markdown("## 🎓 Scholarship Assistant")
        st.caption("India · Preliminary Guidance · No Login")
        st.divider()

        current_page = st.session_state.get("active_page", PAGE_HOME)
        if current_page not in ALL_PAGES:
            current_page = PAGE_HOME

        chosen_page = st.radio(
            "Navigation",
            options=list(ALL_PAGES),
            index=ALL_PAGES.index(current_page),
            key="sidebar_nav_radio",
        )
        if chosen_page != current_page:
            st.session_state["active_page"] = chosen_page
            st.rerun()

        st.divider()
        if st.session_state.get("selected_scholarship_id"):
            st.caption(f"Selected: `{st.session_state['selected_scholarship_id']}`")
        if st.button("Clear My Session Data", width="stretch"):
            clear_student_session_data()
            st.success("Session inputs, uploaded documents, and results cleared.")
            st.rerun()

        st.caption("Data stays in memory only. No student profile or document is saved.")

    active = st.session_state.get("active_page", PAGE_HOME)
    if active == PAGE_HOME:
        render_home_page(services)
    elif active == PAGE_EXPLORER:
        render_explorer_page(services)
    elif active == PAGE_ELIGIBILITY:
        render_eligibility_page(services)
    elif active == PAGE_DOCUMENTS:
        render_documents_page(services)
    elif active == PAGE_ASSISTANT:
        render_assistant_page(services)
    elif active == PAGE_REPORT:
        render_report_page(services)


if __name__ == "__main__":
    main()
