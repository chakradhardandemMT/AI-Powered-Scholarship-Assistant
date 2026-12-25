# AI-Powered Scholarship Assistant — Project Documentation

**Version:** 1.0  
**Status:** Current code snapshot  
**Primary requirements source:** [`BRD.md`](BRD.md), which remains unchanged.

## 1. Product summary

The application helps students in India explore a local scholarship catalogue, run a rules-based preliminary eligibility assessment, review PDF supporting documents, ask optional questions grounded in catalogue data, and download an assessment report. The current product has a React/TypeScript web client and a FastAPI/Python backend. `app.py` retains the earlier Streamlit interface.

The catalogue currently contains synthetic examples. They must remain marked `is_synthetic = 1` in storage and visibly labelled `[SAMPLE / SYNTHETIC]`. They are not official scholarship offers. Students must use provider sources for authoritative rules and decisions.

## 2. Implemented capabilities

- Student account registration and sign-in, backed by Argon2 password hashes and a short-lived signed HttpOnly cookie.
- Search, filtering, filter options, and details for SQLite scholarship records.
- Eligibility input validation and deterministic evaluation by `EligibilityEngine`.
- PDF upload checks, temporary extraction with PyMuPDF, text heuristics, optional local Ollama assistance, and explicit document type confirmation.
- Optional grounded AI Q&A and assessment explanation. AI output does not change Python eligibility decisions.
- In-memory PDF report generation using `fpdf2`.
- Per-login workflow state kept in API process memory and cleared at logout or process restart; student inputs and uploaded documents are not stored in SQLite.

## 3. Architecture and request flow

```text
React + TypeScript (frontend/)
        │ HTTP JSON / multipart PDF; HttpOnly session cookie
        ▼
FastAPI routes (src/api/main.py)
        │ schemas, auth, runtime wiring, workflow state
        ▼
Services (src/services/)
   ├── ScholarshipService ── SQLite repository (src/database/)
   ├── AssessmentService ── EligibilityEngine (authoritative)
   ├── DocumentService ──── PDF validation/extraction (src/documents/)
   ├── AssistantService ──── optional Ollama (src/ai/)
   └── ReportService ─────── in-memory PDF (src/reports/)
```

FastAPI initializes the catalogue and authentication database in its lifespan. HTTP request models live in `src/api/schemas.py`; domain validation models live in `src/models/`; upload validation lives in `src/documents/file_validator.py`. The API reference and validation reference are in [`API_REFERENCE.md`](API_REFERENCE.md) and [`VALIDATION_REFERENCE.md`](VALIDATION_REFERENCE.md).

## 4. Repository map

| Path | Responsibility |
|---|---|
| `frontend/` | React, TypeScript, Vite client and client tests |
| `app.py`, `src/ui/` | Legacy Streamlit interface |
| `src/api/` | HTTP routes, request schemas, authentication and ephemeral workflow state |
| `src/models/` | Pydantic domain models and enums |
| `src/services/` | Application orchestration and business services |
| `src/services/eligibility_engine.py` | Sole authority for eligibility outcomes |
| `src/database/` | SQLite schema, connection, repository, account repository, seed loader |
| `src/documents/` | PDF validation, temporary extraction and deterministic content analysis |
| `src/ai/` | Optional local Ollama integration, prompts and response parsing |
| `src/reports/` | In-memory PDF report rendering |
| `src/config/settings.py` | Environment configuration |
| `src/utils/exceptions.py` | Typed application errors |
| `data/seed_scholarships.json` | Development catalogue seed records |
| `tests/` | Pytest coverage for API and core backend behavior |

## 5. Technology and dependencies

The backend uses Python, FastAPI, Pydantic v2, SQLite (`sqlite3`), PyJWT, Argon2, PyMuPDF, `fpdf2`, and requests-based local Ollama calls. The frontend uses React, TypeScript, Vite, React Router, Vitest, and React Testing Library. See `requirements.txt`, `frontend/package.json`, and `TECH_STACK.md` for package-level detail.

No cloud LLM, vector database, OCR, direct scholarship portal integration, or permanent document storage is part of this implementation.

## 6. Setup and local development

