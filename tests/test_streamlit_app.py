"""Streamlit UI smoke tests using AppTest (no live browser or live Ollama needed)."""

from __future__ import annotations

from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.config.settings import PROJECT_ROOT
from src.models.ai import AIHealthStatus
from src.ui.components import get_services

APP_PATH = str(PROJECT_ROOT / "app.py")


def test_home_page_loads_without_login() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception
    titles = [t.value for t in at.title]
    assert any("Scholarship Assistant" in t for t in titles)
    assert any("Preliminary Guidance Only" in info.value for info in at.info)


def test_explorer_page_renders_scholarships() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.session_state["active_page"] = "Scholarship Explorer"
    at.run()
    assert not at.exception
    assert any("Scholarship Explorer" in t.value for t in at.title)


def test_eligibility_page_renders_dynamic_fields() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.session_state["active_page"] = "Eligibility Checker"
    at.session_state["selected_scholarship_id"] = "SYN-CENT-001"
    at.run()
    assert not at.exception
    assert any("Eligibility Checker" in t.value for t in at.title)


def test_documents_page_renders_upload_controls() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=45)
    at.session_state["active_page"] = "Document Analyzer"
    at.session_state["selected_scholarship_id"] = "SYN-CENT-001"
    at.run()
    assert not at.exception
    assert any("Document Analyzer" in t.value for t in at.title)


def test_assistant_page_handles_offline_ollama_gracefully() -> None:
    offline_status = AIHealthStatus(
        available=False,
        base_url="http://localhost:11434",
        model="llama3.2:3b",
        model_installed=False,
        message="Ollama is not reachable at http://localhost:11434. Core non-AI features still work normally.",
    )
    services = get_services()
    with patch.object(services.assistant_service, "check_health", return_value=offline_status):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.session_state["active_page"] = "AI Assistant"
        at.run()
    assert not at.exception
    assert any("not reachable" in w.value for w in at.warning)


def test_report_page_shows_prompt_without_assessment() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["active_page"] = "Assessment Report"
    at.run()
    assert not at.exception
    assert any("No eligibility assessment" in i.value for i in at.info)


def test_explorer_detail_view_and_synthetic_label() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["active_page"] = "Scholarship Explorer"
    at.session_state["selected_scholarship_id"] = "SYN-CENT-001"
    at.run()
    assert not at.exception
    assert any("SYN-CENT-001" in m.value for m in at.markdown)
    assert any("SAMPLE / SYNTHETIC" in w.value for w in at.warning)
    assert any("Structured Eligibility Criteria" in m.value for m in at.markdown)
    assert any("Required Documents" in m.value for m in at.markdown)


def test_explorer_view_details_button_toggles_inline_and_clears_stale_state() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["active_page"] = "Scholarship Explorer"
    at.session_state["eligibility_assessment"] = "stale"
    at.run()
    assert not at.exception

    # Click View Details on SYN-CENT-001
    view_btn = next(b for b in at.button if b.key == "detail_SYN-CENT-001")
    assert view_btn.label == "View Details"
    view_btn.click().run()
    assert not at.exception
    assert at.session_state["selected_scholarship_id"] == "SYN-CENT-001"
    assert at.session_state["eligibility_assessment"] is None
    assert any("Structured Eligibility Criteria" in m.value for m in at.markdown)

    # Button toggles to Hide Details and collapses when clicked again
    hide_btn = next(b for b in at.button if b.key == "detail_SYN-CENT-001")
    assert hide_btn.label == "Hide Details"
    hide_btn.click().run()
    assert not at.exception
    assert at.session_state["selected_scholarship_id"] is None
    assert not any("Structured Eligibility Criteria" in m.value for m in at.markdown)


def test_eligibility_interactive_submission_and_validation() -> None:
    # 1. Invalid percentage (> 100) triggers clean validation error without crash
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["active_page"] = "Eligibility Checker"
    at.session_state["selected_scholarship_id"] = "SYN-CENT-001"
    at.run()
    assert not at.exception
    pct_input = next(ti for ti in at.text_input if "Marks Percentage" in ti.label)
    pct_input.set_value("150")
    submit_btn = next(b for b in at.button if "Evaluate Preliminary Eligibility" in b.label)
    submit_btn.click().run()
    assert not at.exception
    assert any("fix the highlighted input errors" in e.value.lower() for e in at.error)

    # 2. Missing mandatory fields -> NEEDS_REVIEW
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["active_page"] = "Eligibility Checker"
    at.session_state["selected_scholarship_id"] = "SYN-CENT-001"
    at.run()
    submit_btn = next(b for b in at.button if "Evaluate Preliminary Eligibility" in b.label)
    submit_btn.click().run()
    assert not at.exception
    assert any("NEEDS REVIEW" in w.value for w in at.warning)

    # 3. Satisfied mandatory fields -> LIKELY_ELIGIBLE
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["active_page"] = "Eligibility Checker"
    at.session_state["selected_scholarship_id"] = "SYN-CENT-001"
    at.run()
    next(sb for sb in at.selectbox if "Current Education Level" in sb.label).set_value("Undergraduate")
    next(ti for ti in at.text_input if "Marks Percentage" in ti.label).set_value("75")
    next(ti for ti in at.text_input if "Annual Family Income" in ti.label).set_value("200000")
    next(ti for ti in at.text_input if "Age" in ti.label).set_value("20")
    next(b for b in at.button if "Evaluate Preliminary Eligibility" in b.label).click().run()
    assert not at.exception
    assert any("LIKELY ELIGIBLE" in s.value for s in at.success)

    # 4. Failed mandatory field -> NOT_ELIGIBLE
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["active_page"] = "Eligibility Checker"
    at.session_state["selected_scholarship_id"] = "SYN-CENT-001"
    at.run()
    next(sb for sb in at.selectbox if "Current Education Level" in sb.label).set_value("Undergraduate")
    next(ti for ti in at.text_input if "Marks Percentage" in ti.label).set_value("45")
    next(ti for ti in at.text_input if "Annual Family Income" in ti.label).set_value("200000")
    next(ti for ti in at.text_input if "Age" in ti.label).set_value("20")
    next(b for b in at.button if "Evaluate Preliminary Eligibility" in b.label).click().run()
    assert not at.exception
    assert any("NOT ELIGIBLE" in e.value for e in at.error)


def test_report_page_renders_with_completed_assessment() -> None:
    services = get_services()
    _, student, assessment = services.assessment_service.evaluate_eligibility(
        "SYN-CENT-001",
        {
            "education_level": "Undergraduate",
            "marks_percentage": 80.0,
            "annual_family_income": 180000,
            "age": 19,
        },
    )
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["active_page"] = "Assessment Report"
    at.session_state["selected_scholarship_id"] = "SYN-CENT-001"
    at.session_state["student_input"] = student
    at.session_state["eligibility_assessment"] = assessment
    at.run()
    assert not at.exception
    assert any("LIKELY ELIGIBLE" in s.value for s in at.success)
    assert any("SAMPLE / SYNTHETIC" in w.value for w in at.warning)
