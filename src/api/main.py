"""FastAPI endpoints adapting the existing scholarship assistant services."""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from io import BytesIO

from src.api.auth import (
    authenticate_user, clear_session_cookie, create_user, current_user,
    initialize_auth_database, issue_token, optional_current_user, set_session_cookie,
)
from src.api.runtime import ApiServices, build_services
from src.api.schemas import AssistantRequest, ConfirmDocumentRequest, Credentials, EligibilityRequest
from src.models.enums import DocumentType, ProviderType
from src.models.scholarship import ScholarshipFilter
from src.utils.exceptions import (
    AIResponseError, AIServiceUnavailableError, AppError, DatabaseError,
    InputValidationError, NotFoundError,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    services = build_services()
    initialize_auth_database(services.settings.database_path)
    app.state.services = services
    yield


app = FastAPI(title="AI-Powered Scholarship Assistant API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:5174", "http://127.0.0.1:5174",
    ],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$",
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)


def services(request: Request) -> ApiServices:
    return request.app.state.services


def require_user(request: Request) -> dict[str, object]:
    return current_user(request)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> Response:
    status_code = status.HTTP_400_BAD_REQUEST
    if isinstance(exc, NotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, InputValidationError):
        status_code = 422
    elif isinstance(exc, AIServiceUnavailableError):
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif isinstance(exc, AIResponseError):
        status_code = status.HTTP_502_BAD_GATEWAY
    elif isinstance(exc, DatabaseError):
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    payload = {"detail": exc.user_message}
    if getattr(exc, "field_errors", None):
        payload["field_errors"] = exc.field_errors
    return Response(
        content=json.dumps(payload), status_code=status_code,
        media_type="application/json",
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register(data: Credentials, response: Response, request: Request) -> dict[str, str]:
    svc = services(request)
    create_user(svc.settings.database_path, data.email, data.password)
    user = authenticate_user(svc.settings.database_path, data.email, data.password)
    assert user is not None
    token, _ = issue_token(user)
    set_session_cookie(response, token)
    return {"email": data.email, "role": "Student"}


@app.post("/api/auth/login")
def login(data: Credentials, response: Response, request: Request) -> dict[str, str]:
    svc = services(request)
    user = authenticate_user(svc.settings.database_path, data.email, data.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email or password is incorrect.")
    token, _ = issue_token(user)
    set_session_cookie(response, token)
    return {"email": str(user["email"]), "role": "Student"}


@app.get("/api/auth/me")
def me(request: Request) -> dict[str, str]:
    user = require_user(request)
    return {"email": str(user["email"]), "role": "Student"}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response) -> dict[str, str]:
    user = optional_current_user(request)
    if user is not None:
        services(request).workflows.clear(str(user["session_id"]))
    clear_session_cookie(response)
    return {"status": "logged_out"}


@app.get("/api/scholarships")
def list_scholarships(
    request: Request,
    query: str | None = None,
    provider_type: ProviderType | None = None,
    education_level: str | None = None,
    state: str | None = None,
    course_stream: str | None = None,
    category: str | None = None,
    active_only: bool = True,
) -> list[dict[str, object]]:
    require_user(request)
    filters = ScholarshipFilter(query=query, provider_type=provider_type, education_level=education_level,
                                state=state, course_stream=course_stream, category=category, active_only=active_only)
    return [item.model_dump(mode="json") for item in services(request).scholarships.list_scholarships(filters)]


@app.get("/api/scholarships/options")
def scholarship_options(request: Request) -> dict[str, object]:
    require_user(request)
    return services(request).scholarships.get_filter_options().model_dump(mode="json")


@app.get("/api/scholarships/{scholarship_id}")
def scholarship_detail(scholarship_id: str, request: Request) -> dict[str, object]:
    require_user(request)
    return services(request).scholarships.get_scholarship_detail(scholarship_id).model_dump(mode="json")


@app.post("/api/eligibility/assess")
def assess(data: EligibilityRequest, request: Request) -> dict[str, object]:
    user = require_user(request)
    svc = services(request)
    scholarship, student, result = svc.assessments.evaluate_eligibility(data.scholarship_id, data.student)
    state = svc.workflows.get(str(user["session_id"]))
    state.select_scholarship(data.scholarship_id)
    state.student, state.assessment = student, result
    return result.model_dump(mode="json")


@app.post("/api/eligibility/explain")
def explain_assessment(request: Request) -> dict[str, object]:
    user = require_user(request)
    state = services(request).workflows.get(str(user["session_id"]))
    if state.assessment is None:
        raise HTTPException(status_code=409, detail="Complete an eligibility assessment first.")
    response = services(request).assessments.explain_assessment(state.assessment)
    state.ai_explanation = response
    return response.model_dump(mode="json")


@app.post("/api/documents/upload")
async def upload_documents(request: Request, scholarship_id: str, files: list[UploadFile]) -> dict[str, object]:
    user = require_user(request)
    svc = services(request)
    svc.scholarships.get_scholarship_detail(scholarship_id)
    state = svc.workflows.get(str(user["session_id"]))
    state.select_scholarship(scholarship_id)
    results = []
    for upload in files:
        if not upload.filename:
            raise HTTPException(status_code=400, detail="Every uploaded PDF needs a filename.")
        contents = await upload.read(svc.settings.max_upload_size_bytes + 1)
        if len(contents) > svc.settings.max_upload_size_bytes:
            raise HTTPException(status_code=413, detail=f"Each PDF must be at most {svc.settings.max_upload_size_mb} MB.")
        result = svc.documents.process_uploaded_pdf(upload.filename, contents)
        state.documents = [doc for doc in state.documents if doc.file_name != result.file_name]
        state.documents.append(result)
        results.append(result)
    state.missing_docs = svc.documents.compare_required_documents(scholarship_id, state.documents)
    return {"documents": [item.model_dump(mode="json") for item in state.documents],
            "missing_documents": state.missing_docs.model_dump(mode="json")}


@app.post("/api/documents/confirm")
def confirm_document(data: ConfirmDocumentRequest, request: Request) -> dict[str, object]:
    user = require_user(request)
    state = services(request).workflows.get(str(user["session_id"]))
    matches = [item for item in state.documents if item.file_name == data.file_name]
    if not matches:
        raise HTTPException(status_code=404, detail="Upload the document before confirming its type.")
    try:
        document_type = DocumentType(data.document_type)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Choose a supported document type.") from exc
    if document_type == DocumentType.UNKNOWN:
        raise HTTPException(status_code=422, detail="Choose a document type other than unknown.")
    matches[-1].student_confirmed_doc_type = document_type
    if state.scholarship_id is None:
        raise HTTPException(status_code=409, detail="Select a scholarship before comparing documents.")
    state.missing_docs = services(request).documents.compare_required_documents(state.scholarship_id, state.documents)
    return state.missing_docs.model_dump(mode="json")


@app.post("/api/assistant/ask")
def ask_assistant(data: AssistantRequest, request: Request) -> dict[str, object]:
    user = require_user(request)
    state = services(request).workflows.get(str(user["session_id"]))
    scholarship_id = data.scholarship_id or state.scholarship_id
    answer = services(request).assistant.ask_question(data.question, scholarship_id,
                                                       state.assessment, state.documents)
    return answer.model_dump(mode="json")


@app.get("/api/assistant/health")
def assistant_health(request: Request) -> dict[str, object]:
    require_user(request)
    return services(request).assistant.check_health().model_dump(mode="json")


@app.get("/api/report/download")
def download_report(request: Request) -> StreamingResponse:
    user = require_user(request)
    svc = services(request)
    state = svc.workflows.get(str(user["session_id"]))
    if state.assessment is None or state.student is None or state.scholarship_id is None:
        raise HTTPException(status_code=409, detail="Complete an eligibility assessment before downloading a report.")
    scholarship = svc.scholarships.get_scholarship_detail(state.scholarship_id)
    pdf_bytes = svc.reports.generate_pdf_report(scholarship, state.student, state.assessment,
                                                state.missing_docs, state.documents, state.ai_explanation)
    return StreamingResponse(BytesIO(pdf_bytes), media_type="application/pdf",
                             headers={"Content-Disposition": 'attachment; filename="scholarship-assessment.pdf"'})
