"""FastAPI contract tests using temporary SQLite and offline Ollama stubs."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api import main as api_main
from src.api.runtime import ApiServices, WorkflowStore
from src.config.settings import Settings
from src.database.repository import ScholarshipRepository
from src.database.schema import initialize_database
from src.database.seed import seed_database
from src.services.assessment_service import AssessmentService
from src.services.assistant_service import AssistantService
from src.services.document_service import DocumentService
from src.services.report_service import ReportService
from src.services.scholarship_service import ScholarshipService
from src.utils.exceptions import AIServiceUnavailableError
from src.models.ai import AIHealthStatus
from tests.conftest import make_pdf_bytes


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_path = tmp_path / "scholarships.db"
    seed_path = Path(__file__).parents[1] / "data" / "seed_scholarships.json"
    initialize_database(db_path)
    seed_database(db_path, seed_path)
    settings = Settings("test", db_path, seed_path, "http://127.0.0.1:11434", "unused", 1, 10, 20, "WARNING")
    repository = ScholarshipRepository(db_path)

    class OfflineOllama:
        def chat_json(self, *args: object, **kwargs: object) -> str:
            raise AIServiceUnavailableError("Ollama is offline in API tests.")

        def check_health(self) -> AIHealthStatus:
            return AIHealthStatus(
                available=False,
                base_url="http://127.0.0.1:11434",
                model="unused",
                model_installed=False,
                message="Ollama is offline in API tests.",
            )

    ollama = OfflineOllama()
    services = ApiServices(
        settings=settings,
        scholarships=ScholarshipService(repository),
        assessments=AssessmentService(repository, ollama_client=ollama),
        documents=DocumentService(repository, ollama_client=None, max_upload_size_mb=10),
        assistant=AssistantService(repository, ollama_client=ollama),
        reports=ReportService(),
        workflows=WorkflowStore(),
    )
    monkeypatch.setattr(api_main, "build_services", lambda: services)
    with TestClient(api_main.app) as test_client:
        yield test_client


def test_protected_routes_require_authentication(client: TestClient) -> None:
    response = client.get("/api/scholarships")
    assert response.status_code == 401


def test_registration_login_and_scholarship_search(client: TestClient) -> None:
    registered = client.post("/api/auth/register", json={"email": "student@example.com", "password": "secure-pass-123"})
    assert registered.status_code == 201
    assert registered.json()["role"] == "Student"
    assert "scholarship_session" in client.cookies

    search = client.get("/api/scholarships", params={"query": "rural community", "active_only": "true"})
    assert search.status_code == 200
    assert len(search.json()) == 1
    assert search.json()[0]["is_synthetic"] is True
    assert "SAMPLE" in search.json()[0]["name"]

    client.post("/api/auth/logout")
    assert client.get("/api/scholarships").status_code == 401
    login = client.post("/api/auth/login", json={"email": "student@example.com", "password": "secure-pass-123"})
    assert login.status_code == 200


def test_registration_duplicate_and_bad_login(client: TestClient) -> None:
    payload = {"email": "student@example.com", "password": "secure-pass-123"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/register", json=payload).status_code == 409
    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={**payload, "password": "incorrect-pass"}).status_code == 401


def test_eligibility_assessment_and_report_use_python_result(client: TestClient) -> None:
    client.post("/api/auth/register", json={"email": "assess@example.com", "password": "secure-pass-123"})
    result = client.post("/api/eligibility/assess", json={
        "scholarship_id": "SYN-CENT-001",
        "student": {"education_level": "Undergraduate", "marks_percentage": 75,
                    "annual_family_income": 100000, "age": 19},
    })
    assert result.status_code == 200
    assert result.json()["overall_status"] == "LIKELY_ELIGIBLE"
    report = client.get("/api/report/download")
    assert report.status_code == 200
    assert report.headers["content-type"] == "application/pdf"


def test_document_upload_rejects_non_pdf_content(client: TestClient) -> None:
    client.post("/api/auth/register", json={"email": "docs@example.com", "password": "secure-pass-123"})
    result = client.post("/api/documents/upload?scholarship_id=SYN-CENT-001",
                         files=[("files", ("document.pdf", b"not a pdf", "application/pdf"))])
    assert result.status_code == 400


def test_scholarship_filters_options_and_detail(client: TestClient) -> None:
    client.post("/api/auth/register", json={"email": "filters@example.com", "password": "secure-pass-123"})
    options = client.get("/api/scholarships/options")
    assert options.status_code == 200
    data = options.json()
    assert "CENTRAL_GOVERNMENT" in data["provider_types"]
    assert "STATE_GOVERNMENT" in data["provider_types"]
    assert "PRIVATE" in data["provider_types"]

    filtered = client.get("/api/scholarships", params={
        "provider_type": "STATE_GOVERNMENT",
        "state": "Karnataka",
        "education_level": "Postgraduate",
        "active_only": "true",
    })
    assert filtered.status_code == 200
    ids = [item["scholarship_id"] for item in filtered.json()]
    assert "SYN-STAT-002" in ids
    assert all(item["is_synthetic"] is True for item in filtered.json())

    all_records = client.get("/api/scholarships", params={"active_only": "false"})
    active_records = client.get("/api/scholarships", params={"active_only": "true"})
    assert len(all_records.json()) == 13
    assert len(active_records.json()) < len(all_records.json())

    detail = client.get("/api/scholarships/SYN-CENT-001")
    assert detail.status_code == 200
    assert detail.json()["is_synthetic"] is True
    assert client.get("/api/scholarships/NO-SUCH-ID").status_code == 404


def test_eligibility_statuses_and_offline_ai_graceful_errors(client: TestClient) -> None:
    client.post("/api/auth/register", json={"email": "status@example.com", "password": "secure-pass-123"})
    # Missing mandatory -> NEEDS_REVIEW
    review = client.post("/api/eligibility/assess", json={"scholarship_id": "SYN-CENT-001", "student": {}})
    assert review.status_code == 200
    assert review.json()["overall_status"] == "NEEDS_REVIEW"

    # Failed mandatory -> NOT_ELIGIBLE
    failed = client.post("/api/eligibility/assess", json={
        "scholarship_id": "SYN-CENT-001",
        "student": {"education_level": "Undergraduate", "marks_percentage": 40,
                    "annual_family_income": 100000, "age": 19},
    })
    assert failed.status_code == 200
    assert failed.json()["overall_status"] == "NOT_ELIGIBLE"

    # Offline AI explanation returns 503 cleanly
    explain = client.post("/api/eligibility/explain")
    assert explain.status_code == 503
    assert "offline" in explain.json()["detail"].lower()

    # Assistant health & ask return clean offline responses
    health = client.get("/api/assistant/health")
    assert health.status_code == 200
    assert health.json()["available"] is False
    ask = client.post("/api/assistant/ask", json={"question": "What documents are needed?"})
    assert ask.status_code == 503


def test_document_upload_content_check_confirm_and_oversized(client: TestClient) -> None:
    client.post("/api/auth/register", json={"email": "pdf@example.com", "password": "secure-pass-123"})
    # Oversized > 10 MB -> 413
    too_big = b"%PDF-1.4" + b"0" * (10 * 1024 * 1024)
    oversized = client.post("/api/documents/upload?scholarship_id=SYN-CENT-001",
                            files=[("files", ("big.pdf", too_big, "application/pdf"))])
    assert oversized.status_code == 413

    # Spoofed filename with unrelated text is NOT auto-matched
    spoof_pdf = make_pdf_bytes("Random unrelated essay about gardening and weather patterns.")
    uploaded = client.post("/api/documents/upload?scholarship_id=SYN-CENT-001",
                           files=[("files", ("income_certificate.pdf", spoof_pdf, "application/pdf"))])
    assert uploaded.status_code == 200
    payload = uploaded.json()
    assert payload["documents"][0]["detected_doc_type"] == "unknown"
    assert "Annual Family Income Certificate" in payload["missing_documents"]["missing_mandatory_docs"]

    # Explicit confirmation after student review updates missing documents
    confirmed = client.post("/api/documents/confirm", json={
        "file_name": "income_certificate.pdf",
        "document_type": "income_certificate",
    })
    assert confirmed.status_code == 200
    assert "Annual Family Income Certificate" in confirmed.json()["identified_docs"]


def test_logout_succeeds_without_active_session(client: TestClient) -> None:
    res = client.post("/api/auth/logout")
    assert res.status_code == 200
    assert res.json()["status"] == "logged_out"
