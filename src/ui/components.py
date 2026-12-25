"""Reusable Streamlit UI components and service container wiring."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from src.ai.ollama_client import OllamaClient
from src.config.settings import Settings, get_settings
from src.database.repository import ScholarshipRepository
from src.database.seed import ensure_database_ready
from src.models.enums import CriterionStatus, OverallEligibilityStatus
from src.models.scholarship import ScholarshipSummary
from src.services.assessment_service import AssessmentService
from src.services.assistant_service import AssistantService
from src.services.document_service import DocumentService
from src.services.report_service import ReportService
from src.services.scholarship_service import ScholarshipService
from src.utils.formatting import PRELIMINARY_DISCLAIMER, SYNTHETIC_BADGE


@dataclass(frozen=True)
class ServiceContainer:
    """Wired application services passed cleanly into Streamlit pages."""

    settings: Settings
    scholarship_service: ScholarshipService
    assessment_service: AssessmentService
    document_service: DocumentService
    assistant_service: AssistantService
    report_service: ReportService


@st.cache_resource
def get_services() -> ServiceContainer:
    """Initialize SQLite catalogue (idempotent) and construct service instances."""
    settings = get_settings()
    ensure_database_ready(settings.database_path, settings.seed_data_path)
    repo = ScholarshipRepository(settings.database_path)
    ollama = OllamaClient(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        timeout_seconds=settings.ollama_timeout_seconds,
    )
    return ServiceContainer(
        settings=settings,
        scholarship_service=ScholarshipService(repo),
        assessment_service=AssessmentService(repo, ollama_client=ollama),
        document_service=DocumentService(
            repo,
            ollama_client=ollama,
            max_upload_size_mb=settings.max_upload_size_mb,
            min_text_chars=settings.min_extracted_text_chars,
        ),
        assistant_service=AssistantService(repo, ollama_client=ollama),
        report_service=ReportService(),
    )


def render_disclaimer_banner() -> None:
    st.info(PRELIMINARY_DISCLAIMER, icon="ℹ️")


def render_synthetic_warning(is_synthetic: bool) -> None:
    if is_synthetic:
        st.warning(
            f"**{SYNTHETIC_BADGE}** — This is a synthetic sample record for development "
            "and testing only. It does **not** represent a real live scholarship scheme.",
            icon="⚠️",
        )


def render_overall_status_banner(status: OverallEligibilityStatus, message: str) -> None:
    if status == OverallEligibilityStatus.LIKELY_ELIGIBLE:
        st.success(f"**Preliminary Result: {status.label.upper()}**\n\n{message}", icon="✅")
    elif status == OverallEligibilityStatus.NOT_ELIGIBLE:
        st.error(f"**Preliminary Result: {status.label.upper()}**\n\n{message}", icon="❌")
    else:
        st.warning(f"**Preliminary Result: {status.label.upper()}**\n\n{message}", icon="🔎")


def criterion_status_badge(status: CriterionStatus) -> str:
    return {
        CriterionStatus.MET: "🟢 MET",
        CriterionStatus.NOT_MET: "🔴 NOT_MET",
        CriterionStatus.UNKNOWN: "🟡 UNKNOWN",
    }[status]


def render_scholarship_selector(
    services: ServiceContainer,
    key_prefix: str = "sel",
) -> str | None:
    """Shared dropdown allowing students to pick/switch a scholarship on any workflow page."""
    items: list[ScholarshipSummary] = services.scholarship_service.list_scholarships()
    if not items:
        st.warning("No scholarships are currently available in the database.")
        return None

    options = [item.scholarship_id for item in items]
    labels = {
        item.scholarship_id: f"{item.name} — {item.provider_type.label}"
        + (" [INACTIVE]" if not item.is_active else "")
        for item in items
    }
    current_id = st.session_state.get("selected_scholarship_id")
    index = options.index(current_id) if current_id in options else 0

    chosen = st.selectbox(
        "Select Scholarship",
        options=options,
        index=index,
        format_func=lambda sid: labels[sid],
        key=f"{key_prefix}_scholarship_select",
    )
    if chosen != current_id:
        st.session_state["selected_scholarship_id"] = chosen
        st.session_state["eligibility_assessment"] = None
        st.session_state["ai_explanation"] = None
        st.session_state["missing_doc_summary"] = None
        st.session_state["cached_pdf_bytes"] = None
    return chosen
