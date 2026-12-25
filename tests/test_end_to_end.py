"""End-to-end backend service integration tests (offline + mocked AI)."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

from src.ai.ollama_client import OllamaClient
from src.database.repository import ScholarshipRepository
from src.models.enums import OverallEligibilityStatus, ProviderType
from src.models.scholarship import ScholarshipFilter
from src.services.assessment_service import AssessmentService
from src.services.assistant_service import AssistantService
from src.services.document_service import DocumentService
from src.services.report_service import ReportService
from src.services.scholarship_service import ScholarshipService
from src.utils.exceptions import AIServiceUnavailableError
from tests.conftest import make_pdf_bytes


def test_end_to_end_workflow_with_mocked_ai(repo: ScholarshipRepository) -> None:
    mock_ollama = MagicMock(spec=OllamaClient)
    mock_ollama.chat_json.side_effect = [
        # Explanation response
        json.dumps(
            {
                "summary": "All listed mandatory criteria are satisfied for this preliminary check.",
                "what_you_meet": ["Education", "Marks", "Income", "Age"],
                "what_you_do_not_meet": [],
                "items_needing_review": [],
                "next_steps": ["Upload remaining documents and verify official notice."],
            }
        ),
        # Document analysis response
        json.dumps(
            {
                "suggested_doc_type": "income_certificate",
                "summary": "Text states annual family income of Rs. 2,00,000.",
                "extracted_details": {"annual_income": "Rs. 2,00,000"},
                "uncertainty_notes": [],
            }
        ),
        # Q&A response
        json.dumps(
            {
                "answer": "This sample record requires a marksheet, income certificate, and bonafide certificate.",
                "sources": ["SYN-CENT-001"],
                "uncertainty_note": None,
            }
        ),
    ]

    schol_svc = ScholarshipService(repo)
    matches = schol_svc.list_scholarships(
        ScholarshipFilter(
            query="Merit-cum-Means",
            provider_type=ProviderType.CENTRAL_GOVERNMENT,
            active_only=True,
        )
    )
    target = schol_svc.get_scholarship_detail(matches[0].scholarship_id)
    assert target.scholarship_id == "SYN-CENT-001"

    assess_svc = AssessmentService(repo, ollama_client=mock_ollama)
    scholarship, student, assessment = assess_svc.evaluate_eligibility(
        target.scholarship_id,
        {
            "education_level": "Undergraduate",
            "marks_percentage": 78.5,
            "annual_family_income": 200000,
            "age": 19,
        },
    )
    assert assessment.overall_status == OverallEligibilityStatus.LIKELY_ELIGIBLE
    explanation = assess_svc.explain_assessment(assessment)

    doc_svc = DocumentService(repo, ollama_client=mock_ollama)
    pdf_doc = make_pdf_bytes(
        "Income Certificate issued by Tahsildar. Annual Family Income Rs. 2,00,000."
    )
    analyzed = doc_svc.process_uploaded_pdf("income.pdf", pdf_doc, use_ai=True)
    missing = doc_svc.compare_required_documents(target.scholarship_id, [analyzed])
    assert "Annual Family Income Certificate" in missing.identified_docs
    assert "Latest Academic Marksheet" in missing.missing_mandatory_docs

    assistant_svc = AssistantService(repo, mock_ollama)
    qa = assistant_svc.ask_question(
        "What documents are required?",
        selected_scholarship_id=target.scholarship_id,
        assessment=assessment,
        documents=[analyzed],
    )
    assert "marksheet" in qa.answer.lower()

    pdf_bytes = ReportService().generate_pdf_report(
        scholarship=scholarship,
        student_input=student,
        assessment=assessment,
        missing_docs=missing,
        document_results=[analyzed],
        ai_explanation=explanation,
    )
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000


def test_end_to_end_core_workflow_works_when_ollama_offline(repo: ScholarshipRepository) -> None:
    offline_ollama = MagicMock(spec=OllamaClient)
    offline_ollama.chat_json.side_effect = AIServiceUnavailableError("Ollama offline")

    schol_svc = ScholarshipService(repo)
    target = schol_svc.get_scholarship_detail("SYN-STAT-001")

    assess_svc = AssessmentService(repo, ollama_client=offline_ollama)
    scholarship, student, assessment = assess_svc.evaluate_eligibility(
        target.scholarship_id,
        {
            "domicile_state": "Maharashtra",
            "education_level": "Undergraduate",
            "category": "OBC",
            "previous_exam_percentage": 68.0,
            "annual_family_income": 300000,
        },
    )
    assert assessment.overall_status == OverallEligibilityStatus.LIKELY_ELIGIBLE

    doc_svc = DocumentService(repo, ollama_client=offline_ollama)
    doc = doc_svc.process_uploaded_pdf(
        "marks.pdf",
        make_pdf_bytes("Statement of Marks. Percentage: 68% Academic Year 2025-26."),
        use_ai=True,
    )
    missing = doc_svc.compare_required_documents(target.scholarship_id, [doc])
    assert "Previous Qualifying Exam Marksheet" in missing.identified_docs
    assert doc.ai_used is False

    pdf_bytes = ReportService().generate_pdf_report(
        scholarship=scholarship,
        student_input=student,
        assessment=assessment,
        missing_docs=missing,
        document_results=[doc],
        ai_explanation=None,
    )
    assert pdf_bytes.startswith(b"%PDF-")
