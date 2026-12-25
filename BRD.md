# BUSINESS REQUIREMENTS DOCUMENT (BRD)

# Project: AI-Powered Scholarship Assistant

**Version:** 1.0  
**Project Type:** AI-Powered Web Application  
**Target Geography:** India  
**Primary Users:** Students  
**Document Status:** Approved Requirements Baseline for Technical Design

---

# 1. PROJECT OVERVIEW

The AI-Powered Scholarship Assistant is a student-focused web application designed to help students in India discover scholarships, understand eligibility requirements, check their preliminary eligibility, analyze supporting documents and receive AI-powered assistance.

The application will cover scholarships offered by:

- Central Government.
- State Governments.
- Private organizations and foundations.
- Educational institutions and other private scholarship providers.

Students will be able to use the application without creating an account or logging in.

The application will combine Python-based eligibility checking with an AI assistant powered by Llama through Ollama.

Python will handle eligibility calculations and business rules. The LLM will help students understand scholarship information, summarize documents and answer questions.

The application will provide preliminary guidance and will not make official scholarship approval or rejection decisions.

# 2. PROBLEM STATEMENT

Students often face difficulties when searching for scholarships because:

- Scholarship information is spread across multiple websites.
- Eligibility requirements differ between scholarship providers.
- Students may not understand complicated eligibility conditions.
- Students may be unaware of mandatory supporting documents.
- Students may not know whether they satisfy scholarship requirements.
- Scholarship notifications and application instructions can be difficult to understand.
- Students may struggle to identify missing documents before applying.

Students need a single platform where they can explore scholarships, understand requirements, evaluate their preliminary eligibility and receive assistance.

# 3. PROJECT OBJECTIVES

The main objectives are:

1. Provide a centralized platform to explore Indian scholarships.
2. Support Central Government, State Government and private scholarships.
3. Allow students to search and filter scholarships.
4. Display scholarship descriptions and eligibility requirements.
5. Provide preliminary eligibility checking.
6. Identify failed or unknown eligibility criteria.
7. Allow students to upload supporting documents.
8. Extract and analyze relevant document information.
9. Identify potentially missing required documents.
10. Provide an AI-powered scholarship question-answering assistant.
11. Generate downloadable scholarship assessment reports.
12. Reduce the effort required to understand scholarship requirements.

# 4. TARGET USERS

## 4.1 Students

Students are the primary users of the application.

They can:

- Explore scholarships.
- Search scholarships by category, education level, state and provider.
- View scholarship information.
- Understand eligibility criteria.
- Enter their academic and personal information.
- Check preliminary eligibility.
- Upload supporting documents.
- Identify potentially missing documents.
- Ask scholarship-related questions.
- Download assessment reports.

## 4.2 Scholarship Data Maintainer

Scholarship information must be maintained using verified records.

For the MVP, scholarship records will be provided through structured seed data or supported data files and stored in SQLite.

There is no requirement for a public administrator dashboard or scholarship-provider login.

# 5. PROJECT SCOPE

## 5.1 In Scope

The application must include:

1. Student-facing home page.
2. Scholarship explorer.
3. Scholarship search and filtering.
4. Scholarship details.
5. Eligibility checker.
6. Student information validation.
7. Document upload and analysis.
8. Missing document identification.
9. AI scholarship assistant.
10. AI-generated explanations.
11. Assessment report generation.
12. Downloadable reports.
13. Scholarship source information.
14. Basic error handling and privacy controls.

## 5.2 Out of Scope

The following features are not required in the MVP:

- Student registration and login.
- Permanent student profiles.
- College or university dashboards.
- Scholarship administrator dashboards.
- Scholarship provider accounts.
- Official scholarship approval or rejection.
- Direct submission of scholarship applications.
- Online payment processing.
- Direct integration with government scholarship application portals.
- Automatic verification of government certificates.
- Automated scholarship application submission.
- Cloud-based AI services.
- Permanent storage of uploaded personal documents.

