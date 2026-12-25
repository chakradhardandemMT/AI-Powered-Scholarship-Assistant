# Project Structure

**Project:** AI-Powered Scholarship Assistant  
**Version:** 1.0  
**Related Documents:** `SYSTEM_ARCHITECTURE.md`, `TECH_STACK.md`

---

## 1. Planned Repository Layout

```text
AI-Powered Scholarship Assistant/
├── BRD.md                          # Primary source of truth (never modify)
├── FRD.md                          # Functional & non-functional requirements
├── USE_CASES.md                    # Actor workflows and edge cases
├── SYSTEM_ARCHITECTURE.md          # Layered architecture & internal interfaces
├── DATABASE_DESIGN.md              # SQLite schema, ER diagram, seed policy
├── TECH_STACK.md                   # Approved technologies & config variables
├── PROJECT_STRUCTURE.md            # This file
├── TESTING_STRATEGY.md             # Test matrix, scenarios & acceptance checks
├── IMPLEMENTATION_PLAN.md          # Phased build sequence & milestones
├── README.md                       # Setup, run, Ollama, testing guide
├── AGENTS.md                       # Permanent development rules for AI agents
├── DEVELOPMENT_PROGRESS.md         # Live progress tracker
├── requirements.txt                # Runtime & test dependencies
├── .env.example                    # Example environment configuration
├── .gitignore                      # Ignore venv, DB runtime artifacts, .env, caches
├── app.py                          # Streamlit entry point & navigation
├── data/
│   ├── seed_scholarships.json      # Clearly labeled synthetic sample records
│   └── scholarships.db             # Generated SQLite DB (gitignored)
├── src/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py             # Env-based configuration loader
│   ├── models/
│   │   ├── __init__.py
│   │   ├── enums.py                # Shared enums (statuses, provider & doc types)
│   │   ├── scholarship.py          # Scholarship, criterion, required doc, filter models
│   │   ├── student.py              # StudentProfileInput with Pydantic v2 validation
│   │   ├── eligibility.py          # CriterionResult, EligibilityAssessment
│   │   ├── document.py             # ExtractedDocument, DocumentAnalysisResult, MissingDocSummary
│   │   └── ai.py                   # AIExplanation, AIDocumentAnalysis, AIAssistantResponse
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py           # SQLite connection helper (FK pragma enabled)
│   │   ├── schema.py               # Table & index DDL initialization
│   │   ├── repository.py           # Parameterized scholarship CRUD/query operations
│   │   └── seed.py                 # Idempotent Pydantic-validated JSON seed loader
│   ├── services/
│   │   ├── __init__.py
│   │   ├── scholarship_service.py  # Explorer, filter options & detail retrieval
│   │   ├── eligibility_engine.py   # Deterministic Python eligibility authority
│   │   ├── assessment_service.py   # Connects DB, engine, and optional AI explanation
│   │   ├── missing_doc_matcher.py  # Content-based required vs uploaded comparison
│   │   ├── document_service.py     # Upload validation, extraction, analysis & matching
│   │   ├── assistant_service.py    # Context-grounded AI Q&A orchestration
│   │   └── report_service.py       # Report assembly & PDF bytes generation
│   ├── documents/
│   │   ├── __init__.py
│   │   ├── file_validator.py       # Extension, magic-byte & size checks
│   │   ├── pdf_extractor.py        # PyMuPDF extraction with strict temp cleanup
│   │   └── heuristic_analyzer.py   # Offline regex/keyword doc type & field extractor
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── ollama_client.py        # Local Ollama REST client (requests)
│   │   ├── context_builder.py      # Deterministic SQLite context retrieval
│   │   ├── prompts.py              # Guardrailed prompt templates
│   │   └── response_parser.py      # Safe JSON parsing + Pydantic validation
│   ├── reports/
│   │   ├── __init__.py
│   │   └── pdf_generator.py        # fpdf2 in-memory assessment report renderer
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── exceptions.py           # Custom typed exception hierarchy
│   │   ├── logger.py               # Standard-library logging setup (no PII)
│   │   └── formatting.py           # Currency/date/label/URL display helpers
│   └── ui/
│       ├── __init__.py
│       ├── state.py                # Ephemeral Streamlit session state helpers
│       ├── components.py           # Reusable badges, disclaimers, banners, nav helpers
│       └── pages/
│           ├── __init__.py
│           ├── home.py             # BR-01 Home page
│           ├── explorer.py         # BR-02, BR-03, BR-04 Explorer & Details
│           ├── eligibility.py      # BR-05, BR-06, BR-11 Dynamic eligibility form
│           ├── documents.py        # BR-07, BR-08, BR-09 Upload, review & missing docs
│           ├── assistant.py        # BR-10 AI Q&A interface
│           └── report.py           # BR-12 Report preview & PDF download
└── tests/
    ├── conftest.py                 # Shared fixtures (temp SQLite DB, sample data, PDF bytes)
    ├── test_database.py            # Connection, schema, FK, seed & repository queries
    ├── test_models.py              # Pydantic v2 validation & edge cases
    ├── test_scholarship_service.py # Search, multi-filter combinations, details
    ├── test_eligibility_engine.py  # All operators, boundaries, UNKNOWN, precedence
    ├── test_document_processing.py # Validation, PyMuPDF, scanned/corrupt, temp cleanup
    ├── test_missing_doc_matcher.py # Content vs filename spoofing, manual review
    ├── test_ai_integration.py      # Mocked Ollama success, offline, timeout, bad JSON
    ├── test_report_generation.py   # PDF generation content checks & non-empty bytes
    ├── test_end_to_end.py          # Full backend service workflow integration
    └── test_streamlit_app.py       # Streamlit AppTest smoke tests across pages
```

---

## 2. Responsibility Rules

- **No business logic in `src/ui/`:** UI pages call `src/services/*` only.
- **No direct SQL outside `src/database/`:** Services go through `ScholarshipRepository`.
- **No direct HTTP calls outside `src/ai/ollama_client.py`:** Keeps AI mocking and timeouts isolated.
- **No persistent uploads:** `pdf_extractor.py` creates and deletes temp files strictly per extraction call.
- **Tests mirror modules:** Each core layer has dedicated Pytest coverage using temporary SQLite databases and mocked Ollama responses so tests run offline cleanly.


## 3. Current React and API additions

- `frontend/`: React, TypeScript, Vite, React Router, responsive UI, protected routes, and frontend tests.
- `src/api/`: FastAPI routes, authentication, request schemas, and temporary per-login assessment/document state.
- `tests/test_api.py`: API authentication, access control, scholarship search, eligibility/report flow, and upload validation.
- `app.py` plus `src/ui/`: retained Streamlit implementation for backup use.
