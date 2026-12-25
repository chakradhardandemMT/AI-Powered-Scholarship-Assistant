"""AI Scholarship Assistant Q&A page (BR-10)."""

from __future__ import annotations

import streamlit as st

from src.ui.components import ServiceContainer
from src.utils.exceptions import AppError


def render_assistant_page(services: ServiceContainer) -> None:
    st.title("💬 AI Scholarship Assistant")
    st.caption(
        "Ask questions grounded in the local scholarship catalogue and your current session context. "
        "Powered locally by Llama through Ollama — no cloud AI is used."
    )

    health = services.assistant_service.check_health()
    if health.available and health.model_installed:
        st.success(health.message, icon="🟢")
    elif health.available and not health.model_installed:
        st.warning(health.message, icon="🟡")
    else:
        st.warning(health.message, icon="🔌")

    # Optional scholarship context
    summaries = services.scholarship_service.list_scholarships()
    choices = ["(Search across all scholarships)"] + [s.scholarship_id for s in summaries]
    label_map = {"(Search across all scholarships)": "Search across all scholarships"}
    for s in summaries:
        label_map[s.scholarship_id] = s.name

    current_id = st.session_state.get("selected_scholarship_id")
    default_idx = choices.index(current_id) if current_id in choices else 0
    selected_ctx = st.selectbox(
        "Scholarship Context (optional)",
        options=choices,
        index=default_idx,
        format_func=lambda k: label_map.get(k, k),
    )
    focus_id = None if selected_ctx == "(Search across all scholarships)" else selected_ctx
    include_session = st.checkbox(
        "Include my current session eligibility assessment & document excerpts (if available)",
        value=True,
    )

    history: list[dict] = st.session_state.get("assistant_history", [])
    for entry in history:
        with st.chat_message("user"):
            st.write(entry["question"])
        with st.chat_message("assistant"):
            st.write(entry["answer"])
            if entry.get("uncertainty_note"):
                st.info(entry["uncertainty_note"])
            if entry.get("sources"):
                st.caption("Sources referenced: " + " | ".join(entry["sources"]))
            st.caption(entry.get("disclaimer", ""))

    question = st.chat_input("Ask about eligibility, documents, deadlines, or comparing scholarships...")
    if question:
        assessment = st.session_state.get("eligibility_assessment") if include_session else None
        docs = st.session_state.get("uploaded_doc_results") if include_session else None
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            with st.spinner("Generating grounded answer with local Llama model..."):
                try:
                    reply = services.assistant_service.ask_question(
                        question=question,
                        selected_scholarship_id=focus_id,
                        assessment=assessment,
                        documents=docs,
                    )
                    st.write(reply.answer)
                    if reply.uncertainty_note:
                        st.info(reply.uncertainty_note)
                    if reply.sources:
                        st.caption("Sources referenced: " + " | ".join(reply.sources))
                    st.caption(reply.disclaimer)
                    history.append(
                        {
                            "question": question,
                            "answer": reply.answer,
                            "sources": reply.sources,
                            "uncertainty_note": reply.uncertainty_note,
                            "disclaimer": reply.disclaimer,
                        }
                    )
                    st.session_state["assistant_history"] = history
                except AppError as exc:
                    st.error(exc.user_message)
