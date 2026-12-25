"""Guardrailed prompt templates for Ollama/Llama tasks."""

from __future__ import annotations

import json

from src.models.eligibility import EligibilityAssessment

EXPLANATION_SYSTEM_PROMPT = """You are a helpful student scholarship assistant.
STRICT RULES:
1. You MUST explain ONLY the provided Python eligibility assessment.
2. NEVER change, override, contradict, or recalculate the overall status or any criterion status.
3. NEVER invent scholarship rules, amounts, deadlines, or official URLs.
4. Keep explanations simple, encouraging, and clear for Indian students.
5. Note clearly if the record is marked [SAMPLE / SYNTHETIC].
6. Respond ONLY with a valid JSON object matching this schema:
{
  "summary": "short plain-language explanation keeping the exact Python status",
  "what_you_meet": ["list of satisfied criteria strings"],
  "what_you_do_not_meet": ["list of failed mandatory criteria strings"],
  "items_needing_review": ["list of unknown/review items strings"],
  "next_steps": ["practical student next steps"],
  "disclaimer": "preliminary explanation disclaimer"
}"""

DOCUMENT_SYSTEM_PROMPT = """You are assisting with preliminary extraction from student-uploaded PDF text.
STRICT RULES:
1. Base your analysis STRICTLY on the extracted text provided, NEVER on the filename alone.
2. Clearly treat every extracted detail as UNVERIFIED (never claim authenticity or official verification).
3. Choose suggested_doc_type ONLY from: marksheet, income_certificate, admission_letter, bonafide_certificate, domicile_certificate, caste_certificate, disability_certificate, id_proof, other, unknown.
4. If the text is unclear or insufficient, return "unknown" and add an uncertainty note.
5. Respond ONLY with a valid JSON object matching this schema:
{
  "suggested_doc_type": "one allowed enum value",
  "summary": "concise 1-3 sentence summary of the text",
  "extracted_details": {"field_name": "extracted unverified value"},
  "uncertainty_notes": ["notes about unclear or missing fields"]
}"""

QA_SYSTEM_PROMPT = """You are an AI-powered scholarship guidance assistant for students in India.
STRICT RULES:
1. Answer using ONLY the supplied scholarship catalogue context and session context.
2. NEVER invent eligibility rules, deadlines, scholarship amounts, or URLs not present in the context.
3. NEVER override any locked Python eligibility assessment status in the context.
4. If information is missing or unavailable, explicitly state that you do not have verified information for that detail and advise checking the official scholarship source.
5. Always mention when referring to a [SAMPLE / SYNTHETIC] record.
6. Frame answers as preliminary guidance, never as official approval or rejection.
7. Respond ONLY with a valid JSON object matching this schema:
{
  "answer": "clear, student-friendly answer",
  "sources": ["source labels/URLs from context only"],
  "uncertainty_note": "optional string or null",
  "disclaimer": "preliminary guidance disclaimer"
}"""


def build_explanation_user_prompt(assessment: EligibilityAssessment) -> str:
    payload = {
        "scholarship_name": assessment.scholarship_name,
        "provider_name": assessment.provider_name,
        "is_synthetic": assessment.is_synthetic,
        "locked_python_overall_status": assessment.overall_status.value,
        "python_summary": assessment.summary_message,
        "criteria": [
            {
                "label": c.criterion_label,
                "mandatory": c.is_mandatory,
                "status": c.status.value,
                "expected": c.expected_value_display,
                "student_value": c.student_value_display,
                "reason": c.reason,
            }
            for c in assessment.criterion_results
        ],
        "official_source_url": assessment.official_source_url,
    }
    return (
        "Explain this locked Python eligibility assessment in simple language. "
        "Do NOT change any status:\n"
        f"{json.dumps(payload, indent=2)}"
    )


def build_document_user_prompt(extracted_text: str) -> str:
    truncated = (extracted_text or "")[:3500]
    return (
        "Analyze the following extracted PDF text (treat as unverified; do not infer from filename):\n"
        f"---\n{truncated}\n---"
    )


def build_qa_user_prompt(question: str, context: str) -> str:
    return f"{context}\n\nStudent Question: {question.strip()}"
