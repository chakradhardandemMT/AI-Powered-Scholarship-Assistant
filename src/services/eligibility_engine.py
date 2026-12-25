"""Deterministic Python EligibilityEngine — the sole authority for eligibility decisions."""

from __future__ import annotations

from typing import Any

from src.models.eligibility import CriterionResult, EligibilityAssessment
from src.models.enums import (
    CriterionOperator,
    CriterionStatus,
    OverallEligibilityStatus,
    StudentFieldName,
)
from src.models.scholarship import EligibilityCriterion, ScholarshipDetail
from src.models.student import StudentProfileInput
from src.utils.formatting import format_inr


def _format_value(value: Any, unit: str | None = None) -> str:
    if value is None:
        return "Not provided"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, dict):
        min_v = value.get("min")
        max_v = value.get("max")
        suffix = f" {unit}" if unit else ""
        if min_v is not None and max_v is not None:
            return f"{min_v} to {max_v}{suffix}"
        if min_v is not None:
            return f">= {min_v}{suffix}"
        if max_v is not None:
            return f"<= {max_v}{suffix}"
        return str(value)
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    if unit == "INR" and isinstance(value, (int, float)):
        return format_inr(value)
    if unit:
        return f"{value} {unit}"
    return str(value)


def _format_expected(criterion: EligibilityCriterion) -> str:
    op_symbol = {
        CriterionOperator.EQ: "=",
        CriterionOperator.NEQ: "!=",
        CriterionOperator.GT: ">",
        CriterionOperator.GTE: ">=",
        CriterionOperator.LT: "<",
        CriterionOperator.LTE: "<=",
        CriterionOperator.IN: "one of",
        CriterionOperator.NOT_IN: "not in",
        CriterionOperator.RANGE: "between",
        CriterionOperator.BOOL: "must be",
        CriterionOperator.CONTAINS: "contains",
    }[criterion.operator]
    return f"{op_symbol} {_format_value(criterion.expected_value, criterion.unit)}"


def _get_student_value(profile: StudentProfileInput, field: StudentFieldName) -> Any:
    if field == StudentFieldName.AGE:
        return profile.resolved_age()
    return getattr(profile, field.value)


def _missing_reason(profile: StudentProfileInput, criterion: EligibilityCriterion) -> str:
    field = criterion.field_name
    if field in {StudentFieldName.MARKS_PERCENTAGE, StudentFieldName.PREVIOUS_EXAM_PERCENTAGE}:
        if profile.cgpa is not None:
            return (
                "Percentage was not provided. CGPA cannot be automatically converted to "
                "percentage because conversion formulas vary by institution — manual review required."
            )
    if field == StudentFieldName.CGPA and profile.marks_percentage is not None:
        return (
            "CGPA was not provided. Percentage cannot be automatically converted to "
            "CGPA because conversion formulas vary by institution — manual review required."
        )
    return (
        f"'{criterion.criterion_label}' was not provided. Missing information is never "
        "assumed to satisfy a criterion."
    )


