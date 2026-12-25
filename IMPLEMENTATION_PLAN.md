# Implementation Plan

**Project:** AI-Powered Scholarship Assistant  
**Version:** 1.0  
**Related Documents:** `BRD.md`, `FRD.md`, `SYSTEM_ARCHITECTURE.md`, `PROJECT_STRUCTURE.md`

---

## 1. Execution Approach

Implementation follows a bottom-up, testable sequence. Each module is implemented and verified before dependent layers build on it. Progress is tracked continuously in `DEVELOPMENT_PROGRESS.md`.

> **Current Gate:** Waiting for user approval at the **Requirements & Architecture Review Checkpoint** before Phase 4 (coding) begins.

---

## 2. Phase Breakdown

| Phase | Milestone | Key Deliverables | Verification Gate |
|---|---|---|---|
| **1–3** | Requirements, Docs & Architecture Design | Read `BRD.md`; generate 11 docs (`FRD.md`, `USE_CASES.md`, `SYSTEM_ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `TECH_STACK.md`, `PROJECT_STRUCTURE.md`, `TESTING_STRATEGY.md`, `IMPLEMENTATION_PLAN.md`, `README.md`, `AGENTS.md`, `DEVELOPMENT_PROGRESS.md`) | **User Approval Checkpoint** |
| **4** | Project Initialization & Environment | Full folder layout; `requirements.txt`; `.env.example`; `.gitignore`; `src/config/settings.py`; `src/utils/*`; verify package compatibility on installed Python (`3.15.3`) | Packages installed; config & imports work |
| **5** | Pydantic v2 Models | `enums.py`, `scholarship.py`, `student.py`, `eligibility.py`, `document.py`, `ai.py` | `pytest tests/test_models.py` |
| **6** | SQLite Database & Seed Data | `connection.py`, `schema.py`, `repository.py`, `seed.py`, clearly labeled synthetic `data/seed_scholarships.json` (Central, State, Private, Educational Institution) | Seed runs cleanly; `pytest tests/test_database.py` |
| **7** | Scholarship Service & Eligibility Engine | `scholarship_service.py`, `eligibility_engine.py`, `assessment_service.py` (without AI call yet) | `pytest tests/test_scholarship_service.py tests/test_eligibility_engine.py` |
| **8** | Document Processing & Missing Doc Matcher | `file_validator.py`, `pdf_extractor.py`, `heuristic_analyzer.py`, `missing_doc_matcher.py`, `document_service.py` | `pytest tests/test_document_processing.py tests/test_missing_doc_matcher.py` |
| **9** | AI Integration (Ollama / Llama) | `ollama_client.py`, `context_builder.py`, `prompts.py`, `response_parser.py`, `assistant_service.py`, hook optional AI into `assessment_service.py` and `document_service.py` | `pytest tests/test_ai_integration.py` (offline + mocked success/errors) |
| **10** | PDF Assessment Report Generation | `pdf_generator.py`, `report_service.py` | `pytest tests/test_report_generation.py` (read back via PyMuPDF) |
| **11** | Streamlit Frontend | `app.py`, `src/ui/state.py`, `components.py`, all 6 pages (`home.py`, `explorer.py`, `eligibility.py`, `documents.py`, `assistant.py`, `report.py`) | `pytest tests/test_streamlit_app.py` |
| **12** | Integration, Full QA & Debugging | `tests/test_end_to_end.py`; execute complete `pytest -v`; fix defects; manual smoke check of Streamlit startup | All tests passing |
| **13** | Code Quality, Security & Privacy Review | Verify SQL parameterization, temp file deletion, no PII persistence, no duplicate business logic, clean dependencies | Review checklist passed |
| **14** | Final Documentation & Delivery Report | Update docs/README to reflect final code; update `DEVELOPMENT_PROGRESS.md`; produce BRD→FRD→Code→Test traceability matrix & completion report | Ready for delivery |

---

## 3. Key Technical Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Python 3.15.3 wheel availability (`pymupdf`, `pydantic-core`, `streamlit`) | Could block package install | Test `pip install` early in Phase 4; report immediately if a Python 3.11–3.13 venv is needed. |
| Local Ollama not running or model not pulled | AI features unavailable | Already handled by design: offline fallback notices, deterministic core features work without Ollama, tests mock Ollama. |
| Scanned / image-only PDFs uploaded | No selectable text extracted | Explicit `SCANNED_OR_EMPTY` detection explaining OCR is out of MVP scope + manual review status. |
| Unicode symbols (e.g., `₹`) in `fpdf2` built-in fonts | Could crash or render garbled glyphs | Use `Rs.` / `INR` fallback or check bundled Unicode font support and test explicitly in `test_report_generation.py`. |
| Real vs synthetic scholarship confusion | Violates BRD §10 | Enforce `is_synthetic` DB flag, `[SAMPLE / SYNTHETIC]` UI badges, and report warnings on every sample record. |
