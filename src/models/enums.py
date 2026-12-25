"""Shared domain enums used consistently across models, DB, engine, AI, and UI."""

from __future__ import annotations

from enum import Enum


class ProviderType(str, Enum):
    """Scholarship provider categories.

    Primary categories are Central Government, State Government, and Private.
    EDUCATIONAL_INSTITUTION is used only when an institution is the actual scholarship sponsor.
    """

    CENTRAL_GOVERNMENT = "CENTRAL_GOVERNMENT"
    STATE_GOVERNMENT = "STATE_GOVERNMENT"
    PRIVATE = "PRIVATE"
    EDUCATIONAL_INSTITUTION = "EDUCATIONAL_INSTITUTION"

    @property
    def label(self) -> str:
        return {
            ProviderType.CENTRAL_GOVERNMENT: "Central Government",
            ProviderType.STATE_GOVERNMENT: "State Government",
            ProviderType.PRIVATE: "Private",
            ProviderType.EDUCATIONAL_INSTITUTION: "Educational Institution (Sponsor)",
        }[self]


class CriterionOperator(str, Enum):
    """Supported deterministic eligibility comparison operators."""

    EQ = "eq"
    NEQ = "neq"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    IN = "in"
    NOT_IN = "not_in"
    RANGE = "range"
    BOOL = "bool"
    CONTAINS = "contains"


class CriterionValueType(str, Enum):
    """Type of expected value stored in an eligibility criterion."""

    NUMBER = "number"
    INTEGER = "integer"
    STRING = "string"
    BOOLEAN = "boolean"
    LIST = "list"
    RANGE = "range"


class CriterionStatus(str, Enum):
    """Evaluation status for a single eligibility criterion."""

    MET = "MET"
    NOT_MET = "NOT_MET"
    UNKNOWN = "UNKNOWN"


class OverallEligibilityStatus(str, Enum):
    """Overall preliminary eligibility status produced by Python EligibilityEngine."""

    LIKELY_ELIGIBLE = "LIKELY_ELIGIBLE"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    NEEDS_REVIEW = "NEEDS_REVIEW"

    @property
    def label(self) -> str:
        return {
            OverallEligibilityStatus.LIKELY_ELIGIBLE: "Likely Eligible",
            OverallEligibilityStatus.NOT_ELIGIBLE: "Not Eligible",
            OverallEligibilityStatus.NEEDS_REVIEW: "Needs Review",
        }[self]


class DocumentType(str, Enum):
    """Normalized supporting document types."""

    MARKSHEET = "marksheet"
    INCOME_CERTIFICATE = "income_certificate"
    ADMISSION_LETTER = "admission_letter"
    BONAFIDE_CERTIFICATE = "bonafide_certificate"
    DOMICILE_CERTIFICATE = "domicile_certificate"
    CASTE_CERTIFICATE = "caste_certificate"
    DISABILITY_CERTIFICATE = "disability_certificate"
    ID_PROOF = "id_proof"
    OTHER = "other"
    UNKNOWN = "unknown"

    @property
    def label(self) -> str:
        return {
            DocumentType.MARKSHEET: "Academic Marksheet",
            DocumentType.INCOME_CERTIFICATE: "Income Certificate",
            DocumentType.ADMISSION_LETTER: "Admission Letter",
            DocumentType.BONAFIDE_CERTIFICATE: "Bonafide Certificate",
            DocumentType.DOMICILE_CERTIFICATE: "Domicile Certificate",
            DocumentType.CASTE_CERTIFICATE: "Caste / Category Certificate",
            DocumentType.DISABILITY_CERTIFICATE: "Disability Certificate",
            DocumentType.ID_PROOF: "Identity Proof",
            DocumentType.OTHER: "Other Supporting Document",
            DocumentType.UNKNOWN: "Unidentified Document",
        }[self]


class ExtractionStatus(str, Enum):
    """PDF selectable-text extraction outcome."""

    EXTRACTED = "EXTRACTED"
    SCANNED_OR_EMPTY = "SCANNED_OR_EMPTY"
    CORRUPTED_OR_UNREADABLE = "CORRUPTED_OR_UNREADABLE"


class MissingDocStatus(str, Enum):
    """Per-requirement comparison status for missing document identification."""

    MATCHED = "MATCHED"
    MISSING = "MISSING"
    NEEDS_MANUAL_REVIEW = "NEEDS_MANUAL_REVIEW"


class StudentFieldName(str, Enum):
    """Canonical student attribute names referenced by scholarship criteria."""

    AGE = "age"
    DATE_OF_BIRTH = "date_of_birth"
    DOMICILE_STATE = "domicile_state"
    GENDER = "gender"
    CATEGORY = "category"
    MINORITY_STATUS = "minority_status"
    DISABILITY_STATUS = "disability_status"
    EDUCATION_LEVEL = "education_level"
    COURSE_STREAM = "course_stream"
    ACADEMIC_YEAR = "academic_year"
    MARKS_PERCENTAGE = "marks_percentage"
    CGPA = "cgpa"
    PREVIOUS_EXAM_PERCENTAGE = "previous_exam_percentage"
    INSTITUTION_TYPE = "institution_type"
    ANNUAL_FAMILY_INCOME = "annual_family_income"
    INCOME_CATEGORY = "income_category"
