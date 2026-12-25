# Functional Requirements Document (FRD)

**Project:** AI-Powered Scholarship Assistant  
**Version:** 1.0  
**Source of Truth:** `BRD.md` (Version 1.0)  
**Target Geography:** India  
**Status:** Draft for Requirements & Architecture Review Checkpoint

---

## 1. Purpose and Scope

This document translates the Business Requirements Document (`BRD.md`) into unique, testable Functional Requirements (`FR-xxx`) and Non-Functional Requirements (`NFR-xxx`). Every requirement maps back to its source Business Requirement (`BR-xx`) and Acceptance Criterion (`AC-xx`).

Out-of-scope items from `BRD.md` §5.2 (student login/registration, permanent student profiles, admin dashboards, provider portals, direct application submission, payments, official certificate verification, cloud AI, permanent personal document storage, LangChain/ChromaDB/FastAPI) are excluded.

---

## 2. Functional Requirements

### 2.1 Home Page & Navigation (`BR-01`)

| FR ID | Source | Requirement | Priority | Acceptance Ref |
|---|---|---|---|---|
| `FR-001` | BR-01 | The system shall display a home page describing the project purpose, available features, supported scholarship categories (Central Government, State Government, Private, Educational Institutions), and how students can use the application. | Must | AC-01, AC-10 |
| `FR-002` | BR-01, BR-12 | The home page shall prominently display a preliminary assessment disclaimer stating that the app does not make official approval or rejection decisions and directs students to official sources. | Must | AC-02 |
| `FR-003` | BR-01 | The application shall provide persistent navigation across Home, Scholarship Explorer, Eligibility Checker, Document Analyzer, AI Assistant, and Assessment Report without requiring login or registration. | Must | AC-10 |

### 2.2 Scholarship Explorer, Search & Details (`BR-02`, `BR-03`, `BR-04`)

| FR ID | Source | Requirement | Priority | Acceptance Ref |
|---|---|---|---|---|
| `FR-010` | BR-02 | The system shall retrieve and list scholarships stored in SQLite across the three primary provider categories (**Central Government**, **State Government**, and **Private**), including **Educational Institutions** only when they are actual scholarship sponsors. | Must | AC-01 |
| `FR-011` | BR-02 | Each displayed scholarship record shall present available fields: scholarship ID, name, provider name, provider type, description, education level, eligible states/geographical coverage, course/stream, amount/benefits, start date, closing date, eligibility summary, required documents, official source URL, application URL, last verified date, active/inactive status, and synthetic-sample flag. | Must | AC-01, AC-02 |
| `FR-012` | BR-02 | Unavailable optional fields shall be displayed explicitly as `Not specified` (never invented or guessed). | Must | AC-02 |
| `FR-013` | BR-02 | Synthetic development records shall be visually badged as `[SAMPLE / SYNTHETIC]` and clearly separated from verified real data claims. | Must | AC-02 |
| `FR-014` | BR-03 | Students shall be able to search scholarships by name (case-insensitive substring) and combine filters for provider type, education level, state (matching specific state or Pan-India/`ALL`), course/stream, target category, and active status. | Must | AC-01 |
| `FR-015` | BR-03 | Search and filter operations shall execute directly against SQLite without invoking Ollama/LLM. | Must | AC-11 |
| `FR-016` | BR-04 | Selecting a scholarship shall display its complete detail view including description, provider info, structured eligibility criteria, financial benefits, required documents, application dates, official website link, application link, and last verified date. | Must | AC-02 |
| `FR-017` | BR-04 | The system shall provide clickable external links for official source and application URLs when valid URLs are available, and clearly note when a link is unavailable or synthetic. | Must | AC-02 |
| `FR-018` | BR-04 | Students shall be able to navigate directly from a scholarship detail view to the Eligibility Checker, Document Analyzer, or AI Assistant with that scholarship pre-selected in session state. | Should | AC-02, AC-03 |

### 2.3 Student Information Collection & Validation (`BR-05`)

| FR ID | Source | Requirement | Priority | Acceptance Ref |
|---|---|---|---|---|
| `FR-020` | BR-05 | The Eligibility Checker shall dynamically render only the input fields required by the selected scholarship's configured eligibility criteria (no irrelevant sensitive fields). | Must | AC-03 |
| `FR-021` | BR-05 | Supported student attributes shall cover: **Personal/Demographic** (age, date of birth, state of domicile, gender, category, minority status, disability status), **Academic** (current education level, course/stream, academic year, marks percentage, CGPA, previous exam result, institution type), and **Financial** (annual family income in INR, income category). | Must | AC-03 |
| `FR-022` | BR-05 | All inputs shall allow leaving fields blank ("Prefer not to say / Unknown") so students can evaluate partial information without being forced to guess; blank mandatory inputs are evaluated as `UNKNOWN`. | Must | AC-03, AC-04 |
| `FR-023` | BR-05, BR-13 | Provided non-empty values shall be validated using Pydantic v2 models (types, numeric ranges such as percentage `0–100`, CGPA `0–10`, age `0–120`, income `>= 0`, valid enum options, valid ISO dates). Invalid entries shall show clear, actionable messages without crashing. | Must | AC-03 |
| `FR-024` | BR-05 | Student-entered data shall reside only in ephemeral Streamlit session state and shall not be permanently persisted to SQLite. | Must | AC-10, AC-12 |

