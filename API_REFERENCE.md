# HTTP API Reference

**Base URL (local):** `http://127.0.0.1:8000`  
**API prefix:** `/api`  
**Interactive schema:** `/docs` (Swagger UI), `/openapi.json`  
**Authentication:** `scholarship_session` HttpOnly cookie, issued by register/login; protected routes return `401` when absent, invalid, or expired.

All routes and behaviors below describe `src/api/main.py`. JSON request models reject unknown fields. Standard FastAPI/Pydantic request validation failures return `422`.

## Endpoint index

| Method | Path | Auth | Purpose |
|---|---|---:|---|
| `GET` | `/api/health` | No | API health check |
| `POST` | `/api/auth/register` | No | Create student account and sign in |
| `POST` | `/api/auth/login` | No | Sign in |
| `GET` | `/api/auth/me` | Yes | Read current account identity |
| `POST` | `/api/auth/logout` | No | Clear cookie and in-memory workflow |
| `GET` | `/api/scholarships` | Yes | Search/filter catalogue |
| `GET` | `/api/scholarships/options` | Yes | Get catalogue filter options |
| `GET` | `/api/scholarships/{scholarship_id}` | Yes | Get one scholarship with criteria and documents |
| `POST` | `/api/eligibility/assess` | Yes | Evaluate student inputs deterministically |
| `POST` | `/api/eligibility/explain` | Yes | Request optional AI explanation of current result |
| `POST` | `/api/documents/upload?scholarship_id=…` | Yes | Upload one or more PDFs |
| `POST` | `/api/documents/confirm` | Yes | Confirm a reviewed document type |
| `POST` | `/api/assistant/ask` | Yes | Ask grounded local AI assistant |
| `GET` | `/api/assistant/health` | Yes | Check local assistant availability |
| `GET` | `/api/report/download` | Yes | Download in-memory assessment PDF |

## Authentication and session

### `GET /api/health`

No authentication. Returns `200` with `{"status":"ok"}`.

### `POST /api/auth/register`

Request:

```json
{"email":"student@example.com","password":"secure-pass-123"}
```

Returns `201` and `{"email":"student@example.com","role":"Student"}`. Sets `scholarship_session`. Duplicate email returns `409`.

### `POST /api/auth/login`

Uses the same request shape as registration. Returns `200` with email and role, and sets the session cookie. Invalid credentials return `401` with a generic message.

### `GET /api/auth/me`

Requires session cookie. Returns `200` with `{ "email": "…", "role": "Student" }`.

### `POST /api/auth/logout`

Clears the cookie and, if the session is valid, removes its process-memory workflow. Returns `200` with `{"status":"logged_out"}`; safe to call without a session.

Cookie properties: HttpOnly, SameSite=Lax, path `/`, 12-hour lifetime. `Secure` is enabled when `APP_ENV=production`.

## Scholarship catalogue

### `GET /api/scholarships`

Optional query parameters can be combined:

| Parameter | Type | Default | Meaning |
|---|---|---|---|
| `query` | string | none | Name/search query passed to catalogue service |
| `provider_type` | enum | none | `CENTRAL_GOVERNMENT`, `STATE_GOVERNMENT`, `PRIVATE`, `EDUCATIONAL_INSTITUTION` |
| `education_level` | string | none | Education-level filter |
| `state` | string | none | State/geography filter |
| `course_stream` | string | none | Course/stream filter |
| `category` | string | none | Target category filter |
| `active_only` | boolean | `true` | Exclude inactive scholarships when true |

Returns `200` with an array of scholarship summary objects. Synthetic records include `is_synthetic: true`; their visible names carry the sample label.

### `GET /api/scholarships/options`

Returns `200` with `provider_types`, `education_levels`, `states`, `courses_streams`, and `categories` sourced from the catalogue.

### `GET /api/scholarships/{scholarship_id}`

Returns `200` with one full scholarship detail object, including `criteria` and `required_documents`. Unknown IDs return `404`.

## Eligibility

### `POST /api/eligibility/assess`

Request:

```json
{
  "scholarship_id": "SYN-CENT-001",
  "student": {
    "education_level": "Undergraduate",
    "marks_percentage": 75,
    "annual_family_income": 100000,
    "age": 19
  }
}
```

`student` may contain any supported nullable fields listed in `VALIDATION_REFERENCE.md`; omitted or `null` values are unknown inputs. Returns `200` with an `EligibilityAssessment` (`overall_status`, criterion results, explanation/reason fields, timestamps and disclaimer). The Python `EligibilityEngine` determines every status. Unknown scholarship returns `404`; invalid payload returns `422`.

### `POST /api/eligibility/explain`

No body. Requires a previous assessment in this login session. Returns `200` with a validated AI explanation. Returns `409` if there is no current assessment; AI unavailable returns `503`; invalid AI response may return `502`.

## Documents

### `POST /api/documents/upload?scholarship_id=SYN-CENT-001`

Multipart form data; repeat the `files` field for multiple PDFs. Each file is limited by `MAX_UPLOAD_SIZE_MB` (default 10 MB). The filename extension, non-empty content, and PDF magic header are checked. Returns `200` containing `documents` and `missing_documents`. Invalid PDF returns `400`; too-large file returns `413`; unknown scholarship returns `404`; malformed multipart or missing required fields returns `422`.

The filename is display metadata only. Classification uses extracted content or later student confirmation. Temporary PDF files are removed after extraction; analysis and excerpt data remain only in process-memory workflow state and API response.

### `POST /api/documents/confirm`

Request:

```json
{"file_name":"income_certificate.pdf","document_type":"income_certificate"}
```

Supported types: `marksheet`, `income_certificate`, `admission_letter`, `bonafide_certificate`, `domicile_certificate`, `caste_certificate`, `disability_certificate`, `id_proof`, `other`. `unknown` cannot be confirmed. Returns `200` with refreshed missing-document summary. File not uploaded returns `404`; unsupported/unknown type returns `422`; scholarship not selected returns `409`.

## AI assistant

### `POST /api/assistant/ask`

Request:

```json
{"question":"What documents are needed?","scholarship_id":"SYN-CENT-001"}
```

`scholarship_id` is optional; when omitted, current session selection is used if present. Returns `200` with validated answer and source references. Question length must be 3–2000 characters. Ollama unavailable returns `503`; malformed upstream response may return `502`.

### `GET /api/assistant/health`

Returns `200` with availability, configured base URL/model and a health message. Requires authentication, but can report `available: false` when Ollama is offline.

## Report

### `GET /api/report/download`

Requires a completed assessment for the current selected scholarship. Returns `200`, `application/pdf`, attachment filename `scholarship-assessment.pdf`. Returns `409` if an assessment/student/scholarship is missing. PDF bytes are generated in memory.

## Error response shape

Application errors generally return JSON `{"detail":"…"}`. Input errors may include `field_errors: ["field: message"]`. Common statuses are `400` upload/content validation, `401` authentication, `404` missing resource, `409` workflow conflict/duplicate account, `413` upload too large, `422` request validation, `500` database failure, `502` invalid AI response, and `503` unavailable AI service. FastAPI-generated validation errors use its standard `detail` array.

## Minimal curl workflow

```sh
curl -i -c cookies.txt -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","password":"secure-pass-123"}' \
  http://127.0.0.1:8000/api/auth/register

curl -b cookies.txt 'http://127.0.0.1:8000/api/scholarships?active_only=true'

curl -b cookies.txt -H "Content-Type: application/json" \
  -d '{"scholarship_id":"SYN-CENT-001","student":{}}' \
  http://127.0.0.1:8000/api/eligibility/assess
```