def _evaluate_operator(
    operator: CriterionOperator,
    actual: Any,
    expected: Any,
) -> tuple[CriterionStatus, str]:
    """Evaluate a single non-null student value against the expected rule value."""
    try:
        if operator == CriterionOperator.EQ:
            if isinstance(actual, str) and isinstance(expected, str):
                passed = actual.strip().lower() == expected.strip().lower()
            else:
                passed = actual == expected
            return (
                CriterionStatus.MET if passed else CriterionStatus.NOT_MET,
                "Matches required value." if passed else "Does not match required value.",
            )

        if operator == CriterionOperator.NEQ:
            if isinstance(actual, str) and isinstance(expected, str):
                passed = actual.strip().lower() != expected.strip().lower()
            else:
                passed = actual != expected
            return (
                CriterionStatus.MET if passed else CriterionStatus.NOT_MET,
                "Satisfies exclusion rule." if passed else "Excluded value provided.",
            )

        if operator in {
            CriterionOperator.GT,
            CriterionOperator.GTE,
            CriterionOperator.LT,
            CriterionOperator.LTE,
        }:
            if isinstance(actual, bool) or not isinstance(actual, (int, float)):
                return (
                    CriterionStatus.UNKNOWN,
                    "Numeric value required to evaluate this criterion.",
                )
            lhs = float(actual)
            rhs = float(expected)
            checks = {
                CriterionOperator.GT: lhs > rhs,
                CriterionOperator.GTE: lhs >= rhs,
                CriterionOperator.LT: lhs < rhs,
                CriterionOperator.LTE: lhs <= rhs,
            }
            passed = checks[operator]
            return (
                CriterionStatus.MET if passed else CriterionStatus.NOT_MET,
                "Meets the required threshold." if passed else "Does not meet the required threshold.",
            )

        if operator in {CriterionOperator.IN, CriterionOperator.NOT_IN}:
            if not isinstance(expected, list):
                return (
                    CriterionStatus.UNKNOWN,
                    "Scholarship rule list is invalid; manual verification required.",
                )
            norm_list = [str(item).strip().lower() for item in expected]
            actual_norm = str(actual).strip().lower()
            if "all" in norm_list:
                passed = operator == CriterionOperator.IN
            else:
                in_list = actual_norm in norm_list
                passed = in_list if operator == CriterionOperator.IN else not in_list
            return (
                CriterionStatus.MET if passed else CriterionStatus.NOT_MET,
                "Falls within the eligible options." if passed else "Not among the eligible options.",
            )

        if operator == CriterionOperator.RANGE:
            if isinstance(actual, bool) or not isinstance(actual, (int, float)) or not isinstance(expected, dict):
                return (
                    CriterionStatus.UNKNOWN,
                    "Numeric range evaluation could not be completed; manual review required.",
                )
            val = float(actual)
            min_v = expected.get("min")
            max_v = expected.get("max")
            above_min = True if min_v is None else val >= float(min_v)
            below_max = True if max_v is None else val <= float(max_v)
            passed = above_min and below_max
            return (
                CriterionStatus.MET if passed else CriterionStatus.NOT_MET,
                "Within the allowed range (inclusive)." if passed else "Outside the allowed range.",
            )

        if operator == CriterionOperator.BOOL:
            if not isinstance(actual, bool):
                return (
                    CriterionStatus.UNKNOWN,
                    "Yes/No response required to evaluate this criterion.",
                )
            passed = actual is bool(expected)
            return (
                CriterionStatus.MET if passed else CriterionStatus.NOT_MET,
                "Matches required Yes/No condition." if passed else "Does not match required Yes/No condition.",
            )

        if operator == CriterionOperator.CONTAINS:
            passed = str(expected).strip().lower() in str(actual).strip().lower()
            return (
                CriterionStatus.MET if passed else CriterionStatus.NOT_MET,
                "Matches required keyword." if passed else "Does not contain required keyword.",
            )

    except (TypeError, ValueError):
        return (
            CriterionStatus.UNKNOWN,
            "Unable to compare provided value with rule; manual verification required.",
        )

    return (
        CriterionStatus.UNKNOWN,
        "Unsupported criterion rule operator; manual verification required.",
    )


