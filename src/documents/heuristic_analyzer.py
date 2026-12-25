"""Offline content-based document classification and candidate field extraction."""

from __future__ import annotations

import re

from src.models.document import ExtractedFieldCandidate
from src.models.enums import DocumentType

# Keyword rules evaluated strictly against EXTRACTED PDF TEXT (never filename).
_DOC_TYPE_KEYWORDS: dict[DocumentType, tuple[str, ...]] = {
    DocumentType.INCOME_CERTIFICATE: (
        "income certificate",
        "annual family income",
        "annual income",
        "household income",
        "gross annual income",
        "tahsildar",
        "revenue officer",
    ),
    DocumentType.MARKSHEET: (
        "marksheet",
        "mark sheet",
        "statement of marks",
        "grade sheet",
        "grade card",
        "semester",
        "cgpa",
        "sgpa",
        "percentage",
        "total marks",
        "examination",
        "transcript",
    ),
    DocumentType.ADMISSION_LETTER: (
        "admission letter",
        "offer of admission",
        "provisional admission",
        "admitted to",
        "letter of admission",
        "seat allotment",
    ),
    DocumentType.BONAFIDE_CERTIFICATE: (
        "bonafide certificate",
        "bonafide student",
        "bona fide",
        "currently enrolled",
        "is a regular student",
    ),
    DocumentType.DOMICILE_CERTIFICATE: (
        "domicile certificate",
        "certificate of domicile",
        "permanent resident",
        "residence certificate",
        "nativity certificate",
    ),
    DocumentType.CASTE_CERTIFICATE: (
        "caste certificate",
        "community certificate",
        "scheduled caste",
        "scheduled tribe",
        "other backward class",
        "non-creamy layer",
        "economically weaker section",
        "ews certificate",
    ),
    DocumentType.DISABILITY_CERTIFICATE: (
        "disability certificate",
        "persons with disabilities",
        "benchmark disability",
        "udid",
        "percentage of disability",
    ),
    DocumentType.ID_PROOF: (
        "identity card",
        "aadhaar",
        "passport",
        "voter id",
        "driving licence",
        "date of birth",
        "permanent account number",
    ),
}

_PCT_PATTERN = re.compile(r"(?:percentage|marks|score|aggregate)[^0-9]{0,20}(\d{1,3}(?:\.\d{1,2})?)\s*%", re.IGNORECASE)
_PCT_FALLBACK = re.compile(r"\b(\d{2}(?:\.\d{1,2})?)\s*%")
_CGPA_PATTERN = re.compile(r"\b(?:cgpa|sgpa)\b[^0-9]{0,15}(\d{1,2}(?:\.\d{1,2})?)", re.IGNORECASE)
_INCOME_PATTERN = re.compile(
    r"(?:annual\s+(?:family\s+)?income|total\s+income)[^0-9]{0,25}(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d{1,2})?)",
    re.IGNORECASE,
)
_YEAR_PATTERN = re.compile(r"\b(20\d{2}(?:\s*-\s*(?:20)?\d{2})?)\b")


def detect_document_type_from_text(text: str) -> DocumentType:
    """Classify document type using extracted text keywords only (never filename)."""
    normalized = " ".join((text or "").lower().split())
    if not normalized:
        return DocumentType.UNKNOWN

    best_type = DocumentType.UNKNOWN
    best_score = 0
    for doc_type, keywords in _DOC_TYPE_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in normalized)
        # Prefer strong multi-word matches slightly by boosting exact title-like phrases.
        if score > 0 and doc_type.value.replace("_", " ") in normalized:
            score += 2
        if score > best_score:
            best_score = score
            best_type = doc_type
    return best_type if best_score >= 1 else DocumentType.UNKNOWN


def extract_candidate_fields(text: str) -> list[ExtractedFieldCandidate]:
    """Extract unverified candidate numeric/date details from extracted PDF text."""
    candidates: list[ExtractedFieldCandidate] = []
    if not text:
        return candidates

    pct_match = _PCT_PATTERN.search(text) or _PCT_FALLBACK.search(text)
    if pct_match:
        val = float(pct_match.group(1))
        if 0.0 <= val <= 100.0:
            candidates.append(
                ExtractedFieldCandidate(
                    label="Detected Percentage",
                    value=f"{val:g}%",
                    source="Heuristic text extraction (unverified)",
                    is_verified=False,
                )
            )

    cgpa_match = _CGPA_PATTERN.search(text)
    if cgpa_match:
        val = float(cgpa_match.group(1))
        if 0.0 <= val <= 10.0:
            candidates.append(
                ExtractedFieldCandidate(
                    label="Detected CGPA",
                    value=f"{val:g}",
                    source="Heuristic text extraction (unverified)",
                    is_verified=False,
                )
            )

    income_match = _INCOME_PATTERN.search(text)
    if income_match:
        raw_num = income_match.group(1).replace(",", "")
        try:
            income_val = float(raw_num)
            if income_val >= 0:
                candidates.append(
                    ExtractedFieldCandidate(
                        label="Detected Annual Income (INR)",
                        value=f"Rs. {income_val:,.0f}",
                        source="Heuristic text extraction (unverified)",
                        is_verified=False,
                    )
                )
        except ValueError:
            pass

    year_match = _YEAR_PATTERN.search(text)
    if year_match:
        candidates.append(
            ExtractedFieldCandidate(
                label="Detected Year / Academic Session",
                value=year_match.group(1),
                source="Heuristic text extraction (unverified)",
                is_verified=False,
            )
        )

    return candidates