# 6. FUNCTIONAL BUSINESS REQUIREMENTS

## BR-01: Home Page

The application must provide a home page explaining:

- Project purpose.
- Available features.
- Supported scholarship categories.
- How students can use the application.
- Preliminary assessment disclaimer.

Students must be able to navigate to the scholarship explorer and other features.

## BR-02: Scholarship Explorer

The application must provide a centralized scholarship catalogue.

It must support:

- Central Government scholarships.
- State Government scholarships.
- Private scholarships.

Students must be able to browse available scholarship records.

Each scholarship record should contain, where available:

- Scholarship ID.
- Scholarship name.
- Provider name.
- Provider type.
- Description.
- Education level.
- Eligible states or geographical coverage.
- Course or stream.
- Scholarship amount or benefits.
- Application start date.
- Application closing date.
- Eligibility summary.
- Required documents.
- Official source URL.
- Application URL.
- Last verified date.
- Active or inactive status.

The application must not invent scholarship details.

If information is unavailable, it must be displayed as unavailable or not specified.

## BR-03: Scholarship Search and Filtering

Students must be able to search scholarships using relevant information.

Search and filtering options should include:

- Scholarship name.
- Provider type.
- Education level.
- State.
- Course or stream.
- Category, where applicable.
- Active scholarship status.

Students should be able to combine relevant filters.

## BR-04: Scholarship Details

When a student selects a scholarship, the application must display its complete available information.

The details page should contain:

- Scholarship description.
- Provider information.
- Eligibility requirements.
- Financial benefits.
- Required documents.
- Application dates, when available.
- Official scholarship website.
- Application link.
- Last verified date.

Students must be able to navigate to the official application website.

## BR-05: Student Information Collection

The application must collect the information required to evaluate the selected scholarship.

Possible information includes:

### Personal and demographic information

- Age or date of birth.
- State of domicile.
- Gender, if relevant to the scholarship.
- Category, if relevant to the scholarship.
- Minority status, if relevant to the scholarship.
- Disability status, if relevant to the scholarship.

### Academic information

- Current education level.
- Course or stream.
- Academic year.
- Marks or percentage.
- CGPA, where applicable.
- Previous examination results.
- Institution type, where applicable.

### Financial information

- Annual family income.
- Income category, where applicable.

The application must collect only information relevant to the selected scholarship.

Sensitive or optional information must not be required unless the scholarship criteria need it.

Students must not be required to create an account.

## BR-06: Eligibility Checker

The application must provide a preliminary eligibility checker.

Workflow:

1. Student selects a scholarship.
2. Application retrieves its eligibility requirements.
3. Student enters the required information.
4. Application validates the input.
5. Python eligibility engine evaluates the criteria.
6. Application displays criterion-wise results.
7. Application displays the overall preliminary assessment.

Each criterion must receive one of these statuses:

- MET.
- NOT_MET.
- UNKNOWN.

The overall assessment must use:

- LIKELY_ELIGIBLE.
- NOT_ELIGIBLE.
- NEEDS_REVIEW.

Business rules:

- If any mandatory criterion is NOT_MET, the overall result must be NOT_ELIGIBLE.
- If no mandatory criterion fails but one or more mandatory criteria are UNKNOWN, the result must be NEEDS_REVIEW.
- If all mandatory criteria are MET, the result can be LIKELY_ELIGIBLE.
- Missing information must never automatically be treated as satisfying a criterion.
- Boundary values must be evaluated according to the actual scholarship rule.
- Unknown or unavailable scholarship rules must not be invented.

The application must explain why each criterion passed, failed or requires review.

## BR-07: Document Upload

Students must be able to upload supporting documents for analysis.

Initial MVP support:

- PDF documents with selectable text.

Expected document types may include:

