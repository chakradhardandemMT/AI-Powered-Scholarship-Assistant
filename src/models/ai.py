"""Pydantic v2 models for validated Ollama/Llama responses and health status."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from src.models.enums import DocumentType


class AIHealthStatus(BaseModel):
    """Status of the local Ollama service and configured Llama model."""

    model_config = ConfigDict(extra="forbid")

    available: bool
    base_url: str
    model: str
    model_installed: bool = False
    message: str


class AIExplanationResponse(BaseModel):
    """Plain-language AI explanation of an already-locked Python eligibility assessment."""

    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=5, max_length=1200)
    what_you_meet: list[str] = Field(default_factory=list)
    what_you_do_not_meet: list[str] = Field(default_factory=list)
    items_needing_review: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "AI-generated plain-language explanation only. Final eligibility is determined by "
        "Python rules for preliminary guidance and officially by the scholarship provider."
    )


class AIDocumentAnalysisResponse(BaseModel):
    """Structured AI interpretation of extracted PDF text (always unverified)."""

    model_config = ConfigDict(extra="forbid")

    suggested_doc_type: DocumentType = DocumentType.UNKNOWN
    summary: str = Field(min_length=3, max_length=1000)
    extracted_details: dict[str, str] = Field(default_factory=dict)
    uncertainty_notes: list[str] = Field(default_factory=list)


class AIAssistantResponse(BaseModel):
    """Grounded Q&A response from Ollama/Llama."""

    model_config = ConfigDict(extra="forbid")

    answer: str = Field(min_length=3, max_length=2500)
    sources: list[str] = Field(default_factory=list)
    uncertainty_note: str | None = None
    disclaimer: str = (
        "Preliminary AI guidance based on available catalogue records and session context. "
        "Always verify official details on the provider's website."
    )
