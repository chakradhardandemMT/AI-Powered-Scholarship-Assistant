"""Content-based missing required document matcher (never trusts filename alone)."""

from __future__ import annotations

from src.models.document import (
    DocumentAnalysisResult,
    MissingDocumentSummary,
    RequiredDocCheckItem,
)
from src.models.enums import DocumentType, ExtractionStatus, MissingDocStatus
from src.models.scholarship import ScholarshipDetail


class MissingDocumentMatcher:
    """Compares required scholarship documents against extracted/confirmed document types."""

    def compare(
        self,
        scholarship: ScholarshipDetail,
        uploaded_docs: list[DocumentAnalysisResult],
    ) -> MissingDocumentSummary:
        uploaded_names = [d.file_name for d in uploaded_docs]
        manual_review_files: list[str] = []
        unidentified_files: list[str] = []
        docs_by_type: dict[DocumentType, list[DocumentAnalysisResult]] = {}

        for doc in uploaded_docs:
            resolved = doc.resolved_doc_type
            if (
                doc.extraction_status != ExtractionStatus.EXTRACTED
                and doc.student_confirmed_doc_type is None
            ):
                manual_review_files.append(doc.file_name)
                continue
            if resolved in {DocumentType.UNKNOWN, DocumentType.OTHER}:
                unidentified_files.append(doc.file_name)
                continue
            docs_by_type.setdefault(resolved, []).append(doc)

        required_items: list[RequiredDocCheckItem] = []
        identified_docs: list[str] = []
        missing_mandatory: list[str] = []
        missing_optional: list[str] = []

        for req in sorted(scholarship.required_documents, key=lambda r: r.display_order):
            matched = docs_by_type.get(req.doc_type, [])
            if matched:
                file_list = [d.file_name for d in matched]
                status = MissingDocStatus.MATCHED
                identified_docs.append(req.doc_label)
                note = (
                    f"Matched by extracted content / student confirmation ({', '.join(file_list)}). "
                    "Not officially verified."
                )
            elif manual_review_files:
                file_list = []
                status = MissingDocStatus.NEEDS_MANUAL_REVIEW
                if req.is_mandatory:
                    missing_mandatory.append(req.doc_label)
                else:
                    missing_optional.append(req.doc_label)
                note = (
                    "Not matched from readable text. One or more uploaded PDFs could not be "
                    "read automatically and require manual review."
                )
            else:
                file_list = []
                status = MissingDocStatus.MISSING
                if req.is_mandatory:
                    missing_mandatory.append(req.doc_label)
                else:
                    missing_optional.append(req.doc_label)
                note = (
                    "No uploaded document was identified as this document type based on content. "
                    "Filenames alone are never treated as proof."
                )

            required_items.append(
                RequiredDocCheckItem(
                    doc_type=req.doc_type,
                    doc_label=req.doc_label,
                    is_mandatory=req.is_mandatory,
                    status=status,
                    matched_files=file_list,
                    note=note,
                )
            )

        return MissingDocumentSummary(
            scholarship_id=scholarship.scholarship_id,
            required_items=required_items,
            uploaded_file_names=uploaded_names,
            identified_docs=identified_docs,
            missing_mandatory_docs=missing_mandatory,
            missing_optional_docs=missing_optional,
            unidentified_files=unidentified_files,
            manual_review_files=manual_review_files,
        )
