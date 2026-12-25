"""Unit tests for Pydantic v2 models and validation edge cases."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from src.models.ai import (
    AIAssistantResponse,
    AIDocumentAnalysisResponse,
    AIExplanationResponse,
)
from src.models.enums import (
    CriterionOperator,
    CriterionValueType,
    DocumentType,
    ProviderType,
    StudentFieldName,
)
from src.models.scholarship import EligibilityCriterion, ScholarshipDetail
from src.models.student import StudentProfileInput


def test_student_profile_valid_inputs() -> None:
    profile = StudentProfileInput(
        age=20,
        domicile_state="Maharashtra",
        gender="Female",
        category="OBC",
        minority_status=False,
        disability_status=False,
        education_level="Undergraduate",
        course_stream="Computer Science",
        academic_year=2,
        marks_percentage=82.5,
        cgpa=8.6,
        previous_exam_percentage=88.0,
        institution_type="Government",
        annual_family_income=250000,
        income_category="Low Income",
    )
    assert profile.marks_percentage == 82.5
    assert profile.resolved_age() == 20


def test_student_profile_blank_strings_normalize_to_none() -> None:
    profile = StudentProfileInput(
        domicile_state="   ",
        gender="",
        category="  ",
        education_level="",
        course_stream="",
    )
    assert profile.domicile_state is None
    assert profile.gender is None
    assert profile.category is None
    assert profile.education_level is None
    assert profile.course_stream is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"marks_percentage": -0.1},
        {"marks_percentage": 100.1},
        {"cgpa": -1.0},
        {"cgpa": 10.5},
        {"annual_family_income": -1},
        {"age": -5},
        {"age": 121},
        {"academic_year": 0},
        {"date_of_birth": date.today() + timedelta(days=1)},
    ],
)
def test_student_profile_rejects_invalid_values(kwargs: dict) -> None:
    with pytest.raises(ValidationError):
        StudentProfileInput(**kwargs)


def test_student_profile_resolved_age_from_dob() -> None:
    profile = StudentProfileInput(date_of_birth=date(2005, 6, 15))
    assert profile.resolved_age(reference_date=date(2025, 6, 14)) == 19
    assert profile.resolved_age(reference_date=date(2025, 6, 15)) == 20


def test_criterion_validation_operators() -> None:
    # Valid IN
    c = EligibilityCriterion(
        field_name=StudentFieldName.CATEGORY,
        criterion_label="Eligible Category",
        operator=CriterionOperator.IN,
        expected_value=["SC", "ST"],
        value_type=CriterionValueType.LIST,
    )
    assert c.expected_value == ["SC", "ST"]

    # Invalid empty IN
    with pytest.raises(ValidationError):
        EligibilityCriterion(
            field_name=StudentFieldName.CATEGORY,
            criterion_label="Eligible Category",
            operator=CriterionOperator.IN,
            expected_value=[],
            value_type=CriterionValueType.LIST,
        )

    # Invalid RANGE where min > max
    with pytest.raises(ValidationError):
        EligibilityCriterion(
            field_name=StudentFieldName.AGE,
            criterion_label="Age Range",
            operator=CriterionOperator.RANGE,
            expected_value={"min": 25, "max": 18},
            value_type=CriterionValueType.RANGE,
        )

    # Invalid BOOL with non-bool
    with pytest.raises(ValidationError):
        EligibilityCriterion(
            field_name=StudentFieldName.DISABILITY_STATUS,
            criterion_label="Disability",
            operator=CriterionOperator.BOOL,
            expected_value="yes",
            value_type=CriterionValueType.BOOLEAN,
        )

    # Invalid numeric operator with boolean
    with pytest.raises(ValidationError):
        EligibilityCriterion(
            field_name=StudentFieldName.MARKS_PERCENTAGE,
            criterion_label="Minimum Marks",
            operator=CriterionOperator.GTE,
            expected_value=True,
            value_type=CriterionValueType.NUMBER,
        )


def test_scholarship_detail_date_order_validation() -> None:
    with pytest.raises(ValidationError):
        ScholarshipDetail(
            scholarship_id="SYN-BAD-001",
            name="Bad Date Sample",
            provider_name="Test Provider",
            provider_type=ProviderType.CENTRAL_GOVERNMENT,
            description="Synthetic scholarship for validation test.",
            education_levels=["Undergraduate"],
            eligible_states=["ALL"],
            courses_streams=["ALL"],
            target_categories=["ALL"],
            eligibility_summary="Test summary.",
            start_date=date(2026, 12, 31),
            closing_date=date(2026, 1, 1),
            is_synthetic=True,
        )


def test_ai_models_validate_defaults() -> None:
    exp = AIExplanationResponse(summary="You meet all listed criteria.")
    assert "Python rules" in exp.disclaimer

    doc = AIDocumentAnalysisResponse(
        suggested_doc_type=DocumentType.INCOME_CERTIFICATE,
        summary="Appears to state annual family income.",
    )
    assert doc.suggested_doc_type == DocumentType.INCOME_CERTIFICATE

    qa = AIAssistantResponse(answer="Based on the sample record, you may review income limits.")
    assert qa.sources == []
