# Database Design

**Project:** AI-Powered Scholarship Assistant  
**Database Engine:** SQLite3 (Python built-in `sqlite3`)  
**Related Documents:** `BRD.md`, `FRD.md`, `SYSTEM_ARCHITECTURE.md`

---

## 1. Design Principles

1. **Catalogue-Only Persistence:** SQLite stores scholarship reference data only. No student accounts, login credentials, student profiles, eligibility submissions, or uploaded document contents are stored (`BRD.md` §5.2, §8.3).
2. **Referential Integrity:** Every connection executes `PRAGMA foreign_keys = ON;`.
3. **Parameterized Queries:** 100% of queries use `?` placeholders; dynamic filter clauses append fixed SQL fragments with bound parameter tuples.
4. **Provenance & Synthetic Tracking:** Every scholarship record stores `source_url`, `application_url`, `last_verified_date`, and `is_synthetic` (`0` = verified real record, `1` = synthetic sample record).
5. **Idempotent Initialization & Seeding:** Schema uses `CREATE TABLE IF NOT EXISTS`; seed loading replaces criteria/required-document children cleanly inside a transaction per scholarship ID.

---

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    SCHOLARSHIPS ||--o{ ELIGIBILITY_CRITERIA : "has rules"
    SCHOLARSHIPS ||--o{ REQUIRED_DOCUMENTS : "requires"

    SCHOLARSHIPS {
        TEXT scholarship_id PK
        TEXT name
        TEXT provider_name
        TEXT provider_type
        TEXT description
        TEXT education_levels
        TEXT eligible_states
        TEXT courses_streams
        TEXT target_categories
        TEXT amount_benefits
        TEXT start_date
        TEXT closing_date
        TEXT eligibility_summary
        TEXT official_source_url
        TEXT application_url
        TEXT last_verified_date
        INTEGER is_active
        INTEGER is_synthetic
        TEXT created_at
        TEXT updated_at
    }

    ELIGIBILITY_CRITERIA {
        INTEGER criterion_id PK
        TEXT scholarship_id FK
        TEXT field_name
        TEXT criterion_label
        TEXT operator
        TEXT expected_value
        TEXT value_type
        TEXT unit
        INTEGER is_mandatory
        TEXT explanation_template
        INTEGER display_order
    }

    REQUIRED_DOCUMENTS {
        INTEGER document_req_id PK
        TEXT scholarship_id FK
        TEXT doc_type
        TEXT doc_label
        TEXT description
        INTEGER is_mandatory
        INTEGER display_order
    }
```

---

## 3. Table Definitions

### 3.1 `scholarships`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `scholarship_id` | `TEXT` | `PRIMARY KEY` | Unique slug/ID (e.g., `SYN-CENT-001`). |
| `name` | `TEXT` | `NOT NULL` | Display name of the scholarship. |
| `provider_name` | `TEXT` | `NOT NULL` | Organization/ministry/state body/institution offering the scholarship. |
| `provider_type` | `TEXT` | `NOT NULL CHECK (...)` | One of `CENTRAL_GOVERNMENT`, `STATE_GOVERNMENT`, `PRIVATE`, `EDUCATIONAL_INSTITUTION`. |
| `description` | `TEXT` | `NOT NULL` | Overview of the scholarship. |
| `education_levels` | `TEXT` | `NOT NULL` | JSON array of education levels (e.g., `["Undergraduate", "Postgraduate"]`). |
| `eligible_states` | `TEXT` | `NOT NULL` | JSON array of state names or `["ALL"]` for Pan-India. |
| `courses_streams` | `TEXT` | `NOT NULL` | JSON array of streams/courses or `["ALL"]`. |
| `target_categories` | `TEXT` | `NOT NULL` | JSON array of categories (e.g., `["ALL"]`, `["SC", "ST", "OBC"]`). |
| `amount_benefits` | `TEXT` | `NULL` | Description of award amount/benefits (`NULL` rendered as `Not specified`). |
| `start_date` | `TEXT` | `NULL` | ISO date `YYYY-MM-DD` if known. |
| `closing_date` | `TEXT` | `NULL` | ISO date `YYYY-MM-DD` if known. |
| `eligibility_summary` | `TEXT` | `NOT NULL` | Human-readable summary of eligibility requirements. |
| `official_source_url` | `TEXT` | `NULL` | Official information source URL. |
| `application_url` | `TEXT` | `NULL` | Official application portal URL. |
| `last_verified_date` | `TEXT` | `NULL` | ISO date `YYYY-MM-DD` when the record was last verified. |
| `is_active` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))` | `1` = active, `0` = inactive/closed. |
| `is_synthetic` | `INTEGER` | `NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1))` | `1` = synthetic sample record for dev/testing, `0` = verified record. |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601 timestamp. |
| `updated_at` | `TEXT` | `NOT NULL` | UTC ISO-8601 timestamp. |

### 3.2 `eligibility_criteria`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `criterion_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique row identifier. |
| `scholarship_id` | `TEXT` | `NOT NULL REFERENCES scholarships(scholarship_id) ON DELETE CASCADE` | Owning scholarship. |
| `field_name` | `TEXT` | `NOT NULL` | Maps directly to a field on `StudentProfileInput` (e.g., `annual_family_income`, `marks_percentage`, `domicile_state`, `education_level`, `category`, `gender`, `disability_status`, `minority_status`, `age`, `course_stream`, `institution_type`, `cgpa`, `academic_year`). |
| `criterion_label` | `TEXT` | `NOT NULL` | Student-friendly title (e.g., `Annual Family Income`). |
| `operator` | `TEXT` | `NOT NULL CHECK (...)` | One of `eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `in`, `not_in`, `range`, `bool`, `contains`. |
| `expected_value` | `TEXT` | `NOT NULL` | JSON-encoded rule operand (e.g., `250000`, `["SC","ST"]`, `{"min": 17, "max": 25}`). |
| `value_type` | `TEXT` | `NOT NULL CHECK (...)` | One of `number`, `integer`, `string`, `boolean`, `list`, `range`. |
| `unit` | `TEXT` | `NULL` | Optional unit for display (e.g., `INR`, `%`, `CGPA`, `years`). |
| `is_mandatory` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK (is_mandatory IN (0, 1))` | `1` = mandatory rule affecting overall eligibility; `0` = optional/preferred note. |
| `explanation_template` | `TEXT` | `NULL` | Optional plain-language description of why this criterion matters. |
| `display_order` | `INTEGER` | `NOT NULL DEFAULT 0` | Sort order in UI and PDF report. |

### 3.3 `required_documents`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `document_req_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique row identifier. |
| `scholarship_id` | `TEXT` | `NOT NULL REFERENCES scholarships(scholarship_id) ON DELETE CASCADE` | Owning scholarship. |
| `doc_type` | `TEXT` | `NOT NULL CHECK (...)` | Normalized key: `marksheet`, `income_certificate`, `admission_letter`, `bonafide_certificate`, `domicile_certificate`, `caste_certificate`, `disability_certificate`, `id_proof`, `other`. |
| `doc_label` | `TEXT` | `NOT NULL` | Human-readable name (e.g., `Annual Family Income Certificate`). |
| `description` | `TEXT` | `NULL` | Additional guidance (e.g., issuing authority note). |
| `is_mandatory` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK (is_mandatory IN (0, 1))` | `1` = mandatory, `0` = optional/conditional. |
| `display_order` | `INTEGER` | `NOT NULL DEFAULT 0` | Sort order in UI and PDF report. |

---

## 4. Indexes

```sql
CREATE INDEX IF NOT EXISTS idx_scholarships_provider_type ON scholarships(provider_type);
CREATE INDEX IF NOT EXISTS idx_scholarships_is_active ON scholarships(is_active);
CREATE INDEX IF NOT EXISTS idx_scholarships_name ON scholarships(name);
CREATE INDEX IF NOT EXISTS idx_criteria_scholarship_id ON eligibility_criteria(scholarship_id);
CREATE INDEX IF NOT EXISTS idx_req_docs_scholarship_id ON required_documents(scholarship_id);
```

---

## 5. Seed Data Policy

- Seed file location: `data/seed_scholarships.json`.
- Initial MVP seed data contains **8 clearly labeled synthetic sample scholarships** (`is_synthetic: true`):
  - Central Government (`CENTRAL_GOVERNMENT`): 2 sample records
  - State Government (`STATE_GOVERNMENT`): 2 sample records (Maharashtra, Karnataka)
  - Private (`PRIVATE`): 3 sample records (including missing dates/URL and 1 inactive record with zero criteria)
  - Educational Institution (`EDUCATIONAL_INSTITUTION`, included only as actual scholarship sponsor): 1 sample record
- Sample records are intentionally designed to exercise boundary values (income caps, percentage & CGPA thresholds, age ranges, domicile checks, category/minority/disability conditions, optional criteria, missing/not-specified dates, and one inactive scholarship) so every workflow and edge case can be thoroughly tested without inventing real scholarship claims.
- Every synthetic record displays `[SAMPLE / SYNTHETIC]` in UI and PDF reports and uses non-misleading placeholder/unavailable URLs.

---

## 6. JSON Array Filtering Approach

For MVP scale (tens to low thousands of scholarship records), filtering `education_levels`, `eligible_states`, `courses_streams`, and `target_categories` works reliably via SQLite filtering for scalar columns (`name`, `provider_type`, `is_active`) combined with safe JSON-array matching in Python repository logic (avoiding brittle SQL `LIKE` false positives and remaining compatible across all SQLite builds).
