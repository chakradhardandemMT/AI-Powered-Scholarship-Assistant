"""Pydantic v2 validation model for ephemeral student-provided eligibility inputs."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator

INDIAN_STATES_AND_UTS = (
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
    "Andaman and Nicobar Islands",
    "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi",
    "Jammu and Kashmir",
    "Ladakh",
    "Lakshadweep",
    "Puducherry",
)

EDUCATION_LEVEL_OPTIONS = (
    "Class 10 / Secondary",
    "Class 11-12 / Higher Secondary",
    "Diploma",
    "Undergraduate",
    "Postgraduate",
    "PhD / Doctoral",
)

GENDER_OPTIONS = ("Female", "Male", "Other / Non-Binary")
CATEGORY_OPTIONS = ("General", "EWS", "OBC", "SC", "ST", "Other")
INSTITUTION_TYPE_OPTIONS = ("Government", "Government-Aided", "Private", "Deemed / Autonomous")
INCOME_CATEGORY_OPTIONS = ("BPL", "EWS", "Low Income", "Middle Income", "Other")


class StudentProfileInput(BaseModel):
    """Ephemeral student inputs for eligibility checking (never persisted to SQLite)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    # Personal & demographic
    age: int | None = Field(default=None, ge=0, le=120)
    date_of_birth: date | None = None
    domicile_state: str | None = Field(default=None, max_length=100)
    gender: str | None = Field(default=None, max_length=40)
    category: str | None = Field(default=None, max_length=40)
    minority_status: bool | None = None
    disability_status: bool | None = None

    # Academic
    education_level: str | None = Field(default=None, max_length=80)
    course_stream: str | None = Field(default=None, max_length=120)
    academic_year: int | None = Field(default=None, ge=1, le=10)
    marks_percentage: float | None = Field(default=None, ge=0.0, le=100.0)
    cgpa: float | None = Field(default=None, ge=0.0, le=10.0)
    previous_exam_percentage: float | None = Field(default=None, ge=0.0, le=100.0)
    institution_type: str | None = Field(default=None, max_length=80)

    # Financial
    annual_family_income: float | None = Field(default=None, ge=0.0, le=1_000_000_000.0)
    income_category: str | None = Field(default=None, max_length=60)

    @field_validator(
        "domicile_state",
        "gender",
        "category",
        "education_level",
        "course_stream",
        "institution_type",
        "income_category",
        mode="before",
    )
    @classmethod
    def blank_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("date_of_birth")
    @classmethod
    def dob_not_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("Date of birth cannot be in the future.")
        return value

    def resolved_age(self, reference_date: date | None = None) -> int | None:
        """Return explicit age, or derive exact completed years from date_of_birth."""
        if self.age is not None:
            return self.age
        if self.date_of_birth is None:
            return None
        ref = reference_date or date.today()
        years = ref.year - self.date_of_birth.year
        if (ref.month, ref.day) < (self.date_of_birth.month, self.date_of_birth.day):
            years -= 1
        return years
