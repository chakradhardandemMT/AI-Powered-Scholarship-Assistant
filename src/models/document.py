"""Pydantic v2 models for document extraction, analysis, and missing document checks."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from src.models.enums import DocumentType, ExtractionStatus, MissingDocStatus


class ExtractedDocument(BaseModel):
    """Result of validating and extracting selectable text from a temporary PDF."""

    model_config = ConfigDict(extra="forbid")

    file_name: str
    file_size_bytes: int = Field(ge=0)
    page_count: int = Field(ge=0, default=0)
    char_count: int = Field(ge=0, default=0)
    extraction_status: ExtractionStatus
    extracted_text: str = ""
    status_message: str


class ExtractedFieldCandidate(BaseModel):
    """Candidate academic/financial detail extracted from text (always unverified)."""

    model_config = ConfigDict(extra="forbid")

    label: str
    value: str
    source: str = "Heuristic text extraction"
    is_verified: bool = False


class DocumentAnalysisResult(BaseModel):
    """Combined extraction, heuristic analysis, optional AI summary, and student review state."""

    model_config = ConfigDict(extra="forbid")

    file_name: str
    file_size_bytes: int
    page_count: int
    char_count: int
    extraction_status: ExtractionStatus
    status_message: str
    detected_doc_type: DocumentType = DocumentType.UNKNOWN
    detection_method: str = "none"
    student_confirmed_doc_type: DocumentType | None = None
    summary: str | None = None
    extracted_fields: list[ExtractedFieldCandidate] = Field(default_factory=list)
    ai_used: bool = False
    ai_note: str | None = None
    manual_review_required: bool = False
    raw_text_excerpt: str = ""

    @property
    def resolved_doc_type(self) -> DocumentType:
        """Return student-confirmed type when explicitly reviewed, else content-detected type."""
        if self.student_confirmed_doc_type is not None:
            return self.student_confirmed_doc_type
        return self.detected_doc_type


class RequiredDocCheckItem(BaseModel):
    """Comparison outcome for a single required document entry."""

    model_config = ConfigDict(extra="forbid")

    doc_type: DocumentType
    doc_label: str
    is_mandatory: bool
    status: MissingDocStatus
    matched_files: list[str] = Field(default_factory=list)
    note: str


class MissingDocumentSummary(BaseModel):
    """Structured comparison of scholarship required documents vs uploaded documents."""

    model_config = ConfigDict(extra="forbid")

    scholarship_id: str
    required_items: list[RequiredDocCheckItem] = Field(default_factory=list)
    uploaded_file_names: list[str] = Field(default_factory=list)
    identified_docs: list[str] = Field(default_factory=list)
    missing_mandatory_docs: list[str] = Field(default_factory=list)
    missing_optional_docs: list[str] = Field(default_factory=list)
    unidentified_files: list[str] = Field(default_factory=list)
    manual_review_files: list[str] = Field(default_factory=list)
