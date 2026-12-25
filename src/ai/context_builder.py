"""Deterministic keyword-based context builder for grounded AI Q&A (no vector DB)."""

from __future__ import annotations

import re

from src.database.repository import ScholarshipRepository
from src.models.document import DocumentAnalysisResult
from src.models.eligibility import EligibilityAssessment
from src.models.scholarship import ScholarshipDetail
from src.utils.formatting import format_date, format_list, format_optional_text

_STOP_WORDS = {
    "the", "and", "for", "with", "what", "which", "that", "this", "from",
    "have", "does", "are", "can", "about", "scholarship", "scholarships",
    "tell", "please", "give", "show", "need", "needs", "how", "why", "when",
}


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {t for t in tokens if len(t) >= 3 and t not in _STOP_WORDS}


def format_scholarship_context(detail: ScholarshipDetail) -> str:
    """Format a single scholarship record as grounded prompt context."""
    synthetic_tag = " [SAMPLE / SYNTHETIC RECORD]" if detail.is_synthetic else ""
    criteria_lines = [
        f"  - {c.criterion_label} ({'mandatory' if c.is_mandatory else 'optional'}): "
        f"{c.field_name.value} {c.operator.value} {c.expected_value} {c.unit or ''}".strip()
        for c in detail.criteria
    ] or ["  - No structured criteria specified."]
    doc_lines = [
        f"  - {d.doc_label} ({'mandatory' if d.is_mandatory else 'optional'}, type={d.doc_type.value})"
        for d in detail.required_documents
    ] or ["  - No required document list specified."]

    return "\n".join(
        [
            f"Scholarship ID: {detail.scholarship_id}{synthetic_tag}",
            f"Name: {detail.name}",
            f"Provider: {detail.provider_name} ({detail.provider_type.label})",
            f"Active: {'Yes' if detail.is_active else 'No'}",
            f"Education Levels: {format_list(detail.education_levels)}",
            f"Eligible States: {format_list(detail.eligible_states)}",
            f"Courses/Streams: {format_list(detail.courses_streams)}",
            f"Target Categories: {format_list(detail.target_categories)}",
            f"Amount/Benefits: {format_optional_text(detail.amount_benefits)}",
            f"Application Window: {format_date(detail.start_date)} to {format_date(detail.closing_date)}",
            f"Official Source URL: {format_optional_text(detail.official_source_url)}",
            f"Application URL: {format_optional_text(detail.application_url)}",
            f"Last Verified Date: {format_date(detail.last_verified_date)}",
            f"Eligibility Summary: {detail.eligibility_summary}",
            "Structured Eligibility Criteria:",
            *criteria_lines,
            "Required Documents:",
            *doc_lines,
        ]
    )


class ContextBuilder:
    """Selects relevant SQLite scholarship records and session context for Ollama prompts."""

    def __init__(self, repository: ScholarshipRepository, max_records: int = 4) -> None:
        self.repository = repository
        self.max_records = max_records

    def build_qa_context(
        self,
        question: str,
        selected_scholarship_id: str | None = None,
        assessment: EligibilityAssessment | None = None,
        documents: list[DocumentAnalysisResult] | None = None,
    ) -> tuple[str, list[str]]:
        """Return formatted context string and list of referenced source labels."""
        all_details = self.repository.get_all_details()
        selected: list[ScholarshipDetail] = []
        used_ids: set[str] = set()

        if selected_scholarship_id:
            for item in all_details:
                if item.scholarship_id == selected_scholarship_id:
                    selected.append(item)
                    used_ids.add(item.scholarship_id)
                    break

        q_lower = (question or "").lower()
        wants_comparison = any(
            kw in q_lower
            for kw in ("compare", "difference", "between", "other", "another", "better", "alternative", "all")
        )

        # Keep CPU-based local LLM prompts compact when the student asks about one selected scholarship.
        if selected and not wants_comparison:
            scored: list[tuple[int, ScholarshipDetail]] = []
        else:
            q_tokens = _tokenize(question)
            scored = []
            for item in all_details:
                if item.scholarship_id in used_ids:
                    continue
                haystack = " ".join(
                    [
                        item.name,
                        item.provider_name,
                        item.provider_type.label,
                        item.description,
                        item.eligibility_summary,
                        " ".join(item.education_levels),
                        " ".join(item.eligible_states),
                        " ".join(item.courses_streams),
                        " ".join(item.target_categories),
                    ]
                )
                score = len(q_tokens & _tokenize(haystack))
                scored.append((score, item))

            scored.sort(key=lambda pair: (-pair[0], not pair[1].is_active, pair[1].name))
        for score, item in scored:
            if len(selected) >= self.max_records:
                break
            if score > 0 or not selected:
                selected.append(item)
                used_ids.add(item.scholarship_id)

        blocks: list[str] = ["=== SCHOLARSHIP CATALOGUE CONTEXT ==="]
        sources: list[str] = []
        for item in selected:
            blocks.append(format_scholarship_context(item))
            blocks.append("---")
            src_label = f"{item.name} ({item.scholarship_id})"
            if item.official_source_url:
                src_label += f" - {item.official_source_url}"
            if item.is_synthetic:
                src_label += " [SAMPLE/SYNTHETIC]"
            sources.append(src_label)

        if assessment is not None:
            blocks.append("=== LOCKED PYTHON ELIGIBILITY ASSESSMENT (DO NOT OVERRIDE) ===")
            blocks.append(f"Scholarship: {assessment.scholarship_name}")
            blocks.append(f"Authoritative Python Status: {assessment.overall_status.value}")
            blocks.append(f"Summary: {assessment.summary_message}")
            for cr in assessment.criterion_results:
                blocks.append(
                    f"  - {cr.criterion_label} [{'mandatory' if cr.is_mandatory else 'optional'}]: "
                    f"{cr.status.value} (Student: {cr.student_value_display}, Expected: {cr.expected_value_display})"
                )

        if documents:
            blocks.append("=== UPLOADED DOCUMENT EXCERPTS (UNVERIFIED) ===")
            for doc in documents[:3]:
                excerpt = (doc.raw_text_excerpt or "")[:700].strip()
                blocks.append(
                    f"File: {doc.file_name} | Status: {doc.extraction_status.value} | "
                    f"Resolved Type: {doc.resolved_doc_type.value}"
                )
                if excerpt:
                    blocks.append(f"Excerpt: {excerpt}")

        return "\n".join(blocks), sources