class EligibilityEngine:
    """Pure, deterministic evaluator comparing StudentProfileInput against scholarship criteria."""

    def get_required_fields(self, scholarship: ScholarshipDetail) -> list[StudentFieldName]:
        """Return deduplicated, ordered student input fields referenced by the scholarship."""
        ordered: list[StudentFieldName] = []
        seen: set[StudentFieldName] = set()
        for criterion in sorted(scholarship.criteria, key=lambda c: c.display_order):
            if criterion.field_name not in seen:
                seen.add(criterion.field_name)
                ordered.append(criterion.field_name)
        return ordered

    def evaluate(
        self,
        scholarship: ScholarshipDetail,
        student: StudentProfileInput,
    ) -> EligibilityAssessment:
        """Evaluate every criterion and return the authoritative EligibilityAssessment."""
        results: list[CriterionResult] = []
        met_mandatory: list[CriterionResult] = []
        failed_mandatory: list[CriterionResult] = []
        unknown_mandatory: list[CriterionResult] = []
        optional_notes: list[str] = []

        ordered_criteria = sorted(scholarship.criteria, key=lambda c: c.display_order)
        for criterion in ordered_criteria:
            actual = _get_student_value(student, criterion.field_name)
            expected_disp = _format_expected(criterion)
            actual_disp = _format_value(actual, criterion.unit)

            if actual is None:
                status = CriterionStatus.UNKNOWN
                reason = _missing_reason(student, criterion)
            else:
                status, reason = _evaluate_operator(
                    criterion.operator,
                    actual,
                    criterion.expected_value,
                )

            if criterion.explanation_template and status != CriterionStatus.UNKNOWN:
                reason = f"{reason} ({criterion.explanation_template})"

            item = CriterionResult(
                field_name=criterion.field_name.value,
                criterion_label=criterion.criterion_label,
                is_mandatory=criterion.is_mandatory,
                operator=criterion.operator.value,
                expected_value_display=expected_disp,
                student_value_display=actual_disp,
                status=status,
                reason=reason,
                raw_expected_value=criterion.expected_value,
                raw_student_value=actual,
            )
            results.append(item)

            if criterion.is_mandatory:
                if status == CriterionStatus.MET:
                    met_mandatory.append(item)
                elif status == CriterionStatus.NOT_MET:
                    failed_mandatory.append(item)
                else:
                    unknown_mandatory.append(item)
            else:
                optional_notes.append(
                    f"Optional criterion '{criterion.criterion_label}': {status.value} — {reason}"
                )

        # Authoritative precedence rules (BRD §6 BR-06)
        mandatory_count = len(met_mandatory) + len(failed_mandatory) + len(unknown_mandatory)
        if mandatory_count == 0:
            overall = OverallEligibilityStatus.NEEDS_REVIEW
            summary = (
                "No structured mandatory eligibility criteria are available for this scholarship. "
                "Manual review against the official source is required."
            )
        elif failed_mandatory:
            overall = OverallEligibilityStatus.NOT_ELIGIBLE
            summary = (
                f"Based on the details provided, {len(failed_mandatory)} mandatory criterion/criteria "
                "were not met. Please verify the official rules for any exceptions."
            )
        elif unknown_mandatory:
            overall = OverallEligibilityStatus.NEEDS_REVIEW
            summary = (
                f"No mandatory criteria failed, but {len(unknown_mandatory)} mandatory "
                "criterion/criteria could not be confirmed from the details provided."
            )
        else:
            overall = OverallEligibilityStatus.LIKELY_ELIGIBLE
            summary = (
                f"All {len(met_mandatory)} mandatory criteria appear satisfied based on your "
                "inputs. This is a preliminary check only — confirm on the official portal."
            )

        return EligibilityAssessment(
            scholarship_id=scholarship.scholarship_id,
            scholarship_name=scholarship.name,
            provider_name=scholarship.provider_name,
            is_synthetic=scholarship.is_synthetic,
            overall_status=overall,
            summary_message=summary,
            criterion_results=results,
            met_criteria=[r for r in results if r.status == CriterionStatus.MET],
            failed_criteria=[r for r in results if r.status == CriterionStatus.NOT_MET and r.is_mandatory],
            unknown_criteria=[r for r in results if r.status == CriterionStatus.UNKNOWN and r.is_mandatory],
            optional_notes=optional_notes,
            official_source_url=scholarship.official_source_url,
            last_verified_date=(
                scholarship.last_verified_date.isoformat()
                if scholarship.last_verified_date
                else None
            ),
        )