### 2.4 Deterministic Eligibility Engine (`BR-06`)

| FR ID | Source | Requirement | Priority | Acceptance Ref |
|---|---|---|---|---|
| `FR-030` | BR-06 | Eligibility evaluation shall be executed strictly by deterministic Python business logic (`src/services/eligibility_engine.py`), independent of Ollama/LLM. | Must | AC-03, AC-04, AC-11 |
| `FR-031` | BR-06 | Each scholarship criterion shall be evaluated against validated student input using explicit operators (`eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `in`, `not_in`, `range`, `bool`, `contains`) and assigned status `MET`, `NOT_MET`, or `UNKNOWN`. | Must | AC-04 |
| `FR-032` | BR-06 | Missing/unprovided student values or mismatched scales (e.g., CGPA provided when criterion requires percentage, with no official conversion rule) shall always evaluate to `UNKNOWN` with an explanatory reason—never `MET` and never converted via invented formulas. | Must | AC-04 |
| `FR-033` | BR-06 | Boundary values (e.g., exact minimum percentage, exact maximum income, exact age limits) shall be evaluated inclusively or exclusively exactly as configured by the criterion operator. | Must | AC-04 |
| `FR-034` | BR-06 | Overall preliminary status shall follow strict precedence: (1) If any **mandatory** criterion is `NOT_MET` → `NOT_ELIGIBLE`. (2) Else if any **mandatory** criterion is `UNKNOWN`, or if the scholarship has zero structured criteria → `NEEDS_REVIEW`. (3) Else if all mandatory criteria are `MET` → `LIKELY_ELIGIBLE`. | Must | AC-04 |
| `FR-035` | BR-06 | Optional/preferred criteria (where `is_mandatory = False`) shall still be evaluated and displayed as `MET`, `NOT_MET`, or `UNKNOWN`, with explanatory notes, without overriding mandatory overall status. | Must | AC-04 |
| `FR-036` | BR-06 | The engine shall return a Pydantic-validated `EligibilityAssessment` containing overall status, criterion-wise results, lists of failed criteria, unknown criteria, met criteria, timestamp, scholarship reference, and disclaimer text. | Must | AC-04 |

### 2.5 Document Upload, Extraction & Analysis (`BR-07`, `BR-08`)

| FR ID | Source | Requirement | Priority | Acceptance Ref |
|---|---|---|---|---|
| `FR-040` | BR-07 | Students shall be able to upload one or more PDF files per session for a selected scholarship. | Must | AC-05 |
| `FR-041` | BR-07, BR-13 | Upload validation shall check `.pdf` extension, PDF magic bytes (`%PDF-`), non-empty file size, and configurable max upload size (`MAX_UPLOAD_SIZE_MB`, default `10` MB). Invalid files shall be rejected with actionable error messages. | Must | AC-05 |
| `FR-042` | BR-07 | Uploaded files shall be written to an isolated temporary file/directory during extraction, processed with PyMuPDF (`fitz`), and deleted immediately inside a `finally` block (and any session temp files cleaned on reset/exit helper). | Must | AC-12 |
| `FR-043` | BR-07 | The extractor shall extract selectable text page-by-page along with page count, character count, and extraction status (`EXTRACTED`, `SCANNED_OR_EMPTY`, `CORRUPTED_OR_UNREADABLE`). | Must | AC-05, AC-06 |
| `FR-044` | BR-07 | When a PDF has selectable text below a minimal threshold (e.g., `< 20` non-whitespace chars across pages) or appears image-only/scanned, the system shall mark it `SCANNED_OR_EMPTY` and explain that OCR is not included in the MVP. | Must | AC-05 |
| `FR-045` | BR-08 | Deterministic text heuristics (always available) shall attempt to classify document type (`marksheet`, `income_certificate`, `admission_letter`, `bonafide_certificate`, `domicile_certificate`, `caste_certificate`, `disability_certificate`, `id_proof`, `other`, `unknown`) and extract candidate academic/financial details (percentage, CGPA, annual income, year, student/institution labels where patterns appear) from **extracted text** (never trusting filename alone). | Must | AC-06, AC-07 |
| `FR-046` | BR-08 | When Ollama is available, the system may invoke Llama to produce a structured summary, candidate field extraction, and document-type suggestion validated via Pydantic. Extracted values are always tagged `Unverified (Extracted from uploaded text)`. | Should | AC-06 |
| `FR-047` | BR-08 | Students shall be able to review, confirm, or correct the identified document type and extracted key details in the UI before generating missing-document checks or reports. Never claim a document is authentic or officially verified. | Must | AC-06 |

### 2.6 Missing Document Identification (`BR-09`)

| FR ID | Source | Requirement | Priority | Acceptance Ref |
|---|---|---|---|---|
| `FR-050` | BR-09 | The system shall compare the selected scholarship's required document list against uploaded/analyzed documents and categorize each item into: required documents, uploaded documents, identified/matched documents, missing documents, unidentified documents, and documents requiring manual review. | Must | AC-07 |
| `FR-051` | BR-09 | A document whose filename matches a required document name **shall not** be marked as matched unless extracted content (or explicit student confirmation after content review) identifies the document type. Scanned/unreadable documents shall be flagged `NEEDS_MANUAL_REVIEW`. | Must | AC-07 |
| `FR-052` | BR-09 | Required documents marked as optional shall be distinguished from mandatory required documents in both UI and report. | Should | AC-07 |

### 2.7 AI Scholarship Assistant & Eligibility Explanations (`BR-10`, `BR-11`)

| FR ID | Source | Requirement | Priority | Acceptance Ref |
|---|---|---|---|---|
| `FR-060` | BR-10 | The system shall integrate with a local Ollama server via configurable `OLLAMA_BASE_URL` (default `http://localhost:11434`), `OLLAMA_MODEL` (default `llama3.2:3b`), and `OLLAMA_TIMEOUT_SECONDS` (default `60`). | Must | AC-08 |
| `FR-061` | BR-10 | Students shall be able to ask free-text scholarship questions in the AI Assistant page with optional context selection (specific scholarship and/or current session eligibility & document findings). | Must | AC-08 |
| `FR-062` | BR-10 | The context builder shall retrieve relevant scholarship records from SQLite using deterministic keyword/filter matching (no vector DB, no LangChain) and include official source URLs/verification dates and synthetic-data labels inside the prompt context. | Must | AC-08 |
| `FR-063` | BR-10 | AI responses shall be validated against a Pydantic schema (`AIAssistantResponse`), include source references when available, acknowledge uncertainty when info is missing, avoid inventing rules/URLs, and include preliminary guidance framing. | Must | AC-08 |
| `FR-064` | BR-11 | After Python evaluates eligibility, students may request an AI-generated plain-language explanation of the assessment. The prompt passes the locked Python result, and the UI always renders the Python status independently—Llama can never mutate or override `EligibilityAssessment.overall_status` or any criterion status. | Must | AC-04, AC-11 |
| `FR-065` | BR-10, BR-11, BR-13 | When Ollama is unreachable, times out, returns HTTP errors, or returns malformed JSON/text, the application shall show a clear, user-friendly fallback notice and keep all non-AI features (explorer, details, eligibility check, PyMuPDF extraction, heuristic doc checks, PDF report) fully operational. | Must | AC-11 |

### 2.8 Assessment Report Generation (`BR-12`)

| FR ID | Source | Requirement | Priority | Acceptance Ref |
|---|---|---|---|---|
| `FR-070` | BR-12 | The system shall generate a downloadable PDF report using `fpdf2` containing: assessment date/time, selected scholarship details (including synthetic label if applicable), relevant student-provided information, overall preliminary status, criterion-wise evaluation table, failed criteria, unknown criteria, missing required documents, document analysis summary (when available), AI explanation (when available, clearly labeled as AI-generated), official source URL, last verified date, and preliminary assessment disclaimer. | Must | AC-09 |
| `FR-071` | BR-12 | Report generation shall read directly from the authoritative Python `EligibilityAssessment` and `MissingDocumentSummary` objects and never state or imply official scholarship approval/rejection. | Must | AC-09 |
| `FR-072` | BR-12 | Students shall be able to download the generated PDF in-memory via Streamlit download button without permanently storing student reports on disk. | Must | AC-09, AC-12 |

### 2.9 Error Handling & Data Maintenance (`BR-13`)

| FR ID | Source | Requirement | Priority | Acceptance Ref |
|---|---|---|---|---|
| `FR-080` | BR-13 | All backend modules shall raise typed custom exceptions (`src/utils/exceptions.py`) which the service/UI layer translates into clear, non-stack-trace messages for students. | Must | AC-11 |
| `FR-081` | BR-02, BR-13 | Scholarship seed data shall be loaded idempotently from `data/seed_scholarships.json` into SQLite via a documented initialization module/CLI command, with full validation through Pydantic before insert/update. | Must | AC-01, AC-13 |

---

## 3. Non-Functional Requirements

| NFR ID | Category | Source | Requirement |
|---|---|---|---|
| `NFR-001` | Usability | BRD §8.1 | Clean, student-friendly Streamlit interface with clear status badges, plain-language explanations, and clear loading spinners during AI/PDF processing. |
| `NFR-002` | Performance | BRD §8.2 | Scholarship browsing, filtering, and eligibility checks execute locally without LLM calls (< 1s typical for MVP catalogue). |
| `NFR-003` | Security & Privacy | BRD §8.3 | No login; no persistent student profile/document storage; parameterized SQLite queries; PDF magic-byte & size validation; sanitized filenames/paths (never use raw upload filename as filesystem path); AI configuration via `.env` / environment variables; avoid logging raw extracted document contents. |
| `NFR-004` | Reliability | BRD §8.4 | Graceful degradation when Ollama is down, slow, or returns malformed output; transactional SQLite writes with `PRAGMA foreign_keys = ON`. |
| `NFR-005` | Maintainability | BRD §8.5 | Strict separation of layers (UI, Services, Business Logic, Validation, Database, AI, Document Processing, Reporting); modular files; automated Pytest suite covering all core layers. |
| `NFR-006` | Portability | BRD §9 | Pure Python stack running locally on Windows/macOS/Linux using Python 3.11+ compatible packages (local check: Python 3.15.3 installed; wheel compatibility will be verified in Phase 4). |

---

## 4. Requirement Traceability Matrix (BRD → FRD → Acceptance Criteria)

| BR ID | BR Title | Mapped FR IDs | Acceptance Criteria |
|---|---|---|---|
| BR-01 | Home Page | FR-001, FR-002, FR-003 | AC-01, AC-10 |
| BR-02 | Scholarship Explorer | FR-010, FR-011, FR-012, FR-013, FR-081 | AC-01, AC-02, AC-13 |
| BR-03 | Scholarship Search and Filtering | FR-014, FR-015 | AC-01, AC-11 |
| BR-04 | Scholarship Details | FR-016, FR-017, FR-018 | AC-02 |
| BR-05 | Student Information Collection | FR-020, FR-021, FR-022, FR-023, FR-024 | AC-03, AC-10, AC-12 |
| BR-06 | Eligibility Checker | FR-030, FR-031, FR-032, FR-033, FR-034, FR-035, FR-036 | AC-03, AC-04, AC-11 |
| BR-07 | Document Upload | FR-040, FR-041, FR-042, FR-043, FR-044 | AC-05, AC-12 |
| BR-08 | Document Analysis | FR-045, FR-046, FR-047 | AC-06 |
| BR-09 | Missing Document Identification | FR-050, FR-051, FR-052 | AC-07 |
| BR-10 | AI Scholarship Assistant | FR-060, FR-061, FR-062, FR-063, FR-065 | AC-08, AC-11 |
| BR-11 | AI Explanation of Eligibility | FR-064, FR-065 | AC-04, AC-11 |
| BR-12 | Assessment Report | FR-070, FR-071, FR-072 | AC-09, AC-12 |
| BR-13 | User-Friendly Error Handling | FR-023, FR-041, FR-065, FR-080, FR-081 | AC-05, AC-11, AC-13 |

---

## 5. Documented Assumptions & Decisions for Checkpoint Review

1. **Synthetic seed data:** Per BRD §10, MVP development starts with clearly labeled synthetic scholarship records (`is_synthetic = 1`) covering Central Government, State Government, Private, and Educational Institution providers. Real verified records can be loaded later via the same JSON seed format without code changes.
2. **Optional criteria handling:** Optional/preferred criteria (`is_mandatory = 0`) are evaluated and shown to the student, while only mandatory criteria (`is_mandatory = 1`) drive `NOT_ELIGIBLE` / `NEEDS_REVIEW` / `LIKELY_ELIGIBLE`. If a scholarship has no structured criteria, the status defaults to `NEEDS_REVIEW`.
3. **No automatic CGPA ↔ Percentage conversion:** Because Indian universities use differing formulas, mismatched academic scales evaluate to `UNKNOWN` with a manual review note.
4. **PDF report generation library:** `fpdf2` (pure Python, lightweight, Windows-friendly) is proposed.
5. **Internal Python services (no FastAPI):** Per BRD §9, Streamlit calls internal Python services directly; no separate HTTP API server is created.