- Academic marksheets.
- Income certificates.
- Admission letters.
- Bonafide certificates.
- Domicile certificates.
- Caste certificates, where applicable.
- Disability certificates, where applicable.
- Other scholarship-related supporting documents.

The application must:

- Validate uploaded file type.
- Enforce a configurable maximum upload size.
- Display upload and processing status.
- Extract selectable text from PDFs.
- Handle invalid and unreadable documents.
- Inform students when scanned PDFs cannot be processed using the available text extraction method.

The initial maximum upload size should be 10 MB per file.

Uploaded personal documents must be stored temporarily and deleted after processing or when the relevant session ends, subject to technical limitations.

## BR-08: Document Analysis

The application must analyze extracted document text using the AI integration where appropriate.

It should attempt to:

- Identify the document type.
- Extract relevant information.
- Identify academic or financial details.
- Summarize document contents.
- Identify information that may be relevant to scholarship requirements.
- Identify potentially missing required documents.

The application must clearly distinguish extracted information from verified information.

The application must not claim that a document is authentic or officially verified.

Students must be able to review extracted information and correct errors.

## BR-09: Missing Document Identification

The application must compare the selected scholarship's required document list with the documents supplied by the student.

It must display:

- Required documents.
- Uploaded documents.
- Identified documents.
- Missing documents.
- Documents that could not be identified.
- Documents requiring manual review.

The application must not assume that an uploaded document is valid merely because its filename matches a required document.

## BR-10: AI Scholarship Assistant

The application must provide an AI-powered question-answering interface.

Students should be able to ask questions such as:

- Which scholarships are available for undergraduate students?
- What are the eligibility requirements?
- What documents are required?
- Why did I fail an eligibility criterion?
- What does this scholarship condition mean?
- What should I check before applying?
- What is the difference between two scholarships?

The assistant must use relevant scholarship information stored in the database and relevant supplied document content.

AI responses must:

- Be understandable to students.
- Use available information as context.
- Identify uncertainty.
- Avoid inventing eligibility rules.
- Provide source references when available.
- Avoid presenting preliminary guidance as official decisions.

## BR-11: AI Explanation of Eligibility

After Python evaluates eligibility, the AI assistant may explain the results in simple language.

For example:

- Which requirements the student satisfies.
- Which requirements the student does not satisfy.
- Which requirements need additional information.
- Why a particular condition matters.

The AI assistant must not change, override or independently calculate the final eligibility status.

Python remains the authoritative eligibility engine.

## BR-12: Assessment Report

The application must generate a downloadable assessment report.

The report should include:

1. Assessment date.
2. Selected scholarship details.
3. Relevant student-provided information.
4. Overall preliminary eligibility status.
5. Criterion-wise evaluation.
6. Failed criteria.
7. Unknown criteria.
8. Missing required documents.
9. Document analysis summary, where available.
10. Explanations.
11. Scholarship source URL.
12. Last verified date.
13. Preliminary assessment disclaimer.

The report must be downloadable as a PDF.

The report must not be described as an official scholarship approval or rejection.

## BR-13: User-Friendly Error Handling

The application must handle:

- Invalid student inputs.
- Missing mandatory fields.
- Invalid file uploads.
- Unreadable documents.
- Database connection errors.
- Missing scholarship information.
- Ollama connection failures.
- AI response errors.
- Report generation errors.

Error messages must be understandable and actionable.

# 7. BUSINESS RULES

The following business rules apply throughout the application.

1. Students can access the application without login.
2. No permanent student profile is required.
3. Eligibility decisions must be made by Python business logic.
4. Llama is responsible for explanations, summaries and question answering.
5. The AI must not override eligibility engine results.
6. Missing eligibility information must be treated as UNKNOWN.
7. Scholarship information must not be fabricated.
8. Scholarship source information must be retained wherever available.
9. Preliminary eligibility is not an official scholarship decision.
10. Uploaded personal documents must not be permanently retained by default.
11. Only relevant student information should be collected.
12. If a scholarship criterion is unclear, the result must indicate that manual verification is required.
13. Students must be directed to official scholarship application sources for final information.

