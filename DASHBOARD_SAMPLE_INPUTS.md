# Dashboard Sample Inputs (5 Verified Test Cases)

> **Important:** All scholarship records currently loaded in `data/scholarships.db` are marked **`[SAMPLE / SYNTHETIC]`** for development and testing only. They do **not** represent real live scholarship schemes. No student inputs are saved permanently — everything stays in session memory only.

How to run the dashboard (if it isn't already running):

```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

These 5 samples are verified directly against the current `data/scholarships.db` records and the authoritative Python `EligibilityEngine`. They cover:
- All 3 primary provider types (`Central Government`, `State Government`, `Private`)
- All 3 overall eligibility outcomes (`LIKELY_ELIGIBLE`, `NOT_ELIGIBLE`, `NEEDS_REVIEW`)
- Special guardrails (optional preference criteria, strict `<` income boundary, and no CGPA ↔ percentage conversion)

---

## Quick Summary Table

| # | Scholarship ID | Provider Type | Sample Goal | Expected Overall Result |
|---|---|---|---|---|
| 1 | `SYN-CENT-001` | Central Government | Eligible UG student (optional preference set to `No`) | **`LIKELY_ELIGIBLE`** |
| 2 | `SYN-STAT-001` | State Government | Eligible Maharashtra OBC student | **`LIKELY_ELIGIBLE`** |
| 3 | `SYN-PRIV-001` | Private | Eligible STEM student in Government college | **`LIKELY_ELIGIBLE`** |
| 4 | `SYN-STAT-002` | State Government | Strict `<` income boundary fail (`350000` vs `< 350000`) | **`NOT_ELIGIBLE`** |
| 5 | `SYN-PRIV-002` | Private | Only percentage entered for a CGPA-based rule | **`NEEDS_REVIEW`** *(see tip for `LIKELY_ELIGIBLE`)* |

---

## Sample 1 — `[SAMPLE]` National Merit-cum-Means Undergraduate Scholarship (`SYN-CENT-001`)

### Step A: Scholarship Explorer (`🔍 Scholarship Explorer`)
| Input Box | What to Type / Select |
|---|---|
| **Search by scholarship or provider name** | `National Merit-cum-Means` |
| **Provider Type** | `Central Government` |
| **Education Level** | `Undergraduate` |
| **State / Coverage** | `All` |
| **Course / Stream** | `All` |
| **Target Category** | `All` |
| **Active scholarships only** | Checked |

Click **View Details** → **✅ Check My Eligibility**.

### Step B: Eligibility Checker (`✅ Eligibility Checker`)
| Input Box (Exact Label) | What to Type / Select |
|---|---|
| **Current Education Level** | `Undergraduate` |
| **Marks Percentage (0–100, leave blank if you only have CGPA)** | `78.5` |
| **Annual Family Income in INR (leave blank if unknown)** | `200000` |
| **Age (years, leave blank if unknown)** | `20` |
| **Person with Disability Status** | `No` |
| **Optional: CGPA (Note — NOT auto-converted to percentage)** | *(leave blank)* |

Click **Evaluate Preliminary Eligibility**.

### Expected Output
- **Overall Result:** **`LIKELY_ELIGIBLE`** — *All 4 mandatory criteria appear satisfied based on your inputs.*
- **Criterion Breakdown:**
  - `Current Education Level`: **MET** (`Undergraduate` vs `one of Undergraduate`) — Mandatory
  - `Minimum Academic Percentage`: **MET** (`78.5 %` vs `>= 60 %`) — Mandatory
  - `Maximum Annual Family Income`: **MET** (`₹2,00,000` vs `<= ₹2,50,000`) — Mandatory
  - `Applicant Age Range`: **MET** (`20 years` vs `between 17 to 25 years`) — Mandatory
  - `Disability Preference (Optional)`: **NOT_MET** (`No` vs `must be Yes`) — **Optional** (does **not** fail eligibility)
- **Required Documents (for Document Analyzer):** Latest Academic Marksheet, Annual Family Income Certificate, Bonafide Student Certificate *(Mandatory)*; Disability Certificate *(Optional)*.

---

## Sample 2 — `[SAMPLE]` Maharashtra Technical Education Assistance Grant (`SYN-STAT-001`)

### Step A: Scholarship Explorer (`🔍 Scholarship Explorer`)
| Input Box | What to Type / Select |
|---|---|
| **Search by scholarship or provider name** | `Maharashtra Technical` |
| **Provider Type** | `State Government` |
| **Education Level** | `Undergraduate` |
| **State / Coverage** | `Maharashtra` |
| **Course / Stream** | `Engineering` |
| **Target Category** | `OBC` |
| **Active scholarships only** | Checked |

Click **View Details** → **✅ Check My Eligibility**.

### Step B: Eligibility Checker (`✅ Eligibility Checker`)
| Input Box (Exact Label) | What to Type / Select |
|---|---|
| **State of Domicile** | `Maharashtra` |
| **Current Education Level** | `Undergraduate` |
| **Category** | `OBC` |
| **Previous Qualifying Exam Percentage (0–100)** | `72.0` |
| **Annual Family Income in INR (leave blank if unknown)** | `350000` |

Click **Evaluate Preliminary Eligibility**.

### Expected Output
- **Overall Result:** **`LIKELY_ELIGIBLE`** — *All 5 mandatory criteria appear satisfied based on your inputs.*
- **Criterion Breakdown:**
  - `State of Domicile`: **MET** (`Maharashtra` vs `= Maharashtra`) — Mandatory
  - `Education Level`: **MET** (`Undergraduate` vs `one of Diploma, Undergraduate`) — Mandatory
  - `Eligible Category`: **MET** (`OBC` vs `one of OBC, SC, ST, EWS`) — Mandatory
  - `Previous Exam Minimum Percentage`: **MET** (`72.0 %` vs `>= 50 %`) — Mandatory
  - `Maximum Annual Family Income`: **MET** (`₹3,50,000` vs `<= ₹4,00,000`) — Mandatory
- **Required Documents (for Document Analyzer):** Maharashtra Domicile Certificate, Caste / Category Certificate, Income Certificate, Previous Qualifying Exam Marksheet *(all Mandatory)*.

---

## Sample 3 — `[SAMPLE]` Apex Foundation STEM Merit Award (`SYN-PRIV-001`)

### Step A: Scholarship Explorer (`🔍 Scholarship Explorer`)
| Input Box | What to Type / Select |
|---|---|
| **Search by scholarship or provider name** | `Apex Foundation` |
| **Provider Type** | `Private` |
| **Education Level** | `Undergraduate` |
| **State / Coverage** | `All` |
| **Course / Stream** | `Computer Science` |
| **Target Category** | `All` |
| **Active scholarships only** | Checked |

Click **View Details** → **✅ Check My Eligibility**.

### Step B: Eligibility Checker (`✅ Eligibility Checker`)
| Input Box (Exact Label) | What to Type / Select |
|---|---|
| **Course / Stream (leave blank if unsure)** | `Computer Science` |
| **Institution Type** | `Government` |
| **Marks Percentage (0–100, leave blank if you only have CGPA)** | `84.0` |
| **Annual Family Income in INR (leave blank if unknown)** | `450000` |
| **Optional: CGPA (Note — NOT auto-converted to percentage)** | *(leave blank)* |

Click **Evaluate Preliminary Eligibility**.

> **Note:** For `Course / Stream`, enter `Engineering`, `Science`, or `Computer Science` (case-insensitive).

### Expected Output
- **Overall Result:** **`LIKELY_ELIGIBLE`** — *All 4 mandatory criteria appear satisfied based on your inputs.*
- **Criterion Breakdown:**
  - `Eligible Course / Stream`: **MET** (`Computer Science` vs `one of Engineering, Science, Computer Science`) — Mandatory
  - `Institution Type`: **MET** (`Government` vs `one of Government, Government-Aided`) — Mandatory
  - `Minimum Marks Percentage`: **MET** (`84.0 %` vs `>= 75 %`) — Mandatory
  - `Maximum Annual Family Income`: **MET** (`₹4,50,000` vs `<= ₹6,00,000`) — Mandatory
- **Required Documents (for Document Analyzer):** Institution Admission Letter, Academic Marksheet, Income Certificate *(all Mandatory)*.

---

## Sample 4 — `[SAMPLE]` Karnataka Women in Higher Education Support (`SYN-STAT-002`)

This sample tests a **strict less-than (`<`) income rule** — entering exactly `350000` fails because income must be strictly below ₹3,50,000.

### Step A: Scholarship Explorer (`🔍 Scholarship Explorer`)
| Input Box | What to Type / Select |
|---|---|
| **Search by scholarship or provider name** | `Karnataka Women` |
| **Provider Type** | `State Government` |
| **Education Level** | `Undergraduate` |
| **State / Coverage** | `Karnataka` |
| **Course / Stream** | `All` |
| **Target Category** | `All` |
| **Active scholarships only** | Checked |

Click **View Details** → **✅ Check My Eligibility**.

### Step B: Eligibility Checker (`✅ Eligibility Checker`)
| Input Box (Exact Label) | What to Type / Select |
|---|---|
| **State of Domicile** | `Karnataka` |
| **Gender** | `Female` |
| **Marks Percentage (0–100, leave blank if you only have CGPA)** | `68.0` |
| **Annual Family Income in INR (leave blank if unknown)** | `350000` |
| **Optional: CGPA (Note — NOT auto-converted to percentage)** | *(leave blank)* |

Click **Evaluate Preliminary Eligibility**.

### Expected Output
- **Overall Result:** **`NOT_ELIGIBLE`** — *1 mandatory criterion was not met.*
- **Criterion Breakdown:**
  - `State of Domicile`: **MET** (`Karnataka` vs `= Karnataka`) — Mandatory
  - `Gender`: **MET** (`Female` vs `= Female`) — Mandatory
  - `Minimum Marks Percentage`: **MET** (`68.0 %` vs `>= 65 %`) — Mandatory
  - `Annual Family Income Limit (Strict)`: **NOT_MET** (`₹3,50,000` vs `< ₹3,50,000`) — Mandatory
- **Try flipping it to `LIKELY_ELIGIBLE`:** Change `Annual Family Income in INR` from `350000` to `349999` and re-evaluate.
- **Required Documents (for Document Analyzer):** Karnataka Domicile Certificate, Academic Marksheet, Income Certificate *(Mandatory)*; Identity Proof *(Optional)*.

---

## Sample 5 — `[SAMPLE]` Horizon Trust Postgraduate CGPA Fellowship (`SYN-PRIV-002`)

This sample tests the **no auto-conversion guardrail**: the scholarship requires CGPA, so providing only a percentage returns **`UNKNOWN` → `NEEDS_REVIEW`**.

### Step A: Scholarship Explorer (`🔍 Scholarship Explorer`)
| Input Box | What to Type / Select |
|---|---|
| **Search by scholarship or provider name** | `Horizon Trust` |
| **Provider Type** | `Private` |
| **Education Level** | `Postgraduate` |
| **State / Coverage** | `All` |
| **Course / Stream** | `All` |
| **Target Category** | `All` |
| **Active scholarships only** | Checked |

Click **View Details** → **✅ Check My Eligibility**.

### Step B: Eligibility Checker (`✅ Eligibility Checker`)
| Input Box (Exact Label) | What to Type / Select |
|---|---|
| **Current Education Level** | `Postgraduate` |
| **CGPA (10-point scale, leave blank if you only have percentage)** | *(leave blank)* |
| **Current Academic Year (1–10)** | `1` |
| **Optional: Marks Percentage (Note — NOT auto-converted to CGPA)** | `82` |

Click **Evaluate Preliminary Eligibility**.

### Expected Output
- **Overall Result:** **`NEEDS_REVIEW`** — *No mandatory criteria failed, but 1 mandatory criterion could not be confirmed from the details provided.*
- **Criterion Breakdown:**
  - `Education Level`: **MET** (`Postgraduate` vs `= Postgraduate`) — Mandatory
  - `Minimum CGPA (10-point scale)`: **UNKNOWN** (`Not provided` vs `>= 7.5 CGPA`) — Mandatory
  - `Maximum Academic Year`: **MET** (`1 year` vs `<= 2 year`) — Mandatory
- **Try flipping it to `LIKELY_ELIGIBLE`:** Type `8.4` into **CGPA (10-point scale, leave blank if you only have percentage)** and leave the optional percentage box blank, then re-evaluate.
- **Required Documents (for Document Analyzer):** CGPA Grade Sheet / Marksheet, Bonafide Certificate *(both Mandatory)*.

---

## Notes on Other Records in the Repo

- Also currently in `data/scholarships.db`:
  - `SYN-CENT-002` — `[SAMPLE] Central Minority Inclusive Postgraduate Fellowship` (Active)
  - `SYN-INST-001` — `[SAMPLE] Deccan Institute Research Tuition Waiver` (Active, direct institution sponsor)
  - `SYN-PRIV-003` — `[SAMPLE] Legacy Scholars Archive Grant (Inactive)` (uncheck **Active scholarships only** in Explorer to see it; has no structured criteria, so it always returns `NEEDS_REVIEW`)
- `data/seed_scholarships.json` also contains 5 newer synthetic records (`SYN-ADD-001` through `SYN-ADD-005`) that are **not** loaded into `data/scholarships.db` automatically because seeding only runs when the DB is empty. To load them, run:
  ```powershell
  .\.venv\Scripts\python.exe -m src.database.seed
  ```
