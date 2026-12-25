"""Application service for PDF validation, extraction, heuristic/AI analysis, and missing docs."""

from __future__ import annotations

from src.ai.ollama_client import OllamaClient
from src.ai.prompts import DOCUMENT_SYSTEM_PROMPT, build_document_user_prompt
from src.ai.response_parser import parse_document_analysis_response
from src.database.repository import ScholarshipRepository
from src.documents.file_validator import validate_pdf_upload
from src.documents.heuristic_analyzer import (
    detect_document_type_from_text,
    extract_candidate_fields,
)
from src.documents.pdf_extractor import extract_pdf_text
from src.models.document import (
    DocumentAnalysisResult,
    ExtractedFieldCandidate,
    MissingDocumentSummary,
)
from src.models.enums import DocumentType, ExtractionStatus
from src.services.missing_doc_matcher import MissingDocumentMatcher
from src.utils.exceptions import AppError


class DocumentService:
    """Handles supporting document uploads safely with temporary processing and optional AI."""

    def __init__(
        self,
        repository: ScholarshipRepository,
        ollama_client: OllamaClient | None = None,
        max_upload_size_mb: int = 10,
        min_text_chars: int = 20,
        matcher: MissingDocumentMatcher | None = None,
    ) -> None:
        self.repository = repository
        self.ollama_client = ollama_client
        self.max_upload_size_mb = max_upload_size_mb
        self.min_text_chars = min_text_chars
        self.matcher = matcher or MissingDocumentMatcher()

    def process_uploaded_pdf(
        self,
        file_name: str,
        file_bytes: bytes,
        use_ai: bool = True,
    ) -> DocumentAnalysisResult:
        """Validate, extract text via temp PDF (deleted immediately), and analyze content."""
        safe_name = validate_pdf_upload(file_name, file_bytes, max_size_mb=self.max_upload_size_mb)
        extracted = extract_pdf_text(safe_name, file_bytes, min_text_chars=self.min_text_chars)

        if extracted.extraction_status != ExtractionStatus.EXTRACTED:
            return DocumentAnalysisResult(
                file_name=extracted.file_name,
                file_size_bytes=extracted.file_size_bytes,
                page_count=extracted.page_count,
                char_count=extracted.char_count,
                extraction_status=extracted.extraction_status,
                status_message=extracted.status_message,
                detected_doc_type=DocumentType.UNKNOWN,
                detection_method="none",
                manual_review_required=True,
                raw_text_excerpt="",
            )

        detected_type = detect_document_type_from_text(extracted.extracted_text)
        detection_method = "content_heuristics" if detected_type != DocumentType.UNKNOWN else "none"
        candidates = extract_candidate_fields(extracted.extracted_text)
        summary: str | None = None
        ai_used = False
        ai_note: str | None = None

        if use_ai and self.ollama_client is not None:
            try:
                raw_ai = self.ollama_client.chat_json(
                    system_prompt=DOCUMENT_SYSTEM_PROMPT,
                    user_prompt=build_document_user_prompt(extracted.extracted_text),
                )
                ai_parsed = parse_document_analysis_response(raw_ai)
                ai_used = True
                summary = ai_parsed.summary
                if detected_type == DocumentType.UNKNOWN and ai_parsed.suggested_doc_type != DocumentType.UNKNOWN:
                    detected_type = ai_parsed.suggested_doc_type
                    detection_method = "ai_suggestion_unverified"
                for key, value in ai_parsed.extracted_details.items():
                    candidates.append(
                        ExtractedFieldCandidate(
                            label=key.replace("_", " ").title(),
                            value=value,
                            source="AI extraction (unverified)",
                            is_verified=False,
                        )
                    )
                if ai_parsed.uncertainty_notes:
                    ai_note = " ".join(ai_parsed.uncertainty_notes)
            except AppError as exc:
                ai_note = f"AI analysis unavailable ({exc.user_message}) Showing offline heuristic findings."

        excerpt = extracted.extracted_text[:1000]
        return DocumentAnalysisResult(
            file_name=extracted.file_name,
            file_size_bytes=extracted.file_size_bytes,
            page_count=extracted.page_count,
            char_count=extracted.char_count,
            extraction_status=extracted.extraction_status,
            status_message=extracted.status_message,
            detected_doc_type=detected_type,
            detection_method=detection_method,
            summary=summary,
            extracted_fields=candidates,
            ai_used=ai_used,
            ai_note=ai_note,
            manual_review_required=(detected_type == DocumentType.UNKNOWN),
            raw_text_excerpt=excerpt,
        )

    def compare_required_documents(
        self,
        scholarship_id: str,
        uploaded_docs: list[DocumentAnalysisResult],
    ) -> MissingDocumentSummary:
        scholarship = self.repository.get_scholarship_detail(scholarship_id)
        return self.matcher.compare(scholarship, uploaded_docs)
