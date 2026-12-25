"""Pydantic v2 models for deterministic eligibility engine outputs."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from src.models.enums import CriterionStatus, OverallEligibilityStatus
from src.utils.formatting import PRELIMINARY_DISCLAIMER


class CriterionResult(BaseModel):
    """Evaluation outcome for a single scholarship eligibility criterion."""

    model_config = ConfigDict(extra="forbid")

    field_name: str
    criterion_label: str
    is_mandatory: bool
    operator: str
    expected_value_display: str
    student_value_display: str
    status: CriterionStatus
    reason: str
    raw_expected_value: Any = None
    raw_student_value: Any = None


class EligibilityAssessment(BaseModel):
    """Authoritative preliminary eligibility assessment returned by Python EligibilityEngine."""

    model_config = ConfigDict(extra="forbid")

    scholarship_id: str
    scholarship_name: str
    provider_name: str
    is_synthetic: bool = False
    assessed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    overall_status: OverallEligibilityStatus
    summary_message: str
    criterion_results: list[CriterionResult] = Field(default_factory=list)
    met_criteria: list[CriterionResult] = Field(default_factory=list)
    failed_criteria: list[CriterionResult] = Field(default_factory=list)
    unknown_criteria: list[CriterionResult] = Field(default_factory=list)
    optional_notes: list[str] = Field(default_factory=list)
    official_source_url: str | None = None
    last_verified_date: str | None = None
    disclaimer: str = PRELIMINARY_DISCLAIMER