# 8. NON-FUNCTIONAL REQUIREMENTS

## 8.1 Usability

- The application must have a simple and student-friendly interface.
- Navigation must be understandable.
- Results must be displayed clearly.
- Technical explanations must be converted into simple language where possible.

## 8.2 Performance

- Scholarship browsing should not require an LLM response.
- Database queries should be efficient.
- Eligibility checking should run locally through Python.
- AI processing delays must be communicated to students.

## 8.3 Security and Privacy

- No student authentication is required in the MVP.
- Do not permanently store student personal information unnecessarily.
- Uploaded documents must use temporary storage.
- Validate file types and sizes.
- Use safe database queries.
- Do not expose sensitive document content unnecessarily.
- Keep local AI configuration outside source code using environment configuration.

## 8.4 Reliability

- Core application functionality must work without Ollama.
- AI failures must not prevent scholarship browsing or Python-based eligibility checking.
- Database and file-processing errors must be handled appropriately.

## 8.5 Maintainability

- The application must use modular architecture.
- Business logic must be separated from UI logic.
- Database operations must be separated from business logic.
- AI integration must be isolated in its own module.
- Important functionality must have automated tests.

# 9. TECHNOLOGY PREFERENCES

The preferred technology stack is:

| Component | Technology |
|---|---|
| Programming language | Python |
| Frontend | Streamlit |
| Data validation | Pydantic v2 |
| Database | SQLite3 |
| AI integration | Llama through Ollama |
| PDF text extraction | PyMuPDF |
| Testing | Pytest |
| Configuration | Environment variables |
| Version control | Git |

Additional requirements:

- Use Python 3.11 or a compatible supported version.
- Use Python's built-in sqlite3 module.
- Use local Ollama for LLM inference.
- Use a configurable Ollama base URL.
- Use a configurable model name, with llama3.2:3b as the initial default.
- Use http://localhost:11434 as the default Ollama base URL.

Avoid unnecessary frameworks and dependencies.

Do not introduce FastAPI, LangChain, ChromaDB, vector databases or cloud AI unless a documented requirement justifies them and approval is obtained.

The Streamlit application should communicate with internal Python services. A separate HTTP API server is not required for the MVP.

# 10. SCHOLARSHIP DATA REQUIREMENTS

The scholarship catalogue must support records from:

- Central Government.
- State Governments.
- Private organizations and foundations.
- Educational institutions.

Each scholarship should have a structured record containing available information about:

- Scholarship identity.
- Provider.
- Provider category.
- Eligibility criteria.
- Required documents.
- Benefits.
- Geographical coverage.
- Application dates.
- Official source.
- Application URL.
- Verification date.

Scholarship records should be stored in SQLite.

For initial development, clearly labelled synthetic sample records may be used to test application functionality.

Synthetic records must never be presented as real scholarships.

Real scholarship information must be based on verified official or provider sources.

The application must make it possible to add and update scholarship records through structured seed files or a documented data-maintenance process.

The MVP does not require a public administrator interface.

# 11. SYSTEM WORKFLOWS

## 11.1 Scholarship Discovery Workflow

1. Student opens the application.
2. Student navigates to Scholarship Explorer.
3. Application retrieves scholarship records from SQLite.
4. Student searches or filters scholarships.
5. Student selects a scholarship.
6. Application displays available details and official sources.

## 11.2 Eligibility Checking Workflow

1. Student selects a scholarship.
2. Application retrieves eligibility criteria.
3. Student enters relevant information.
4. Pydantic validates the input.
5. Python eligibility engine evaluates each criterion.
6. Application calculates the overall preliminary status.
7. Llama may explain the result.
8. Application displays the assessment.

## 11.3 Document Analysis Workflow