Requirements: Python 3.12 recommended, Node.js 20.19+ or 22.12+, and npm. Ollama is optional.

### Backend

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend

In another PowerShell terminal:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`. API docs are served by FastAPI at `/docs` (Swagger UI) and `/openapi.json`; health is at `/api/health`.

### Configuration

| Variable | Default | Notes |
|---|---|---|
| `APP_ENV` | `development` | Production cookie uses `Secure`; production also requires `AUTH_SECRET_KEY`. |
| `AUTH_SECRET_KEY` | generated development-only key | Set a stable, high-entropy secret for deployment. |
| `DATABASE_PATH` | `data/scholarships.db` | SQLite catalogue and account database. |
| `SEED_DATA_PATH` | `data/seed_scholarships.json` | Catalogue initialization input. |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama server only. |
| `OLLAMA_MODEL` | `llama3.2:3b` | Local model name. |
| `OLLAMA_TIMEOUT_SECONDS` | `60` | Minimum effective timeout is one second. |
| `MAX_UPLOAD_SIZE_MB` | `10` | Per-file PDF limit; minimum effective value is one MB. |
| `MIN_EXTRACTED_TEXT_CHARS` | `20` | Below this, extracted PDF text requires manual review. |
| `LOG_LEVEL` | `INFO` | Logging level. |

Frontend `VITE_API_BASE_URL` defaults to `http://127.0.0.1:8000/api` (see `frontend/.env.example`). Do not expose backend secrets through frontend variables.

## 7. Data, privacy, and trust boundaries

- User email and Argon2 password hash are persisted in SQLite. Plain-text passwords are not stored.
- Eligibility inputs, document analysis and current workflow results are process-memory state only. They are not persisted in SQLite and disappear on logout, process restart, or workflow expiry.
- Uploaded PDF bytes are validated and passed through a temporary extraction file; the extraction module removes that file in a `finally` block. Raw extracted text is not logged. The API response currently includes a bounded text excerpt for review, so clients must handle that response as sensitive data.
- A filename alone never proves document type. Content heuristics or explicit student confirmation after reviewing the contents are required for matching.
- Missing information or incompatible units produce `UNKNOWN` criterion results. No CGPA-to-percentage conversion is inferred.
- Ollama is optional and local. If it is unavailable, deterministic scholarship, eligibility, document heuristic and report features remain usable.
- CORS is configured for local development origins in `src/api/main.py`; deployment origins should be reviewed before production.

## 8. Run tests and build

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

```powershell
cd frontend
npm test
npm run build
```

Automated backend AI paths use stubs/mocks and do not require a running Ollama server. Do not report tests as passed unless they were executed in the current checkout.

## 9. Known implementation boundaries

- **Requirements alignment:** The current repository contains FastAPI and student registration/login endpoints, while the supplied BRD/AGENTS instructions list FastAPI and login/registration as out of scope. This guide and `API_REFERENCE.md` document existing code for accuracy; listing an endpoint does not approve or resolve that scope conflict. Treat it as an open requirements decision before extending or releasing those capabilities.
- Scholarship sample records are synthetic; there is no official data feed or portal integration.
- Scanned PDFs are flagged for manual review; OCR is not provided.
- Workflow memory is local to one API process, so it is not shared across multiple workers.
- Authentication currently supports one Student role. There is no admin role or dashboard.
- The API route list, payload examples, status codes and validation constraints are documented in `API_REFERENCE.md` and `VALIDATION_REFERENCE.md`.

## 10. Related documentation

- `BRD.md` — primary business scope; do not edit as part of implementation changes.
- `FRD.md`, `USE_CASES.md` — requirements and use cases (some sections describe earlier Streamlit scope and should be treated as historical unless consistent with current code).
- `SYSTEM_ARCHITECTURE.md`, `PROJECT_STRUCTURE.md`, `TECH_STACK.md`, `DATABASE_DESIGN.md` — existing technical documentation.
- `DEVELOPMENT_PROGRESS.md` — milestone history.
- `TESTING_STRATEGY.md` — test approach.
- `API_REFERENCE.md` — implemented HTTP interface.
- `VALIDATION_REFERENCE.md` — request, domain, and upload validation rules.
