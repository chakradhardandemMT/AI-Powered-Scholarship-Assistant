# System Architecture

**Project:** AI-Powered Scholarship Assistant  
**Version:** 1.0  
**Related Documents:** `BRD.md`, `FRD.md`, `DATABASE_DESIGN.md`, `TECH_STACK.md`

---

## 1. Architectural Principles

1. **Layered Separation:** Presentation, application services, deterministic business logic, validation, persistence, AI integration, document processing, and reporting live in dedicated layers.
2. **Deterministic Authority:** Python business logic (`EligibilityEngine`) is the sole authority for eligibility decisions. Ollama/Llama only explains, summarizes, assists extraction, and answers questions.
3. **Graceful AI Degradation:** Core workflows (browsing, filtering, details, eligibility checking, PDF text extraction, heuristic document checks, PDF report download) never depend on Ollama being online.
4. **Service Reuse:** React communicates with FastAPI, which adapts the existing Python services instead of duplicating business logic. `app.py` and `src/ui/` remain as a Streamlit backup.
5. **Privacy by Default:** Student accounts store email and Argon2 password hashes. Assessment inputs and document findings remain in API process memory only; PDF files are deleted after extraction and reports are generated in memory.

---

## 2. Logical Layers

```mermaid
flowchart TB
    subgraph UI["1. React + TypeScript Presentation Layer (frontend/)"]
        P1["Home / Explorer / Details"]
        P2["Eligibility Checker"]
        P3["Document Analyzer"]
        P4["AI Assistant"]
        P5["Assessment Report"]
    end

    subgraph SVC["2. Application / Service Layer (src/services/)"]
        S1["ScholarshipService"]
        S2["AssessmentService"]
        S3["DocumentService"]
        S4["AssistantService"]
    end

    subgraph BIZ["3. Business Logic Layer"]
        B1["EligibilityEngine"]
        B2["MissingDocumentMatcher"]
        B3["ContextBuilder"]
    end

    subgraph VAL["4. Validation Layer (src/models/)"]
        V1["Pydantic v2 Models & Schemas"]
    end

    subgraph DB["5. Database Layer (src/database/)"]
        D1["SQLite Connection & Schema"]
        D2["ScholarshipRepository"]
    end

    subgraph DOC["6. Document Processing Layer (src/documents/)"]
        DP1["FileValidator"]
        DP2["PDFTextExtractor (PyMuPDF)"]
        DP3["HeuristicDocumentAnalyzer"]
    end

    subgraph AI["7. AI Integration Layer (src/ai/)"]
        A1["OllamaClient (requests)"]
        A2["PromptTemplates"]
        A3["AIResponseParser"]
    end

    subgraph RPT["8. Report Generation Layer (src/reports/)"]
        R1["PDFReportGenerator (fpdf2)"]
    end

    UI --> API
    subgraph API["FastAPI Adapter (src/api/)"]
        AP1["REST routes, auth, request schemas"]
    end
    API --> SVC
    SVC --> BIZ
    SVC --> VAL
    SVC --> DOC
    SVC --> AI
    SVC --> RPT
    SVC --> DB
    BIZ --> VAL
    DOC --> VAL
    AI --> VAL
    DB --> VAL
    RPT --> VAL
```

---

## 3. Layer Responsibilities & Internal Service Interfaces

> *Note:* Because `BRD.md` §9 specifies internal Python services rather than an HTTP API server, the internal service contracts below serve as the module interface design (avoiding a separate redundant `API_SERVICE_DESIGN.md`).

### 3.1 Presentation and API Layers (`frontend/`, `src/api/`)
- React routes render the student workspace and call FastAPI using credentialed REST requests.
- FastAPI validates requests, enforces authenticated access, and adapts the existing services. It does not contain eligibility business rules.
- `app.py` and `src/ui/` remain available as the Streamlit backup.

### 3.2 Application / Service Layer (`src/services/`)
Coordinates domain operations, handles typed exceptions, and returns Pydantic models:

