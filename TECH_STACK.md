# Technology Stack

**Project:** AI-Powered Scholarship Assistant  
**Version:** 1.0  
**Related Documents:** `BRD.md` §9, `SYSTEM_ARCHITECTURE.md`

---

## 1. Approved Stack Summary

| Layer / Concern | Technology | Rationale |
|---|---|---|
| Programming Language | Python (`3.11+` compatible) | Required by BRD §9. Clean ecosystem for data validation, PDF, AI, and testing. |
| Frontend / UI | React, TypeScript, Vite, React Router | Responsive SPA with typed client-side routing. |
| Backend API | FastAPI | REST adapter over existing Python services. |
| Authentication | Argon2, PyJWT | Argon2 password hashes; signed session token in an HttpOnly cookie. |
| Validation & Schemas | `pydantic` (v2) | Strict runtime validation for domain models, API requests, and AI JSON outputs. |
| Database | SQLite3 (`sqlite3` stdlib) | Required by BRD §9. Zero-setup embedded relational DB with FK constraints and parameterized SQL. |
| Local AI Runtime | Ollama + Llama (`llama3.2:3b` default) | Required by BRD §9. Private local inference at `http://localhost:11434`. |
| HTTP Client (Ollama) | `requests` | Already part of Streamlit's dependency tree; minimal, beginner-readable, easy timeout & exception handling and mocking in tests. |
| PDF Text Extraction | `pymupdf` (`fitz`) | Required by BRD §9. Fast selectable-text extraction without heavy OCR stacks. |
| PDF Report Generation | `fpdf2` | Minor technical choice: lightweight pure-Python PDF generator, no native C/GTK/Cairo dependencies on Windows, supports in-memory byte output. |
| Configuration | `python-dotenv` + env vars | Required by BRD §9. Loads `.env` cleanly while keeping defaults and secrets outside source code. |
| Testing | Pytest, Vitest, React Testing Library | Backend service/API and frontend checks. |
| Version Control | Git | Required by BRD §9. |

---

## 2. Explicit Exclusions (Per `BRD.md` §9)

The following technologies remain excluded from this MVP:
- Flask / Django
- LangChain / LlamaIndex
- ChromaDB / FAISS / vector databases
- Cloud LLM APIs (OpenAI, Gemini API, Anthropic, etc.)
- OCR engines (Tesseract / EasyOCR) — scanned PDFs are explicitly reported as unsupported in MVP
- ORM frameworks (SQLAlchemy) — built-in `sqlite3` is clearer and lighter for 3 tables

---

## 3. Local Environment Verification

Verified during Phase 4 setup:
- **Virtual Environment Python:** `Python 3.12.9` (located at `C:\Users\chakradhard\AppData\Local\Programs\Python\Python312\python.exe`), used to create `.venv` and install all dependencies cleanly with prebuilt Windows wheels. (`Python 3.15.3` is also installed globally on the host.)
- **Installed key versions in `.venv`:** `streamlit 1.69.0`, `pydantic 2.14.4`, `pymupdf 1.28.2`, `fpdf2 2.9.0`, `requests 2.34.2`, `python-dotenv 1.2.4`, `pytest 8.4.2`.
- **Ollama installed:** Client version `0.40.25` at `C:\Users\chakradhard\AppData\Local\Programs\Ollama\ollama.exe` (server currently stopped during development; offline graceful fallback verified).
- **Git installed:** `git version 2.56.1.windows.2`.

---

## 4. Runtime Configuration Variables

Managed via `.env` (template in `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | Environment label (`development` / `production`). |
| `AUTH_SECRET_KEY` | generated for dev process | JWT signing key; set a high-entropy secret for production. |
| `DATABASE_PATH` | `data/scholarships.db` | SQLite database file path. |
| `SEED_DATA_PATH` | `data/seed_scholarships.json` | JSON seed file path. |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama server URL. |
| `OLLAMA_MODEL` | `llama3.2:3b` | Default local Llama model name. |
| `OLLAMA_TIMEOUT_SECONDS` | `60` | HTTP timeout for Ollama requests. |
| `MAX_UPLOAD_SIZE_MB` | `10` | Maximum allowed uploaded PDF size in MB. |
| `MIN_EXTRACTED_TEXT_CHARS` | `20` | Threshold below which a PDF is flagged as `SCANNED_OR_EMPTY`. |
| `LOG_LEVEL` | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |

Frontend API configuration is set in `frontend/.env` with `VITE_API_BASE_URL` (default `http://localhost:8000/api`).
