"""Pydantic v2 models for scholarships, criteria, required documents, and search filters."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.models.enums import (
    CriterionOperator,
    CriterionValueType,
    DocumentType,
    ProviderType,
    StudentFieldName,
)


class EligibilityCriterion(BaseModel):
    """Structured eligibility rule evaluated by the Python EligibilityEngine."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    criterion_id: int | None = None
    field_name: StudentFieldName
    criterion_label: str = Field(min_length=2, max_length=160)
    operator: CriterionOperator
    expected_value: Any
    value_type: CriterionValueType
    unit: str | None = Field(default=None, max_length=40)
    is_mandatory: bool = True
    explanation_template: str | None = Field(default=None, max_length=500)
    display_order: int = 0

    @model_validator(mode="after")
    def validate_operator_and_value(self) -> "EligibilityCriterion":
        if self.operator in {CriterionOperator.IN, CriterionOperator.NOT_IN}:
            if not isinstance(self.expected_value, list) or len(self.expected_value) == 0:
                raise ValueError(f"Operator '{self.operator.value}' requires a non-empty list expected_value.")
        elif self.operator == CriterionOperator.RANGE:
            if not isinstance(self.expected_value, dict):
                raise ValueError("Operator 'range' requires a dict with 'min' and/or 'max'.")
            if "min" not in self.expected_value and "max" not in self.expected_value:
                raise ValueError("Operator 'range' must specify at least 'min' or 'max'.")
            min_v = self.expected_value.get("min")
            max_v = self.expected_value.get("max")
            if min_v is not None and max_v is not None and float(min_v) > float(max_v):
                raise ValueError("Range 'min' cannot be greater than 'max'.")
        elif self.operator == CriterionOperator.BOOL:
            if not isinstance(self.expected_value, bool):
                raise ValueError("Operator 'bool' requires a boolean expected_value.")
        elif self.operator in {
            CriterionOperator.GT,
            CriterionOperator.GTE,
            CriterionOperator.LT,
            CriterionOperator.LTE,
        }:
            if isinstance(self.expected_value, bool) or not isinstance(self.expected_value, (int, float)):
                raise ValueError(f"Operator '{self.operator.value}' requires a numeric expected_value.")
        return self


class RequiredDocument(BaseModel):
    """Supporting document expected for a scholarship."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    document_req_id: int | None = None
    doc_type: DocumentType
    doc_label: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=500)
    is_mandatory: bool = True
    display_order: int = 0


class ScholarshipSummary(BaseModel):
    """Lightweight scholarship representation for Explorer cards and lists."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    scholarship_id: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=240)
    provider_name: str = Field(min_length=2, max_length=200)
    provider_type: ProviderType
    description: str = Field(min_length=5, max_length=2000)
    education_levels: list[str] = Field(min_length=1)
    eligible_states: list[str] = Field(min_length=1)
    courses_streams: list[str] = Field(min_length=1)
    target_categories: list[str] = Field(min_length=1)
    amount_benefits: str | None = None
    start_date: date | None = None
    closing_date: date | None = None
    eligibility_summary: str = Field(min_length=5, max_length=2000)
    official_source_url: str | None = None
    application_url: str | None = None
    last_verified_date: date | None = None
    is_active: bool = True
    is_synthetic: bool = False

    @field_validator("education_levels", "eligible_states", "courses_streams", "target_categories")
    @classmethod
    def ensure_non_empty_items(cls, values: list[str]) -> list[str]:
        cleaned = [v.strip() for v in values if v and v.strip()]
        if not cleaned:
            raise ValueError("List must contain at least one non-empty item.")
        return cleaned


class ScholarshipDetail(ScholarshipSummary):
    """Full scholarship record including criteria and required documents."""

    criteria: list[EligibilityCriterion] = Field(default_factory=list)
    required_documents: list[RequiredDocument] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_dates(self) -> "ScholarshipDetail":
        if self.start_date and self.closing_date and self.closing_date < self.start_date:
            raise ValueError("closing_date cannot be earlier than start_date.")
        return self


class ScholarshipFilter(BaseModel):
    """Combinable filter criteria for searching scholarships."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    query: str | None = None
    provider_type: ProviderType | None = None
    education_level: str | None = None
    state: str | None = None
    course_stream: str | None = None
    category: str | None = None
    active_only: bool = True


class FilterOptions(BaseModel):
    """Distinct filter choices derived from the SQLite scholarship catalogue."""

    provider_types: list[ProviderType] = Field(default_factory=list)
    education_levels: list[str] = Field(default_factory=list)
    states: list[str] = Field(default_factory=list)
    courses_streams: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
