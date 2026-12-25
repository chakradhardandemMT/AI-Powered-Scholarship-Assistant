"""Thorough unit tests for the deterministic Python EligibilityEngine."""

from __future__ import annotations

from datetime import date

import pytest

from src.database.repository import ScholarshipRepository
from src.models.enums import (
    CriterionOperator,
    CriterionStatus,
    CriterionValueType,
    OverallEligibilityStatus,
    ProviderType,
    StudentFieldName,
)
from src.models.scholarship import EligibilityCriterion, ScholarshipDetail
from src.models.student import StudentProfileInput
from src.services.eligibility_engine import EligibilityEngine


def test_exact_boundary_values_likely_eligible(repo: ScholarshipRepository) -> None:
    engine = EligibilityEngine()
    scholarship = repo.get_scholarship_detail("SYN-CENT-001")
    # Exact boundaries: marks=60.0 (>=60), income=250000 (<=250000), age=17 (17..25)
    student = StudentProfileInput(
        education_level="Undergraduate",
        marks_percentage=60.0,
        annual_family_income=250000,
        age=17,
        disability_status=False,  # optional criterion NOT_MET must NOT fail overall
    )
    result = engine.evaluate(scholarship, student)
    assert result.overall_status == OverallEligibilityStatus.LIKELY_ELIGIBLE
    assert result.failed_criteria == []
    assert result.unknown_criteria == []
    assert len(result.optional_notes) == 1


def test_boundary_failure_marks_not_eligible(repo: ScholarshipRepository) -> None:
    engine = EligibilityEngine()
    scholarship = repo.get_scholarship_detail("SYN-CENT-001")
    student = StudentProfileInput(
        education_level="Undergraduate",
        marks_percentage=59.99,
        annual_family_income=250000,
        age=25,
    )
    result = engine.evaluate(scholarship, student)
    assert result.overall_status == OverallEligibilityStatus.NOT_ELIGIBLE
    assert [c.field_name for c in result.failed_criteria] == ["marks_percentage"]


def test_strict_lt_boundary_for_income(repo: ScholarshipRepository) -> None:
    engine = EligibilityEngine()
    scholarship = repo.get_scholarship_detail("SYN-STAT-002")
    # Rule is strictly < 350000
    at_limit = StudentProfileInput(
        domicile_state="Karnataka",
        gender="Female",
        marks_percentage=70.0,
        annual_family_income=350000,
    )
    assert engine.evaluate(scholarship, at_limit).overall_status == OverallEligibilityStatus.NOT_ELIGIBLE

    just_below = at_limit.model_copy(update={"annual_family_income": 349999})
    assert engine.evaluate(scholarship, just_below).overall_status == OverallEligibilityStatus.LIKELY_ELIGIBLE


def test_missing_mandatory_field_yields_needs_review(repo: ScholarshipRepository) -> None:
    engine = EligibilityEngine()
    scholarship = repo.get_scholarship_detail("SYN-CENT-001")
    student = StudentProfileInput(
        education_level="Undergraduate",
        marks_percentage=80.0,
        # annual_family_income intentionally omitted
        age=20,
    )
    result = engine.evaluate(scholarship, student)
    assert result.overall_status == OverallEligibilityStatus.NEEDS_REVIEW
    assert [c.field_name for c in result.unknown_criteria] == ["annual_family_income"]


def test_one_failed_plus_unknown_still_not_eligible(repo: ScholarshipRepository) -> None:
    engine = EligibilityEngine()
    scholarship = repo.get_scholarship_detail("SYN-CENT-001")
    student = StudentProfileInput(
        education_level="Undergraduate",
        marks_percentage=45.0,  # fails mandatory
        # income & age missing -> UNKNOWN
    )
    result = engine.evaluate(scholarship, student)
    assert result.overall_status == OverallEligibilityStatus.NOT_ELIGIBLE
    assert len(result.failed_criteria) == 1
    assert len(result.unknown_criteria) == 2


