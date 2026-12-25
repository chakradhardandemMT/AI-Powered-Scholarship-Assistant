# AGENTS.md — Permanent Development Instructions

These permanent rules govern all development, refactoring, testing, and documentation work on the **AI-Powered Scholarship Assistant**.

## 1. Source of Truth & Scope Discipline
- **`BRD.md` is the primary source of truth.** Never modify `BRD.md`.
- Do not add out-of-scope features (login/registration, permanent student profiles, admin dashboards, payments, cloud AI, direct portal integration, OCR, persistent personal document storage).
- Do not add unapproved frameworks/dependencies (FastAPI, LangChain, ChromaDB, vector databases, SQLAlchemy, cloud LLM SDKs).

## 2. Core Business & AI Guardrails
- **Python `EligibilityEngine` is the sole authority** for eligibility decisions (`MET`, `NOT_MET`, `UNKNOWN` → `LIKELY_ELIGIBLE`, `NOT_ELIGIBLE`, `NEEDS_REVIEW`).
- **Never allow Ollama/Llama to override, recalculate, or alter** Python eligibility results.
- Missing inputs or mismatched scales (e.g., CGPA vs percentage) must evaluate to **`UNKNOWN`**, never `MET`, and never use invented conversion formulas.
- **Never fabricate real scholarship data, rules, or official URLs.** Synthetic sample records must carry `is_synthetic = 1` and display `[SAMPLE / SYNTHETIC]` labels everywhere.
- **Never trust uploaded filenames alone** to satisfy required documents; match based on extracted content or explicit student confirmation after content review.
- **Core non-AI features must work even when Ollama is offline, slow, or returning invalid output.**

## 3. Architecture & Coding Rules
- Maintain strict layer separation:
  - `src/ui/` → presentation & ephemeral `st.session_state` only (no SQL, no business rules, no PDF parsing, no HTTP calls).
  - `src/services/` → orchestration & error handling.
  - `src/database/` → parameterized `sqlite3` queries with `PRAGMA foreign_keys = ON`.
  - `src/models/` → Pydantic v2 schemas used consistently across layers.
  - `src/documents/` → file validation, PyMuPDF extraction, strict temp file deletion in `finally`.
  - `src/ai/` → isolated Ollama REST integration with timeouts and Pydantic output validation.
  - `src/reports/` → in-memory PDF generation via `fpdf2`.
- Never log raw extracted student document contents or sensitive personal details.
- Never persist uploaded student documents or student profile inputs in SQLite or permanent disk folders.
- Use custom typed exceptions (`src/utils/exceptions.py`) and present clear, actionable messages in UI.

## 4. Testing & Documentation Rules
- Every module must have Pytest coverage before dependent modules rely on it.
- Mock Ollama in automated tests; never make automated tests require a live LLM.
- Never claim unexecuted tests have passed.
- Inspect existing files before modifying them; never recreate completed modules unnecessarily.
- Update `DEVELOPMENT_PROGRESS.md` after every milestone and keep technical docs aligned with the actual implementation.