| Service | Key Methods | Dependencies |
|---|---|---|
| `ScholarshipService` | `list_scholarships(filters: ScholarshipFilter) -> list[ScholarshipSummary]`<br>`get_scholarship_detail(scholarship_id: str) -> ScholarshipDetail`<br>`get_filter_options() -> FilterOptions` | `ScholarshipRepository` |
| `AssessmentService` | `get_required_input_fields(scholarship: ScholarshipDetail) -> list[str]`<br>`evaluate(scholarship_id: str, raw_input: dict) -> EligibilityAssessment`<br>`explain_assessment(assessment: EligibilityAssessment) -> AIExplanationResponse` | `ScholarshipRepository`, `EligibilityEngine`, `OllamaClient` |
| `DocumentService` | `process_uploaded_pdf(file_name: str, data: bytes) -> DocumentAnalysisResult`<br>`compare_required_documents(scholarship_id: str, docs: list[DocumentAnalysisResult]) -> MissingDocumentSummary` | `FileValidator`, `PDFTextExtractor`, `HeuristicDocumentAnalyzer`, `OllamaClient` (optional), `MissingDocumentMatcher`, `ScholarshipRepository` |
| `AssistantService` | `ask_question(question: str, scholarship_id: str | None, assessment: EligibilityAssessment | None, docs: list[DocumentAnalysisResult] | None) -> AIAssistantResponse`<br>`check_ai_health() -> AIHealthStatus` | `ScholarshipRepository`, `ContextBuilder`, `OllamaClient` |
| `ReportService` | `generate_pdf_report(scholarship: ScholarshipDetail, student_input: StudentProfileInput, assessment: EligibilityAssessment, missing_docs: MissingDocumentSummary | None, doc_results: list[DocumentAnalysisResult], ai_explanation: AIExplanationResponse | None) -> bytes` | `PDFReportGenerator` |

### 3.3 Business Logic Layer
- **`EligibilityEngine` (`src/services/eligibility_engine.py`):**
  - Pure, side-effect-free Python evaluator.
  - Compares `StudentProfileInput` fields against each `EligibilityCriterion`.
  - Operators: `eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `in`, `not_in`, `range`, `bool`, `contains`.
  - Scale-safety: no invented CGPA↔Percentage conversion.
  - Precedence:
    1. Any mandatory `NOT_MET` → `NOT_ELIGIBLE`
    2. Else any mandatory `UNKNOWN` (or zero criteria defined) → `NEEDS_REVIEW`
    3. Else all mandatory `MET` → `LIKELY_ELIGIBLE`
- **`MissingDocumentMatcher` (`src/services/missing_doc_matcher.py`):**
  - Compares scholarship `RequiredDocument` entries against analyzed uploads.
  - Matches on `resolved_doc_type` (from extracted content or explicit student confirmation), **never** on filename alone.
  - Flags unreadable/scanned or unidentified files under `manual_review_docs` / `unidentified_docs`.
- **`ContextBuilder` (`src/ai/context_builder.py`):**
  - Deterministically selects relevant scholarship rows from SQLite (explicitly selected ID + keyword scoring over name, description, provider, level, state, course) and formats concise context blocks containing source URLs, verification dates, and synthetic flags.

### 3.4 Validation Layer (`src/models/`)
- Pydantic v2 models enforcing strict types, value ranges, enums, optional defaults, and normalized outputs across every layer.

### 3.5 Database Layer (`src/database/`)
- `connection.py`: Thread-safe/per-call SQLite connection factory enabling `PRAGMA foreign_keys = ON` and `sqlite3.Row`.
- `schema.py`: Idempotent DDL creation for normalized tables.
- `repository.py`: Parameterized SQL CRUD/query methods returning domain models.
- `seed.py`: Validates `data/seed_scholarships.json` via Pydantic and performs idempotent transactional seeding.

### 3.6 Document Processing Layer (`src/documents/`)
- `file_validator.py`: Validates `.pdf` extension, `%PDF-` signature, non-empty content, and `MAX_UPLOAD_SIZE_MB`.
- `pdf_extractor.py`: Writes bytes to a `tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")`, extracts text with PyMuPDF (`fitz`), detects scanned/empty/corrupted states, and always removes the temp file in `finally`.
- `heuristic_analyzer.py`: Regex/keyword-based document type classification and candidate value extraction (percentage, CGPA, annual income, academic year) from extracted text only.

