# Testing Strategy

**Project:** AI-Powered Scholarship Assistant  
**Framework:** `pytest` (+ `streamlit.testing.v1.AppTest` for UI smoke tests)  
**Related Documents:** `BRD.md` §13, `FRD.md`, `PROJECT_STRUCTURE.md`

---

## 1. Objectives

1. Verify every functional requirement (`FR-001`–`FR-081`) and acceptance criterion (`AC-01`–`AC-13`).
2. Guarantee deterministic accuracy of the Python `EligibilityEngine` across normal, missing, invalid, and boundary inputs.
3. Verify temporary file cleanup, PDF validation, and scanned/corrupted PDF handling.
4. Verify Ollama integration and graceful offline/timeout/malformed-response degradation using mocks (so automated tests never depend on a live LLM).
5. Verify complete end-to-end backend workflows and Streamlit UI rendering.

---

## 2. Test Levels & Suites

| Test File | Scope | Key Scenarios |
|---|---|---|
| `tests/test_database.py` | Database layer | Schema creation idempotency; `PRAGMA foreign_keys = ON` enforcement; parameterized query safety (SQL injection strings); idempotent seeding; CRUD upsert; missing ID handling; `is_synthetic` preservation. |
| `tests/test_models.py` | Pydantic v2 validation | Valid & invalid `StudentProfileInput` (percentage `<0` / `>100`, CGPA `<0` / `>10`, negative income, invalid age, invalid enum); `ScholarshipDetail` optional/missing fields; `EligibilityCriterion` operator/value consistency; `AI*` response schema validation. |
| `tests/test_scholarship_service.py` | Discovery, search & details | Case-insensitive name search; single & combined filters (provider type, education level, state including `ALL`/Pan-India, course, category, active status); nonexistent scholarship raises `NotFoundError`; filter options extraction. |
| `tests/test_eligibility_engine.py` | Core eligibility authority | All operators (`eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `in`, `not_in`, `range`, `bool`, `contains`); exact boundary values (e.g., `income == cap`, `income == cap + 1`, `marks == min`, `marks == min - 0.01`, age min/max); missing mandatory → `UNKNOWN` → `NEEDS_REVIEW`; one mandatory `NOT_MET` + others `UNKNOWN` → `NOT_ELIGIBLE`; all mandatory `MET` + optional `NOT_MET`/`UNKNOWN` → `LIKELY_ELIGIBLE`; CGPA vs percentage scale mismatch → `UNKNOWN`; zero criteria → `NEEDS_REVIEW`. |
| `tests/test_document_processing.py` | Validation & PyMuPDF | Valid selectable-text PDF generated in test via PyMuPDF; non-PDF extension rejected; spoofed `.pdf` (bad magic bytes) rejected; empty bytes rejected; oversized file (`> MAX_UPLOAD_SIZE_MB`) rejected; scanned/blank PDF → `SCANNED_OR_EMPTY`; corrupted bytes → `CORRUPTED_OR_UNREADABLE`; temp file deleted after success AND after exception; heuristic extraction of doc type, percentage, CGPA, income. |
| `tests/test_missing_doc_matcher.py` | Missing document logic | All mandatory uploaded & identified; missing mandatory docs reported; optional docs separated; **filename spoofing test** (e.g., `income_certificate.pdf` containing unrelated text is NOT matched); scanned/unreadable upload marked `NEEDS_MANUAL_REVIEW`; student manual override/confirmation updates match result. |
| `tests/test_ai_integration.py` | Ollama / Llama client & parser | Mocked `GET /api/tags` online/offline; mocked `POST /api/chat` valid JSON; markdown-fenced JSON extraction; `ConnectionError` → `AIServiceUnavailableError`; `Timeout` → `AIServiceUnavailableError`; HTTP 500 → `AIResponseError`; malformed JSON / missing schema keys → `AIResponseError`; prompt guardrails check (includes Python status lock & synthetic notice); verifying Llama cannot mutate `EligibilityAssessment.overall_status`. |
| `tests/test_report_generation.py` | PDF report (`fpdf2`) | Non-empty bytes starting with `%PDF-`; text extracted back via PyMuPDF contains scholarship name, synthetic badge (when applicable), overall status, criterion results, failed/unknown lists, missing documents, AI explanation (when present), source URL, last verified date, disclaimer; works with AI explanation = `None` and missing docs = `None`. |
| `tests/test_end_to_end.py` | Integrated service flow | Seed DB → search → get details → validate student input → evaluate eligibility → process valid PDF → match missing docs → mocked AI explanation & Q&A → generate PDF report bytes. Also verify full non-AI flow succeeds with Ollama mocked as offline. |
| `tests/test_streamlit_app.py` | UI smoke tests (`AppTest`) | Home page loads with disclaimer; Explorer renders seeded scholarships and applies filters; Eligibility Checker renders dynamic fields without login; Document Analyzer renders upload control; AI Assistant handles offline notice gracefully; Assessment Report shows prompt when no assessment run. |

---

## 3. Acceptance Criteria Mapping

| AC ID | Requirement | Verifying Test Suite(s) |
|---|---|---|
| AC-01 | Scholarship Explorer browse/search/filter | `test_scholarship_service.py`, `test_streamlit_app.py` |
| AC-02 | Scholarship Details & source links | `test_scholarship_service.py`, `test_streamlit_app.py` |
| AC-03 | Eligibility Checker workflow | `test_models.py`, `test_eligibility_engine.py`, `test_end_to_end.py` |
| AC-04 | Eligibility Accuracy & boundaries | `test_eligibility_engine.py` |
| AC-05 | Document Upload validation | `test_document_processing.py` |
| AC-06 | Document Analysis & extraction | `test_document_processing.py`, `test_ai_integration.py` |
| AC-07 | Missing Documents identification | `test_missing_doc_matcher.py` |
| AC-08 | AI Assistant grounded Q&A | `test_ai_integration.py`, `test_end_to_end.py` |
| AC-09 | PDF Report generation | `test_report_generation.py`, `test_end_to_end.py` |
| AC-10 | No login required | `test_streamlit_app.py` |
| AC-11 | AI failure graceful fallback | `test_ai_integration.py`, `test_end_to_end.py`, `test_streamlit_app.py` |
| AC-12 | Privacy / temp file cleanup | `test_document_processing.py`, `test_database.py` |
| AC-13 | Documentation completeness | Manual review at Phase 16 |

---

## 4. Test Execution Policy & Verified Results

- Run `pytest -v` locally inside `.venv` before completing each major phase and at final verification.
- Never claim an unexecuted test passed.
- Fix failing tests or underlying defects before advancing to dependent modules.
- Automated tests must leave no leftover temporary PDFs or dirty test databases in the repository root.
- **Final automated coverage additions verified:** exact `10 MB` upload boundary (`test_validate_pdf_upload_10mb_exact_boundary`), interactive `AppTest` form submissions for `LIKELY_ELIGIBLE` / `NOT_ELIGIBLE` / `NEEDS_REVIEW` and invalid inputs (`test_eligibility_interactive_submission_and_validation`), Scholarship Detail synthetic-label check (`test_explorer_detail_view_and_synthetic_label`), Report page with completed assessment (`test_report_page_renders_with_completed_assessment`), and compact vs comparison `ContextBuilder` test (`test_context_builder_compact_single_vs_comparison`).
