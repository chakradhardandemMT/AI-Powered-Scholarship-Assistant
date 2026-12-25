"""Shared API service wiring and ephemeral per-login workflow state."""

from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from time import monotonic

from src.ai.ollama_client import OllamaClient
from src.config.settings import Settings, get_settings
from src.database.repository import ScholarshipRepository
from src.database.seed import ensure_database_ready
from src.models.ai import AIExplanationResponse
from src.models.document import DocumentAnalysisResult, MissingDocumentSummary
from src.models.eligibility import EligibilityAssessment
from src.models.student import StudentProfileInput
from src.services.assessment_service import AssessmentService
from src.services.assistant_service import AssistantService
from src.services.document_service import DocumentService
from src.services.report_service import ReportService
from src.services.scholarship_service import ScholarshipService


@dataclass
class UserWorkflow:
    scholarship_id: str | None = None
    student: StudentProfileInput | None = None
    assessment: EligibilityAssessment | None = None
    documents: list[DocumentAnalysisResult] = field(default_factory=list)
    missing_docs: MissingDocumentSummary | None = None
    ai_explanation: AIExplanationResponse | None = None
    touched_at: float = field(default_factory=monotonic)

    def select_scholarship(self, scholarship_id: str) -> None:
        if self.scholarship_id != scholarship_id:
            self.student = None
            self.assessment = None
            self.documents.clear()
            self.missing_docs = None
            self.ai_explanation = None
            self.scholarship_id = scholarship_id


class WorkflowStore:
    """Session-only data; intentionally not written to disk or SQLite."""

    def __init__(self) -> None:
        self._items: dict[str, UserWorkflow] = {}
        self._lock = RLock()

    def get(self, session_id: str) -> UserWorkflow:
        with self._lock:
            cutoff = monotonic() - 12 * 60 * 60
            self._items = {key: val for key, val in self._items.items() if val.touched_at >= cutoff}
            state = self._items.setdefault(session_id, UserWorkflow())
            state.touched_at = monotonic()
            return state

    def clear(self, session_id: str) -> None:
        with self._lock:
            self._items.pop(session_id, None)


@dataclass(frozen=True)
class ApiServices:
    settings: Settings
    scholarships: ScholarshipService
    assessments: AssessmentService
    documents: DocumentService
    assistant: AssistantService
    reports: ReportService
    workflows: WorkflowStore


def build_services() -> ApiServices:
    settings = get_settings()
    ensure_database_ready(settings.database_path, settings.seed_data_path)
    repository = ScholarshipRepository(settings.database_path)
    ollama = OllamaClient(settings.ollama_base_url, settings.ollama_model, settings.ollama_timeout_seconds)
    return ApiServices(
        settings=settings,
        scholarships=ScholarshipService(repository),
        assessments=AssessmentService(repository, ollama_client=ollama),
        documents=DocumentService(repository, ollama_client=ollama,
                                  max_upload_size_mb=settings.max_upload_size_mb,
                                  min_text_chars=settings.min_extracted_text_chars),
        assistant=AssistantService(repository, ollama_client=ollama),
        reports=ReportService(),
        workflows=WorkflowStore(),
    )
