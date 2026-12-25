"""Document Upload, Analysis & Missing Document Identification page (BR-07, BR-08, BR-09)."""

from __future__ import annotations

import streamlit as st

from src.models.document import DocumentAnalysisResult
from src.models.enums import DocumentType, ExtractionStatus, MissingDocStatus
from src.ui.components import ServiceContainer, render_scholarship_selector, render_synthetic_warning
from src.ui.state import PAGE_REPORT, navigate_to
from src.utils.exceptions import AppError

_MISSING_BADGES = {
    MissingDocStatus.MATCHED: "🟢 Identified / Confirmed",
    MissingDocStatus.MISSING: "🔴 Missing",
    MissingDocStatus.NEEDS_MANUAL_REVIEW: "🟡 Manual Review Required",
}


def render_documents_page(services: ServiceContainer) -> None:
    st.title("📄 Document Analyzer & Missing Documents")
    st.caption(
        "Upload selectable-text PDF documents for content-based extraction and comparison. "
        "Temporary files are deleted immediately after processing. Filenames alone are never trusted."
    )

    selected_id = render_scholarship_selector(services, key_prefix="docs")
    if not selected_id:
        return

    try:
        scholarship = services.scholarship_service.get_scholarship_detail(selected_id)
    except AppError as exc:
        st.error(exc.user_message)
        return

    render_synthetic_warning(scholarship.is_synthetic)

    st.subheader("Required Documents for Selected Scholarship")
    if scholarship.required_documents:
        st.dataframe(
            [
                {
                    "Required Document": d.doc_label,
                    "Category": d.doc_type.label,
                    "Mandatory": "Yes" if d.is_mandatory else "Optional",
                }
                for d in scholarship.required_documents
            ],
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No required document checklist is listed for this scholarship.")

    st.divider()
    st.subheader(f"Upload Supporting PDFs (Max {services.settings.max_upload_size_mb} MB each)")
    use_ai = st.checkbox(
        "Use local Ollama/Llama to summarize extracted text (optional; offline heuristics always run)",
        value=True,
    )
    uploaded_files = st.file_uploader(
        "Select one or more selectable-text PDF files",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if st.button("Process Uploaded PDFs", type="primary", disabled=not uploaded_files):
        processed: list[DocumentAnalysisResult] = []
        with st.spinner("Validating and extracting PDF text (temporary files cleaned immediately)..."):
            for uf in uploaded_files or []:
                try:
                    raw_bytes = uf.getvalue()
                    result = services.document_service.process_uploaded_pdf(
                        file_name=uf.name,
                        file_bytes=raw_bytes,
                        use_ai=use_ai,
                    )
                    processed.append(result)
                except AppError as exc:
                    st.error(f"**{uf.name}:** {exc.user_message}")
        st.session_state["uploaded_doc_results"] = processed
        st.session_state["cached_pdf_bytes"] = None

    doc_results: list[DocumentAnalysisResult] = st.session_state.get("uploaded_doc_results", [])
    if doc_results:
        st.subheader("Review & Confirm Extracted Information (Unverified)")
        st.caption(
            "Extracted values are NOT officially verified. Confirm or correct each document type "
            "after reviewing its extracted summary/content."
        )
        updated_results: list[DocumentAnalysisResult] = []
        all_types = list(DocumentType)
        for idx, doc in enumerate(doc_results):
            with st.container(border=True):
                st.markdown(f"**{doc.file_name}** · Extraction: `{doc.extraction_status.value}` · Pages: `{doc.page_count}`")
                if doc.extraction_status != ExtractionStatus.EXTRACTED:
                    st.warning(doc.status_message)
                else:
                    st.success(doc.status_message)
                if doc.ai_note:
                    st.info(doc.ai_note)
                if doc.summary:
                    st.write(f"**Summary (unverified):** {doc.summary}")
                if doc.extracted_fields:
                    st.dataframe(
                        [
                            {
                                "Field": f.label,
                                "Extracted Value": f.value,
                                "Source": f.source,
                                "Verified?": "No (Unverified)",
                            }
                            for f in doc.extracted_fields
                        ],
                        width="stretch",
                        hide_index=True,
                    )

                current_resolved = doc.resolved_doc_type
                confirmed = st.selectbox(
                    "Confirm Document Type after review",
                    options=all_types,
                    index=all_types.index(current_resolved),
                    format_func=lambda dt: dt.label,
                    key=f"confirm_doc_type_{idx}_{doc.file_name}",
                )
                # Record explicit student confirmation if changed or previously unknown
                student_override = (
                    confirmed
                    if (confirmed != doc.detected_doc_type or doc.student_confirmed_doc_type is not None)
                    else None
                )
                updated_results.append(doc.model_copy(update={"student_confirmed_doc_type": student_override}))

        st.session_state["uploaded_doc_results"] = updated_results
        doc_results = updated_results

    st.divider()
    st.subheader("Missing Required Documents Comparison")
    try:
        missing_summary = services.document_service.compare_required_documents(
            scholarship.scholarship_id,
            doc_results,
        )
        st.session_state["missing_doc_summary"] = missing_summary
    except AppError as exc:
        st.error(exc.user_message)
        return

    if missing_summary.required_items:
        st.dataframe(
            [
                {
                    "Document": item.doc_label,
                    "Mandatory": "Yes" if item.is_mandatory else "Optional",
                    "Status": _MISSING_BADGES[item.status],
                    "Matched File(s)": ", ".join(item.matched_files) if item.matched_files else "—",
                    "Note": item.note,
                }
                for item in missing_summary.required_items
            ],
            width="stretch",
            hide_index=True,
        )

    m1, m2, m3 = st.columns(3)
    m1.metric("Identified Docs", len(missing_summary.identified_docs))
    m2.metric("Missing Mandatory", len(missing_summary.missing_mandatory_docs))
    m3.metric("Manual Review Files", len(missing_summary.manual_review_files))

    if missing_summary.unidentified_files:
        st.warning(
            "Unidentified uploaded files (not matched by filename alone): "
            + ", ".join(missing_summary.unidentified_files)
        )
    if missing_summary.manual_review_files:
        st.warning(
            "Files requiring manual review (scanned/unreadable/empty): "
            + ", ".join(missing_summary.manual_review_files)
        )

    if st.button("📥 Go to Assessment Report", width="stretch"):
        navigate_to(PAGE_REPORT, scholarship.scholarship_id)
        st.rerun()