1. Student selects a scholarship.
2. Application displays required documents.
3. Student uploads supporting PDF documents.
4. Application validates the uploads.
5. PyMuPDF extracts selectable text.
6. AI may analyze the extracted content.
7. Application identifies recognized information and potential missing documents.
8. Student reviews the findings.
9. Temporary files are cleaned up.

## 11.4 Scholarship Question-Answering Workflow

1. Student enters a question.
2. Application identifies relevant scholarship information.
3. Relevant database records or supplied document text are provided as AI context.
4. Ollama processes the question.
5. Application displays the answer with available source information.
6. Unknown information is clearly identified.

## 11.5 Assessment Report Workflow

1. Student completes eligibility checking.
2. Application collects the structured assessment.
3. Relevant document findings are included where available.
4. Application generates a PDF report.
5. Student downloads the report.

# 12. EXPECTED APPLICATION MODULES

The application should contain these logical modules:

1. Home and navigation.
2. Scholarship explorer.
3. Scholarship details.
4. Student information and validation.
5. Eligibility engine.
6. Document upload and extraction.
7. Document analysis.
8. Missing document identification.
9. AI scholarship assistant.
10. Assessment report generation.
11. Database and repository.
12. Configuration and utilities.
13. Testing.

The exact folder and file structure will be decided during technical design.

# 13. TESTING AND ACCEPTANCE CRITERIA

The application will be considered ready for MVP delivery when the following criteria are satisfied.

## AC-01: Scholarship Explorer

Students can browse, search and filter available scholarship records.

## AC-02: Scholarship Details

Students can view scholarship information, eligibility requirements, required documents and available official source links.

## AC-03: Eligibility Checker

Students can submit relevant information and receive criterion-wise preliminary assessment results.

## AC-04: Eligibility Accuracy

The Python eligibility engine correctly handles satisfied, failed and unknown criteria, including boundary values.

## AC-05: Document Upload

Students can upload supported PDF documents and receive understandable validation or processing messages.

## AC-06: Document Analysis

The application can extract selectable PDF text and provide AI-assisted analysis where Ollama is available.

## AC-07: Missing Documents

The application can compare required documents with recognized uploaded documents and identify potential missing items.

## AC-08: AI Assistant

Students can ask scholarship-related questions and receive answers grounded in available scholarship information.

## AC-09: Report Generation

Students can download a PDF containing the preliminary assessment and relevant findings.

## AC-10: No Login

Students can use the application without registering or logging in.

## AC-11: AI Failure Handling

Scholarship browsing and deterministic eligibility checking remain available when Ollama is unavailable.

## AC-12: Privacy

Uploaded personal documents are processed using temporary storage and are not permanently retained by default.

## AC-13: Documentation

Installation, configuration, database initialization, testing and application execution instructions are documented.

# 14. PROJECT DELIVERABLES

The final project must include:

1. Complete Streamlit application.
2. Python backend modules.
3. SQLite database implementation.
4. Pydantic validation models.
5. Python eligibility engine.
6. PDF document processing.
7. Ollama/Llama integration.
8. AI scholarship assistant.
9. Assessment report generation.
10. Automated tests.
11. Requirements file.
12. Environment configuration example.
13. Project documentation.
14. README with setup and execution instructions.
15. Final requirement traceability report.

# 15. PROJECT SUCCESS CRITERIA

The project will be considered successful when students can use one application to:

- Discover Indian scholarships from Central Government, State Government and private providers.
- Understand scholarship requirements.
- Check their preliminary eligibility.
- Understand failed or unknown criteria.
- Upload and analyze supporting documents.
- Identify potentially missing documents.
- Ask questions through an AI scholarship assistant.
- Receive understandable explanations.
- Download an assessment report.

The application must provide reliable preliminary guidance while directing students to official scholarship sources for final eligibility verification and application submission.

---

**END OF BUSINESS REQUIREMENTS DOCUMENT**