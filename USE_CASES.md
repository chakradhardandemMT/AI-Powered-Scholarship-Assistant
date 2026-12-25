# Use Cases Specification

**Project:** AI-Powered Scholarship Assistant  
**Version:** 1.0  
**Related Documents:** `BRD.md`, `FRD.md`

---

## 1. Actors

| Actor | Type | Description |
|---|---|---|
| **Student** | Primary (Human) | End user browsing Indian scholarships, checking preliminary eligibility, uploading supporting PDFs, asking questions, and downloading PDF assessment reports. No login required. |
| **Scholarship Data Maintainer** | Secondary (Human) | Maintains verified scholarship records in structured seed JSON and runs the DB initialization/seed script. No web admin UI in MVP. |
| **Ollama (Local Llama Server)** | Supporting (External Local Service) | Provides local LLM inference for summaries, document extraction assistance, eligibility explanations, and Q&A. Optional at runtime for core non-AI features. |

---

## 2. Core Use Cases

### UC-01: Explore and Filter Scholarships
- **Linked BRs / FRs:** `BR-01`, `BR-02`, `BR-03` / `FR-001`–`FR-003`, `FR-010`–`FR-015`
- **Primary Actor:** Student
- **Preconditions:** SQLite database is initialized and seeded.
- **Main Flow:**
  1. Student opens the app and views the Home page (purpose, categories, usage guide, preliminary disclaimer).
  2. Student navigates to **Scholarship Explorer**.
  3. System queries SQLite for scholarship records without calling Ollama.
  4. Student enters a keyword (name) and combines filters (provider type, education level, state, course/stream, category, active status).
  5. System returns matching scholarship cards showing provider type, amount, deadline, active status, verification date, and `[SAMPLE / SYNTHETIC]` badge where applicable.
- **Alternate / Exception Flows:**
  - *No matches:* Display friendly message with a button/hint to clear filters.
  - *Database error:* Show actionable database error message without crashing.
- **Postconditions:** Matching scholarships are displayed; no student data persisted.

### UC-02: View Scholarship Details
- **Linked BRs / FRs:** `BR-04` / `FR-016`–`FR-018`
- **Primary Actor:** Student
- **Preconditions:** At least one scholarship exists in SQLite.
- **Main Flow:**
  1. Student selects a scholarship from the Explorer.
  2. System retrieves scholarship details, structured eligibility criteria, and required documents from SQLite.
  3. System renders description, provider info, benefits, dates, eligibility criteria list, required document checklist, official source URL, application URL, and last verified date.
  4. Missing optional fields show `Not specified`.
  5. Student may click **Check Eligibility**, **Analyze Documents**, or **Ask AI Assistant** with this scholarship pre-selected.
- **Alternate Flows:**
  - *Missing/synthetic URL:* Display notice instead of broken external action.
  - *Scholarship ID not found:* Show clear error message and link back to Explorer.

### UC-03: Check Preliminary Eligibility
- **Linked BRs / FRs:** `BR-05`, `BR-06`, `BR-11` / `FR-020`–`FR-036`, `FR-064`–`FR-065`
- **Primary Actor:** Student | **Supporting:** Ollama (optional)
- **Preconditions:** Student selected a scholarship.
- **Main Flow:**
  1. System retrieves structured criteria for the selected scholarship and displays only relevant student input fields.
  2. Student enters personal/demographic, academic, and/or financial details (leaving unknown/optional fields blank if desired).
  3. Student submits the form.
  4. Backend validates entered values using Pydantic v2 (`StudentProfileInput`).
  5. Python eligibility engine evaluates every criterion (`MET`, `NOT_MET`, `UNKNOWN`) and computes overall status (`LIKELY_ELIGIBLE`, `NOT_ELIGIBLE`, `NEEDS_REVIEW`).
  6. UI renders overall status banner, criterion-wise breakdown table, failed criteria, unknown criteria requiring review, and preliminary disclaimer.
  7. Optionally, student clicks **Explain with AI**; Ollama explains the locked Python result in plain language without altering any status.
- **Alternate / Exception Flows:**
  - *Invalid input (e.g., percentage = 120 or negative income):* Pydantic validation returns field-specific error messages; evaluation stops until corrected.
  - *Partial information:* Missing mandatory fields produce `UNKNOWN` → overall `NEEDS_REVIEW` (unless another mandatory criterion is `NOT_MET`, which yields `NOT_ELIGIBLE`).
  - *Scale mismatch (e.g., CGPA supplied for percentage criterion):* Evaluated as `UNKNOWN` with explanation.
  - *No criteria defined:* Overall status `NEEDS_REVIEW` directing student to official source.
  - *Ollama unavailable:* Plain-language deterministic explanations remain visible; AI panel displays a friendly offline notice.
- **Postconditions:** `EligibilityAssessment` stored only in Streamlit session state (available for AI Assistant and PDF Report).

