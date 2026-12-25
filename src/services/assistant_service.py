"""Application service for grounded AI scholarship Q&A."""

from __future__ import annotations

from src.ai.context_builder import ContextBuilder
from src.ai.ollama_client import OllamaClient
from src.ai.prompts import QA_SYSTEM_PROMPT, build_qa_user_prompt
from src.ai.response_parser import parse_assistant_response
from src.database.repository import ScholarshipRepository
from src.models.ai import AIAssistantResponse, AIHealthStatus
from src.models.document import DocumentAnalysisResult
from src.models.eligibility import EligibilityAssessment
from src.utils.exceptions import InputValidationError


class AssistantService:
    """Answers student scholarship questions grounded in SQLite records and session context."""

    def __init__(
        self,
        repository: ScholarshipRepository,
        ollama_client: OllamaClient,
        context_builder: ContextBuilder | None = None,
    ) -> None:
        self.repository = repository
        self.ollama_client = ollama_client
        self.context_builder = context_builder or ContextBuilder(repository)

    def check_health(self) -> AIHealthStatus:
        return self.ollama_client.check_health()

    def ask_question(
        self,
        question: str,
        selected_scholarship_id: str | None = None,
        assessment: EligibilityAssessment | None = None,
        documents: list[DocumentAnalysisResult] | None = None,
    ) -> AIAssistantResponse:
        cleaned = (question or "").strip()
        if len(cleaned) < 3:
            raise InputValidationError(
                user_message="Please enter a scholarship question (at least 3 characters)."
            )

        context, fallback_sources = self.context_builder.build_qa_context(
            question=cleaned,
            selected_scholarship_id=selected_scholarship_id,
            assessment=assessment,
            documents=documents,
        )
        raw_response = self.ollama_client.chat_json(
            system_prompt=QA_SYSTEM_PROMPT,
            user_prompt=build_qa_user_prompt(cleaned, context),
        )
        parsed = parse_assistant_response(raw_response)
        if not parsed.sources and fallback_sources:
            parsed = parsed.model_copy(update={"sources": fallback_sources})
        return parsed
