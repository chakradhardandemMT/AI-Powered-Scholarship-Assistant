"""Application service orchestrating validation, deterministic eligibility, and AI explanations."""

from __future__ import annotations

from pydantic import ValidationError

from src.ai.ollama_client import OllamaClient
from src.ai.prompts import EXPLANATION_SYSTEM_PROMPT, build_explanation_user_prompt
from src.ai.response_parser import parse_explanation_response
from src.database.repository import ScholarshipRepository
from src.models.ai import AIExplanationResponse
from src.models.eligibility import EligibilityAssessment
from src.models.enums import StudentFieldName
from src.models.scholarship import ScholarshipDetail
from src.models.student import StudentProfileInput
from src.services.eligibility_engine import EligibilityEngine
from src.utils.exceptions import InputValidationError


class AssessmentService:
    """Connects scholarship criteria, Pydantic validation, EligibilityEngine, and optional AI explanation."""

    def __init__(
        self,
        repository: ScholarshipRepository,
        engine: EligibilityEngine | None = None,
        ollama_client: OllamaClient | None = None,
    ) -> None:
        self.repository = repository
        self.engine = engine or EligibilityEngine()
        self.ollama_client = ollama_client

    def get_required_input_fields(self, scholarship: ScholarshipDetail) -> list[StudentFieldName]:
        return self.engine.get_required_fields(scholarship)

    def validate_student_input(self, raw_input: dict) -> StudentProfileInput:
        try:
            return StudentProfileInput.model_validate(raw_input)
        except ValidationError as exc:
            field_errors = []
            for err in exc.errors():
                loc = ".".join(str(p) for p in err.get("loc", [])) or "input"
                field_errors.append(f"{loc}: {err.get('msg', 'invalid value')}")
            raise InputValidationError(
                user_message="Please fix the highlighted input errors and try again.",
                field_errors=field_errors,
                detail=str(exc),
            ) from exc

    def evaluate_eligibility(
        self,
        scholarship_id: str,
        raw_input: dict | StudentProfileInput,
    ) -> tuple[ScholarshipDetail, StudentProfileInput, EligibilityAssessment]:
        scholarship = self.repository.get_scholarship_detail(scholarship_id)
        if isinstance(raw_input, StudentProfileInput):
            student = raw_input
        else:
            student = self.validate_student_input(raw_input)
        assessment = self.engine.evaluate(scholarship, student)
        return scholarship, student, assessment

    def explain_assessment(self, assessment: EligibilityAssessment) -> AIExplanationResponse:
        """Ask Ollama for a plain-language explanation without ever mutating assessment."""
        if self.ollama_client is None:
            raise InputValidationError("AI explanation client is not configured.")
        raw_response = self.ollama_client.chat_json(
            system_prompt=EXPLANATION_SYSTEM_PROMPT,
            user_prompt=build_explanation_user_prompt(assessment),
        )
        return parse_explanation_response(raw_response)
