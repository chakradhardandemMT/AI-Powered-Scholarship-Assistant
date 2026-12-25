"""Home page (BR-01): purpose, features, categories, usage steps, disclaimer, navigation."""

from __future__ import annotations

import streamlit as st

from src.ui.components import ServiceContainer, render_disclaimer_banner
from src.ui.state import (
    PAGE_ASSISTANT,
    PAGE_DOCUMENTS,
    PAGE_ELIGIBILITY,
    PAGE_EXPLORER,
    PAGE_REPORT,
    navigate_to,
)


def render_home_page(services: ServiceContainer) -> None:
    st.title("🎓 AI-Powered Scholarship Assistant")
    st.caption(
        "Discover Indian scholarships, check your preliminary eligibility with transparent Python rules, "
        "analyze supporting PDFs, and download a readiness report — no account or login required."
    )

    render_disclaimer_banner()

    st.subheader("Supported Scholarship Categories")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("### 🏛️ Central Government")
        st.write("National-level schemes offered by central ministries and welfare departments.")
    with c2:
        st.markdown("### 🏢 State Government")
        st.write("State-specific domicile, merit, category, and education grants across India.")
    with c3:
        st.markdown("### 🤝 Private")
        st.write(
            "Scholarships funded by private foundations and trusts. "
            "Educational institutions are included only when they are the actual scholarship sponsor."
        )

    st.divider()
    st.subheader("How to Use This Assistant")
    steps = st.columns(5)
    step_items = [
        ("1. Explore", "Search and filter scholarships by state, level, provider, and stream."),
        ("2. Check Eligibility", "Enter only relevant details; Python evaluates every rule transparently."),
        ("3. Analyze PDFs", "Upload selectable-text PDFs to detect content and missing documents."),
        ("4. Ask AI", "Use local Llama (Ollama) for plain-language explanations and grounded Q&A."),
        ("5. Download Report", "Export a preliminary PDF assessment summary for your reference."),
    ]
    for col, (title, desc) in zip(steps, step_items):
        with col:
            st.markdown(f"**{title}**")
            st.caption(desc)

    st.divider()
    st.subheader("Quick Navigation")
    n1, n2, n3, n4, n5 = st.columns(5)
    with n1:
        if st.button("Explore Scholarships", width="stretch", type="primary"):
            navigate_to(PAGE_EXPLORER)
            st.rerun()
    with n2:
        if st.button("Eligibility Checker", width="stretch"):
            navigate_to(PAGE_ELIGIBILITY)
            st.rerun()
    with n3:
        if st.button("Document Analyzer", width="stretch"):
            navigate_to(PAGE_DOCUMENTS)
            st.rerun()
    with n4:
        if st.button("AI Assistant", width="stretch"):
            navigate_to(PAGE_ASSISTANT)
            st.rerun()
    with n5:
        if st.button("Assessment Report", width="stretch"):
            navigate_to(PAGE_REPORT)
            st.rerun()

    st.divider()
    st.caption(
        "Privacy note: No student account is created. Entered details and uploaded PDFs stay "
        "in ephemeral session memory only; temporary PDF extraction files are deleted immediately after processing."
    )
    if services.settings.app_env == "development":
        st.caption(
            "Development dataset note: Initial catalogue records are clearly marked "
            "`[SAMPLE / SYNTHETIC]` and do not represent live official schemes."
        )