### UC-04: Upload and Analyze Supporting Documents
- **Linked BRs / FRs:** `BR-07`, `BR-08` / `FR-040`–`FR-047`
- **Primary Actor:** Student | **Supporting:** Ollama (optional)
- **Preconditions:** Student selected a scholarship.
- **Main Flow:**
  1. UI displays required documents for the selected scholarship.
  2. Student uploads one or more PDF files.
  3. Backend validates extension, `%PDF-` magic bytes, non-empty size, and `MAX_UPLOAD_SIZE_MB` limit (default 10 MB).
  4. Valid PDF is written to a secure temp file, selectable text extracted via PyMuPDF, and temp file immediately deleted in `finally`.
  5. Deterministic analyzer extracts document type guess and candidate fields (percentage, CGPA, income, year, etc.) from extracted text only.
  6. If Ollama is available and enabled, Llama produces a validated summary and supplementary extraction tagged `Unverified (Extracted from uploaded text)`.
  7. Student reviews and may manually adjust the detected document type or extracted values.
- **Alternate / Exception Flows:**
  - *Non-PDF / spoofed extension / oversized file:* Rejected with specific message.
  - *Scanned / image-only PDF:* Status `SCANNED_OR_EMPTY`; explains OCR is not supported in MVP and advises manual verification.
  - *Corrupted / password-protected PDF:* Status `CORRUPTED_OR_UNREADABLE` with actionable guidance.
  - *Ollama unavailable:* Heuristic text extraction & review workflow continues normally.
- **Postconditions:** Temporary files deleted; analysis summary held in ephemeral session state only.

### UC-05: Identify Missing Required Documents
- **Linked BRs / FRs:** `BR-09` / `FR-050`–`FR-052`
- **Primary Actor:** Student
- **Preconditions:** Scholarship selected (zero or more documents uploaded/analyzed).
- **Main Flow:**
  1. System retrieves required documents for the selected scholarship.
  2. System compares required document types against identified (and/or student-confirmed) uploaded documents.
  3. UI displays categorized breakdown: Required, Uploaded, Identified/Matched, Missing, Unidentified, and Requiring Manual Review.
  4. Documents whose filename matches a requirement without recognized content are **not** marked as matched.
- **Alternate Flows:**
  - *No documents uploaded:* All mandatory required documents appear under Missing.
  - *Unreadable/scanned upload:* Listed under Requiring Manual Review; corresponding required doc remains unmatched/reviewable.
- **Postconditions:** `MissingDocumentSummary` stored in session state for PDF report inclusion.

### UC-06: Ask Scholarship Questions (AI Assistant)
- **Linked BRs / FRs:** `BR-10` / `FR-060`–`FR-063`, `FR-065`
- **Primary Actor:** Student | **Supporting:** Ollama
- **Preconditions:** Student navigates to **AI Assistant**.
- **Main Flow:**
  1. Student optionally selects a scholarship context (or uses global catalogue search).
  2. Student types a question (e.g., eligibility rules, required documents, meaning of a condition, difference between two scholarships, why a criterion failed).
  3. Context builder retrieves matching scholarship records from SQLite (plus current session eligibility/document summaries if relevant).
  4. System sends grounded prompt to Ollama (`OLLAMA_BASE_URL` / `OLLAMA_MODEL`).
  5. Response is parsed and validated through Pydantic (`AIAssistantResponse`).
  6. UI displays the answer, uncertainty notes (if any), and available source URLs/verification dates.
- **Alternate / Exception Flows:**
  - *Empty / whitespace question:* Validation message prompting user to enter a question.
  - *Ollama unavailable / timeout / invalid response:* Friendly error message with suggestion to check Ollama status and model availability; non-AI pages unaffected.
  - *Question beyond available records:* AI instructed to state insufficient verified information instead of inventing rules/sources.

### UC-07: Generate and Download PDF Assessment Report
- **Linked BRs / FRs:** `BR-12` / `FR-070`–`FR-072`
- **Primary Actor:** Student
- **Preconditions:** Student completed an eligibility assessment in the current session.
- **Main Flow:**
  1. Student opens **Assessment Report** page.
  2. System assembles scholarship details, student-provided inputs, authoritative `EligibilityAssessment`, `MissingDocumentSummary` (if available), document analysis summary (if available), and AI explanation (if available).
  3. PDF report generator (`fpdf2`) renders bytes in memory.
  4. Student previews summary and clicks **Download PDF Report**.
- **Alternate / Exception Flows:**
  - *No assessment run yet:* Friendly empty state directing student to **Eligibility Checker**.
  - *PDF generation error:* Actionable error message; session data preserved so student can retry.
- **Postconditions:** PDF bytes delivered to browser download; no report permanently saved to server disk.

### UC-08: Seed / Update Scholarship Catalogue (Data Maintenance)
- **Linked BRs / FRs:** `BR-02`, `BR-13` / `FR-081`
- **Primary Actor:** Scholarship Data Maintainer
- **Preconditions:** Valid JSON seed file (`data/seed_scholarships.json`) exists.
- **Main Flow:**
  1. Maintainer updates or adds verified scholarship entries in `data/seed_scholarships.json`.
  2. Maintainer runs database initialization/seed script (`python -m src.database.seed`).
  3. Each record is validated via Pydantic models.
  4. Database layer performs idempotent upsert inside a transaction with foreign keys enabled.
- **Alternate Flows:**
  - *Schema validation error:* Script reports the exact record and invalid field and aborts/rolls back that transaction without corrupting existing data.
