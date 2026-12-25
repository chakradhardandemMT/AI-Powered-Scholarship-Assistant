# Validation Reference

This document records validation implemented in the current code. The authoritative code locations are `src/api/schemas.py`, `src/models/student.py`, `src/models/scholarship.py`, `src/documents/file_validator.py`, and `src/services/assessment_service.py`.

## Request-level rules

| Model | Rules |
|---|---|
| `Credentials` | Extra fields forbidden; strings trimmed; email 5–254 characters and must match a basic `local@domain.suffix` pattern; email normalized to lowercase; password 8–128 characters. |
| `EligibilityRequest` | Extra fields forbidden; `scholarship_id` 2–64 characters; `student` must validate as `StudentProfileInput`. |
| `AssistantRequest` | Extra fields forbidden; strings trimmed; question 3–2000 characters; optional scholarship ID at most 64 characters. |
| `ConfirmDocumentRequest` | Extra fields forbidden; strings trimmed; filename 1–255 characters; document type 1–64 characters and then checked against supported document enum values by route. |

## Student eligibility fields

All fields are optional/nullable, and extra keys are rejected. Empty strings for the listed text attributes become `null`. Numeric limits are inclusive.

| Field | Type | Validation |
|---|---|---|
| `age` | integer or null | 0–120 |
| `date_of_birth` | ISO date or null | Cannot be in the future; exact completed age can be derived when age is absent. |
| `domicile_state` | string or null | Maximum 100 characters |
| `gender` | string or null | Maximum 40 characters |
| `category` | string or null | Maximum 40 characters |
| `minority_status` | boolean or null | Boolean value |
| `disability_status` | boolean or null | Boolean value |
| `education_level` | string or null | Maximum 80 characters |
| `course_stream` | string or null | Maximum 120 characters |
| `academic_year` | integer or null | 1–10 |
| `marks_percentage` | number or null | 0–100 |
| `cgpa` | number or null | 0–10 |
| `previous_exam_percentage` | number or null | 0–100 |
| `institution_type` | string or null | Maximum 80 characters |
| `annual_family_income` | number or null | ₹0–₹1,000,000,000 |
| `income_category` | string or null | Maximum 60 characters |

The currently defined UI choice constants for state/UT, education level, gender, category, institution type and income category are in `src/models/student.py`. The Pydantic model currently enforces length/type constraints for these string values; it does not restrict them to those constants. Do not document these constants as hard API enum restrictions.

Missing values remain missing. `EligibilityEngine` maps insufficient information to criterion `UNKNOWN` and the overall outcome to `NEEDS_REVIEW` when appropriate. No CGPA/percentage conversion is performed.

## Scholarship/domain model checks

`src/models/scholarship.py` and related domain models enforce, among other constraints:

- Scholarship IDs 2–64 chars; names 2–240; provider name 2–200; descriptions and eligibility summaries 5–2000 chars.
- Required categorical arrays must contain at least one non-blank item.
- Provider type, criterion fields/operators/value types, document types and assessment statuses use enums.
- Criterion `in`/`not_in` needs a non-empty list; `range` needs `min` and/or `max` and cannot reverse bounds; `bool` needs a boolean; numeric comparisons need numeric expectations.
- A closing date cannot precede a start date.

Seed records are validated through Pydantic before database writes. SQL operations use parameterized queries.

## PDF upload validation

`validate_pdf_upload` in `src/documents/file_validator.py` applies these checks in order:

1. Reduce the supplied name to a display filename (directory path components are stripped); never use that name as a filesystem path.
2. Require a case-insensitive `.pdf` suffix.
3. Reject empty bytes.
4. Reject files larger than the configured per-file maximum (`MAX_UPLOAD_SIZE_MB`, default 10 MiB).
5. Require `%PDF-` in the first 16 bytes.

PyMuPDF then extracts selectable text from a temporary file that is removed in `finally`. Extracted text below `MIN_EXTRACTED_TEXT_CHARS` (default 20) is marked for manual review. No OCR or authenticity verification is performed. The API also reads no more than limit + 1 bytes before passing content to the document service.

## Document confirmation

The API accepts a `document_type` only when it is one of the `DocumentType` values, and disallows `unknown` as a confirmation. The named file must already be present in the current login workflow. This is an explicit student confirmation step; filenames alone never count as content identification.

## Eligibility authority and errors

Pydantic performs request shape/type/range validation before the route invokes the assessment service. `EligibilityEngine` alone evaluates scholarship rules. Missing or scale-mismatched values are `UNKNOWN`; AI explanations are downstream text and cannot mutate the assessment. FastAPI request validation normally returns `422`. Typed application validation errors are converted to a safe user-facing message and may include `field_errors`.

## Extension points

When adding a field or constraint, update all relevant layers together: the Pydantic model, frontend form and types, API examples, validation tests, and this reference. Keep optional fields nullable so students are not forced to guess. Do not add automatic academic-scale conversions or trust upload names as proof of document contents.
