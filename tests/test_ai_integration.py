"""Unit tests for OllamaClient, response parser, ContextBuilder, and AssistantService (mocked)."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest
import requests

from src.ai.context_builder import ContextBuilder
from src.ai.ollama_client import OllamaClient
from src.ai.response_parser import (
    parse_assistant_response,
    parse_document_analysis_response,
    parse_explanation_response,
)
from src.database.repository import ScholarshipRepository
from src.models.enums import DocumentType, OverallEligibilityStatus
from src.models.student import StudentProfileInput
from src.services.assessment_service import AssessmentService
from src.services.assistant_service import AssistantService
from src.services.document_service import DocumentService
from src.services.eligibility_engine import EligibilityEngine
from src.utils.exceptions import (
    AIResponseError,
    AIServiceUnavailableError,
    InputValidationError,
)
from tests.conftest import make_pdf_bytes


def _mock_response(status_code: int = 200, json_body: dict | None = None, text: str = "") -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.text = text or json.dumps(json_body or {})
    resp.json.return_value = json_body if json_body is not None else {}
    resp.raise_for_status.return_value = None
    return resp


def test_ollama_health_online_and_model_missing() -> None:
    client = OllamaClient("http://localhost:11434", "llama3.2:3b")

    with patch("src.ai.ollama_client.requests.get") as mock_get:
        mock_get.return_value = _mock_response(
            json_body={"models": [{"name": "llama3.2:3b"}]}
        )
        health = client.check_health()
        assert health.available is True
        assert health.model_installed is True

    with patch("src.ai.ollama_client.requests.get") as mock_get:
        mock_get.return_value = _mock_response(
            json_body={"models": [{"name": "other:latest"}]}
        )
        health = client.check_health()
        assert health.available is True
        assert health.model_installed is False

    with patch("src.ai.ollama_client.requests.get", side_effect=requests.ConnectionError("down")):
        health = client.check_health()
        assert health.available is False
        assert "not reachable" in health.message.lower()


def test_ollama_chat_handles_connection_timeout_and_http_errors() -> None:
    client = OllamaClient("http://localhost:11434", "llama3.2:3b", timeout_seconds=5)

    with patch("src.ai.ollama_client.requests.post", side_effect=requests.ConnectionError("refused")):
        with pytest.raises(AIServiceUnavailableError):
            client.chat_json("sys", "user")

    with patch("src.ai.ollama_client.requests.post", side_effect=requests.Timeout("slow")):
        with pytest.raises(AIServiceUnavailableError):
            client.chat_json("sys", "user")

    with patch("src.ai.ollama_client.requests.post", return_value=_mock_response(status_code=500, text="boom")):
        with pytest.raises(AIResponseError):
            client.chat_json("sys", "user")


def test_response_parser_handles_fenced_and_invalid_json() -> None:
    fenced = """Here is the output:
```json
{
  "summary": "You meet all listed mandatory criteria.",
  "what_you_meet": ["Minimum Academic Percentage"],
  "what_you_do_not_meet": [],
  "items_needing_review": [],
  "next_steps": ["Confirm on official website"]
}
```"""
    parsed = parse_explanation_response(fenced)
    assert parsed.summary.startswith("You meet")

    doc_parsed = parse_document_analysis_response(
        json.dumps(
            {
                "suggested_doc_type": "made_up_type",
                "summary": "Unclear document.",
                "extracted_details": {"score": 85},
                "uncertainty_notes": ["Verify manually."],
            }
        )
    )
    assert doc_parsed.suggested_doc_type == DocumentType.UNKNOWN
    assert doc_parsed.extracted_details == {"score": "85"}

    with pytest.raises(AIResponseError):
        parse_assistant_response("not json at all")


def test_llama_cannot_override_python_eligibility_status(repo: ScholarshipRepository) -> None:
    mock_client = MagicMock(spec=OllamaClient)
    # Even if LLM falsely claims "LIKELY_ELIGIBLE", Python assessment remains NOT_ELIGIBLE.
    mock_client.chat_json.return_value = json.dumps(
        {
            "summary": "You are probably approved and eligible!",
            "what_you_meet": [],
            "what_you_do_not_meet": [],
            "items_needing_review": [],
            "next_steps": [],
        }
    )
    svc = AssessmentService(repo, EligibilityEngine(), mock_client)
    _, _, assessment = svc.evaluate_eligibility(
        "SYN-CENT-001",
        StudentProfileInput(
            education_level="Undergraduate",
            marks_percentage=40.0,  # FAILS mandatory >= 60%
            annual_family_income=100000,
            age=20,
        ),
    )
    assert assessment.overall_status == OverallEligibilityStatus.NOT_ELIGIBLE
    explanation = svc.explain_assessment(assessment)
    assert explanation.summary != ""
    # Original Python object MUST remain immutable / unchanged
    assert assessment.overall_status == OverallEligibilityStatus.NOT_ELIGIBLE


def test_document_service_falls_back_when_ollama_offline(repo: ScholarshipRepository) -> None:
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.chat_json.side_effect = AIServiceUnavailableError("Ollama offline")
    svc = DocumentService(repo, ollama_client=mock_client)
    pdf = make_pdf_bytes("Income Certificate. Annual Family Income: Rs. 1,50,000.")
    result = svc.process_uploaded_pdf("doc.pdf", pdf, use_ai=True)
    assert result.detected_doc_type == DocumentType.INCOME_CERTIFICATE
    assert result.ai_used is False
    assert result.ai_note is not None and "offline" in result.ai_note.lower()


def test_assistant_service_context_and_validation(repo: ScholarshipRepository) -> None:
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.chat_json.return_value = json.dumps(
        {
            "answer": "This synthetic Karnataka record requires female applicants with Karnataka domicile.",
            "sources": [],
            "uncertainty_note": "Verify on the official website.",
        }
    )
    svc = AssistantService(repo, mock_client, ContextBuilder(repo))

    with pytest.raises(InputValidationError):
        svc.ask_question("  ")

    response = svc.ask_question("Tell me about Karnataka women scholarship")
    assert "Karnataka" in response.answer
    assert len(response.sources) > 0  # Populated with grounded DB sources


def test_context_builder_compact_single_vs_comparison(repo: ScholarshipRepository) -> None:
    builder = ContextBuilder(repo, max_records=4)
    single_ctx, single_sources = builder.build_qa_context(
        "What are the eligibility criteria?",
        selected_scholarship_id="SYN-CENT-001",
    )
    assert len(single_sources) == 1
    assert "SYN-CENT-001" in single_ctx

    cmp_ctx, cmp_sources = builder.build_qa_context(
        "Compare this with another Karnataka scholarship",
        selected_scholarship_id="SYN-CENT-001",
    )
    assert len(cmp_sources) >= 2
    assert "SYN-CENT-001" in cmp_ctx