def test_cgpa_percentage_mismatch_never_auto_converts(repo: ScholarshipRepository) -> None:
    engine = EligibilityEngine()
    cgpa_schol = repo.get_scholarship_detail("SYN-PRIV-002")
    student_pct_only = StudentProfileInput(
        education_level="Postgraduate",
        marks_percentage=85.0,  # CGPA missing!
        academic_year=1,
    )
    result = engine.evaluate(cgpa_schol, student_pct_only)
    assert result.overall_status == OverallEligibilityStatus.NEEDS_REVIEW
    cgpa_item = next(c for c in result.criterion_results if c.field_name == "cgpa")
    assert cgpa_item.status == CriterionStatus.UNKNOWN
    assert "cannot be automatically converted" in cgpa_item.reason.lower()

    pct_schol = repo.get_scholarship_detail("SYN-CENT-001")
    student_cgpa_only = StudentProfileInput(
        education_level="Undergraduate",
        cgpa=9.2,  # percentage missing!
        annual_family_income=100000,
        age=19,
    )
    result2 = engine.evaluate(pct_schol, student_cgpa_only)
    assert result2.overall_status == OverallEligibilityStatus.NEEDS_REVIEW
    pct_item = next(c for c in result2.criterion_results if c.field_name == "marks_percentage")
    assert pct_item.status == CriterionStatus.UNKNOWN
    assert "cannot be automatically converted" in pct_item.reason.lower()


def test_zero_criteria_defaults_to_needs_review(repo: ScholarshipRepository) -> None:
    engine = EligibilityEngine()
    inactive = repo.get_scholarship_detail("SYN-PRIV-003")
    result = engine.evaluate(inactive, StudentProfileInput())
    assert result.overall_status == OverallEligibilityStatus.NEEDS_REVIEW


def test_dob_resolves_age_boundary() -> None:
    today = date.today()
    dob_25 = date(today.year - 25, today.month, today.day)
    scholarship = ScholarshipDetail(
        scholarship_id="SYN-OP-TEST",
        name="[SAMPLE] Operator Coverage",
        provider_name="Test",
        provider_type=ProviderType.PRIVATE,
        description="Tests neq, gt, not_in, contains operators.",
        education_levels=["Undergraduate"],
        eligible_states=["ALL"],
        courses_streams=["ALL"],
        target_categories=["ALL"],
        eligibility_summary="Operator test.",
        is_synthetic=True,
        criteria=[
            EligibilityCriterion(
                field_name=StudentFieldName.AGE,
                criterion_label="Age <= 25",
                operator=CriterionOperator.LTE,
                expected_value=25,
                value_type=CriterionValueType.INTEGER,
            ),
            EligibilityCriterion(
                field_name=StudentFieldName.COURSE_STREAM,
                criterion_label="Contains eng",
                operator=CriterionOperator.CONTAINS,
                expected_value="eng",
                value_type=CriterionValueType.STRING,
            ),
            EligibilityCriterion(
                field_name=StudentFieldName.CATEGORY,
                criterion_label="Not in General",
                operator=CriterionOperator.NOT_IN,
                expected_value=["General"],
                value_type=CriterionValueType.LIST,
            ),
            EligibilityCriterion(
                field_name=StudentFieldName.GENDER,
                criterion_label="Not equal X",
                operator=CriterionOperator.NEQ,
                expected_value="X",
                value_type=CriterionValueType.STRING,
            ),
            EligibilityCriterion(
                field_name=StudentFieldName.ACADEMIC_YEAR,
                criterion_label="Year > 1",
                operator=CriterionOperator.GT,
                expected_value=1,
                value_type=CriterionValueType.INTEGER,
            ),
        ],
    )
    student = StudentProfileInput(
        date_of_birth=dob_25,
        course_stream="Computer Engineering",
        category="OBC",
        gender="Female",
        academic_year=2,
    )
    result = EligibilityEngine().evaluate(scholarship, student)
    assert result.overall_status == OverallEligibilityStatus.LIKELY_ELIGIBLE
