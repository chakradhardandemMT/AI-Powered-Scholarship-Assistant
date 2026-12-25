# AI-Powered Scholarship Assistant

A student-focused scholarship assistant for India. The React application supports account registration, scholarship search, deterministic eligibility assessment, temporary PDF review, grounded local AI assistance, and downloadable PDF assessment reports. The existing Streamlit application remains available as a backup in `app.py`.

Scholarship records in the current catalogue are synthetic development examples. They are labelled `[SAMPLE / SYNTHETIC]` and are not official scholarship claims. Eligibility results are preliminary guidance; scholarship providers make official decisions.

## Features

- MOURI Tech-branded React + TypeScript interface with login, registration, protected routes, and responsive navigation.
- FastAPI endpoints backed by the existing Python services and SQLite scholarship repository.
- Search and combined filters for provider, education level, state, course, category, and active status.
- Python `EligibilityEngine` remains the only authority for `MET`, `NOT_MET`, `UNKNOWN` and overall eligibility statuses.
- PDF uploads are validated on the backend, limited to 10 MB per file by default, and extracted with PyMuPDF. Temporary PDF files are deleted during processing.
- Ollama/Llama provides optional document assistance and grounded Q&A. It cannot alter eligibility results.
- Reports are generated in memory using `fpdf2`.
- User accounts store Argon2 password hashes in SQLite. Assessment and document findings live only in API process memory for the current login session; they are not persisted.

## Technology

| Component | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, React Router |
| API | FastAPI, Pydantic v2 |
| Authentication | Argon2 password hashes, signed JWT in an HttpOnly cookie |
| Database | SQLite (`sqlite3`) |
| Local AI | Ollama + Llama (`llama3.2:3b` default) |
| PDFs | PyMuPDF extraction, `fpdf2` report generation |
| Tests | Pytest, Vitest, React Testing Library |

## Project structure

```text
app.py                    # Preserved Streamlit backup
src/api/                  # FastAPI routes, auth, schemas, and temporary session state
src/services/             # Existing scholarship, assessment, document, AI, and report services
src/database/             # SQLite schema, repository, and seed loader
frontend/                 # React + Vite + TypeScript application
data/seed_scholarships.json
tests/                    # Python service and API tests
```

## Setup

Requirements: Python 3.12 recommended, Node.js 20.19+ or 22.12+, npm, and (optionally) Ollama.

### 1. Install backend dependencies

From the repository root in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure `.env` as needed:

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | Runtime mode. Production requires an explicit `AUTH_SECRET_KEY`. |
| `AUTH_SECRET_KEY` | empty in runtime | JWT signing secret. Set a unique, high-entropy value outside local development. |
| `DATABASE_PATH` | `data/scholarships.db` | SQLite catalogue and student account database. |
| `SEED_DATA_PATH` | `data/seed_scholarships.json` | Scholarship seed file. |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama endpoint. |
| `OLLAMA_MODEL` | `llama3.2:3b` | Local model name. |
| `OLLAMA_TIMEOUT_SECONDS` | `60` | Ollama request timeout. |
| `MAX_UPLOAD_SIZE_MB` | `10` | Maximum PDF size per file. |
| `MIN_EXTRACTED_TEXT_CHARS` | `20` | Minimum text threshold before a PDF needs manual review. |
| `LOG_LEVEL` | `INFO` | Python logging level. |

The API uses SQLite and seeds scholarship records when the catalogue is empty. To intentionally reload the seed catalogue, run `python -m src.database.seed`.

### 2. Install frontend dependencies

```powershell
cd frontend
Copy-Item .env.example .env
npm install
```

`frontend/.env` can set `VITE_API_BASE_URL` (default `http://127.0.0.1:8000/api`). Keep the API URL local; Ollama settings belong only in the backend environment.

## Run the application

Open two PowerShell terminals from the repository root.

Terminal 1, backend API:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2, React frontend:

```powershell
cd frontend
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`. The API health endpoint is `http://127.0.0.1:8000/api/health`.

The legacy Streamlit backup can still be run separately with `streamlit run app.py`.

## Ollama (optional)

Core catalogue, eligibility, document heuristic, and report features do not require Ollama. For AI assistance, install Ollama, start it, and pull the configured model:

```powershell
ollama serve
ollama pull llama3.2:3b
```

## Tests and build

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

From `frontend/`:

```powershell
npm test
npm run build
```

The automated Python tests use temporary SQLite databases and do not require a live Ollama server. Frontend tests run in Vitest/jsdom.

## Privacy and limitations

- The API accepts one Student role. Student email and Argon2 password hash are stored in SQLite; plain-text passwords are never stored.
- Session cookies are HttpOnly and SameSite=Lax. Configure `AUTH_SECRET_KEY` and HTTPS (`APP_ENV=production`) for deployment.
- Student eligibility inputs, uploaded document results, and assessment reports are not persisted. Workflow state is held in API process memory and is cleared on logout or process restart.
- Uploaded PDFs are processed in temporary files and deleted by the existing extraction service. Scanned/image-only PDFs are flagged for manual review; OCR is not included.
- The frontend refers directly to the MOURI Tech logo URL supplied for this project because the workspace could not retrieve the image to store locally. It does not use a search-results page.
- The seed JSON and SQLite database currently contain 13 synthetic sample records (12 active, 1 inactive), all flagged `is_synthetic = 1` and labeled `[SAMPLE / SYNTHETIC]`. Run `python -m src.database.seed` after modifying `data/seed_scholarships.json`.
- Verification status (2026-12-24): backend `pytest -q` passed (`76 passed, 1 warning`), frontend `npm test` passed (`6 passed`), frontend `npm run build` passed, and live smoke checks passed (`GET /api/health` -> `200`, unauthenticated `GET /api/scholarships` -> `401`, Vite `/` -> `200`).

## Documentation

See [PROJECT_DOCUMENTATION.md](PROJECT_DOCUMENTATION.md) for the project overview and setup, [API_REFERENCE.md](API_REFERENCE.md) for every implemented HTTP route, and [VALIDATION_REFERENCE.md](VALIDATION_REFERENCE.md) for request, domain, and upload validation rules. Supporting design documents: [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md), [TECH_STACK.md](TECH_STACK.md), [DATABASE_DESIGN.md](DATABASE_DESIGN.md), and [DEVELOPMENT_PROGRESS.md](DEVELOPMENT_PROGRESS.md).