### 3.7 AI Integration Layer (`src/ai/`)
- `ollama_client.py`: Thin HTTP wrapper using `requests` calling `GET /api/tags` (health check) and `POST /api/chat` (with `stream: false`, `format: "json"` where structured output is expected, configurable timeout).
- `prompts.py`: Carefully constrained system/user prompts prohibiting invented rules/sources and enforcing preliminary guidance framing.
- `response_parser.py`: Extracts JSON safely, validates against Pydantic models (`AIExplanationResponse`, `AIDocumentAnalysisResponse`, `AIAssistantResponse`), and maps failures to `AIServiceError` / `AIResponseValidationError`.
- **Fail-safe guarantee:** AI errors never raise unhandled exceptions into core non-AI workflows.

### 3.8 Report Generation Layer (`src/reports/`)
- `pdf_generator.py`: Uses `fpdf2` to render clean, structured PDF bytes directly in memory (`bytes(pdf.output())`) with clear headers, status badges, tables, official URLs, synthetic label (if applicable), and preliminary assessment disclaimer.

---

## 4. End-to-End Data Flow

```mermaid
sequenceDiagram
    actor Student
    participant UI as React UI
    participant API as FastAPI API
    participant SVC as Services
    participant PY as EligibilityEngine
    participant DOC as PyMuPDF Pipeline
    participant DB as SQLite3
    participant AI as Ollama (Llama)
    participant PDF as PDFReportGenerator

    Student->>UI: Search / select scholarship
    UI->>API: GET scholarships / details
    API->>SVC: list_scholarships / get_detail
    SVC->>DB: Parameterized SQL SELECT
    DB-->>API: Scholarship models
    API-->>UI: Scholarship models

    Student->>UI: Submit eligibility form
    UI->>API: POST eligibility/assess
    API->>SVC: evaluate(id, raw_input)
    SVC->>DB: Fetch criteria
    SVC->>PY: Validate (Pydantic) + Evaluate rules
    PY-->>API: EligibilityAssessment (authoritative)
    API-->>UI: EligibilityAssessment

    opt Upload PDF
        Student->>UI: Upload PDF bytes
        UI->>API: POST documents/upload
    API->>SVC: process_uploaded_pdf()
        SVC->>DOC: Validate -> Temp file -> Extract -> Delete temp
        DOC-->>SVC: Extracted text & heuristics
        opt Ollama online
            SVC->>AI: Assist analysis (JSON + Pydantic)
            AI-->>SVC: Unverified extracted summary
        end
        SVC-->>API: DocumentAnalysisResult + MissingDocumentSummary
        API-->>UI: Analysis results
    end

    opt Ask AI or Explain Result
        Student->>UI: Question / Explain button
        UI->>API: POST assistant/ask or eligibility/explain
    API->>SVC: ask_question / explain_assessment
        SVC->>AI: Grounded context + locked Python result
        AI-->>UI: Validated explanation/answer (or fallback notice)
    end

    Student->>UI: Download PDF report
    UI->>API: GET report/download
    API->>SVC: generate_pdf_report()
    SVC->>PDF: Render in-memory bytes
    PDF-->>Student: Preliminary Assessment PDF download
```

---

## 5. Configuration & Error Handling Strategy

- **Configuration (`src/config/settings.py`):** Loads `.env` via `python-dotenv` with safe defaults (`APP_ENV`, `DATABASE_PATH`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SECONDS`, `MAX_UPLOAD_SIZE_MB`, `MIN_EXTRACTED_TEXT_CHARS`, `LOG_LEVEL`).
- **Exception Hierarchy (`src/utils/exceptions.py`):** `AppError` base class with `DatabaseError`, `NotFoundError`, `ValidationError`, `DocumentValidationError`, `DocumentExtractionError`, `AIServiceUnavailableError`, `AIResponseError`, `ReportGenerationError`.
- **Logging (`src/utils/logger.py`):** Structured standard-library logging to console; never logs full personal document contents or sensitive student PII.
