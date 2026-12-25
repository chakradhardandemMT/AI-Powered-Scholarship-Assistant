"""Parameterized SQLite3 repository for scholarship catalogue operations."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

from src.database.connection import db_session
from src.models.enums import (
    CriterionOperator,
    CriterionValueType,
    DocumentType,
    ProviderType,
    StudentFieldName,
)
from src.models.scholarship import (
    EligibilityCriterion,
    FilterOptions,
    RequiredDocument,
    ScholarshipDetail,
    ScholarshipFilter,
    ScholarshipSummary,
)
from src.utils.exceptions import NotFoundError


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    return date.fromisoformat(raw[:10])


def _row_to_summary(row: sqlite3.Row) -> ScholarshipSummary:
    return ScholarshipSummary(
        scholarship_id=row["scholarship_id"],
        name=row["name"],
        provider_name=row["provider_name"],
        provider_type=ProviderType(row["provider_type"]),
        description=row["description"],
        education_levels=json.loads(row["education_levels"]),
        eligible_states=json.loads(row["eligible_states"]),
        courses_streams=json.loads(row["courses_streams"]),
        target_categories=json.loads(row["target_categories"]),
        amount_benefits=row["amount_benefits"],
        start_date=_parse_date(row["start_date"]),
        closing_date=_parse_date(row["closing_date"]),
        eligibility_summary=row["eligibility_summary"],
        official_source_url=row["official_source_url"],
        application_url=row["application_url"],
        last_verified_date=_parse_date(row["last_verified_date"]),
        is_active=bool(row["is_active"]),
        is_synthetic=bool(row["is_synthetic"]),
    )


def _row_to_criterion(row: sqlite3.Row) -> EligibilityCriterion:
    return EligibilityCriterion(
        criterion_id=row["criterion_id"],
        field_name=StudentFieldName(row["field_name"]),
        criterion_label=row["criterion_label"],
        operator=CriterionOperator(row["operator"]),
        expected_value=json.loads(row["expected_value"]),
        value_type=CriterionValueType(row["value_type"]),
        unit=row["unit"],
        is_mandatory=bool(row["is_mandatory"]),
        explanation_template=row["explanation_template"],
        display_order=row["display_order"],
    )


def _row_to_required_doc(row: sqlite3.Row) -> RequiredDocument:
    return RequiredDocument(
        document_req_id=row["document_req_id"],
        doc_type=DocumentType(row["doc_type"]),
        doc_label=row["doc_label"],
        description=row["description"],
        is_mandatory=bool(row["is_mandatory"]),
        display_order=row["display_order"],
    )


def _matches_json_filter(values: list[str], target: str | None) -> bool:
    if not target:
        return True
    target_norm = target.strip().lower()
    if not target_norm:
        return True
    lowered = [v.strip().lower() for v in values]
    return "all" in lowered or target_norm in lowered


class ScholarshipRepository:
    """Data-access layer for scholarships, criteria, and required documents."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def upsert_scholarship(self, scholarship: ScholarshipDetail) -> None:
        """Insert or update a scholarship along with its child criteria and documents."""
        now_iso = datetime.now(timezone.utc).isoformat()
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO scholarships (
                    scholarship_id, name, provider_name, provider_type, description,
                    education_levels, eligible_states, courses_streams, target_categories,
                    amount_benefits, start_date, closing_date, eligibility_summary,
                    official_source_url, application_url, last_verified_date,
                    is_active, is_synthetic, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(scholarship_id) DO UPDATE SET
                    name = excluded.name,
                    provider_name = excluded.provider_name,
                    provider_type = excluded.provider_type,
                    description = excluded.description,
                    education_levels = excluded.education_levels,
                    eligible_states = excluded.eligible_states,
                    courses_streams = excluded.courses_streams,
                    target_categories = excluded.target_categories,
                    amount_benefits = excluded.amount_benefits,
                    start_date = excluded.start_date,
                    closing_date = excluded.closing_date,
                    eligibility_summary = excluded.eligibility_summary,
                    official_source_url = excluded.official_source_url,
                    application_url = excluded.application_url,
                    last_verified_date = excluded.last_verified_date,
                    is_active = excluded.is_active,
                    is_synthetic = excluded.is_synthetic,
                    updated_at = excluded.updated_at
                """,
                (
                    scholarship.scholarship_id,
                    scholarship.name,
                    scholarship.provider_name,
                    scholarship.provider_type.value,
                    scholarship.description,
                    json.dumps(scholarship.education_levels),
                    json.dumps(scholarship.eligible_states),
                    json.dumps(scholarship.courses_streams),
                    json.dumps(scholarship.target_categories),
                    scholarship.amount_benefits,
                    scholarship.start_date.isoformat() if scholarship.start_date else None,
                    scholarship.closing_date.isoformat() if scholarship.closing_date else None,
                    scholarship.eligibility_summary,
                    scholarship.official_source_url,
                    scholarship.application_url,
                    scholarship.last_verified_date.isoformat() if scholarship.last_verified_date else None,
                    1 if scholarship.is_active else 0,
                    1 if scholarship.is_synthetic else 0,
                    now_iso,
                    now_iso,
                ),
            )
            conn.execute(
                "DELETE FROM eligibility_criteria WHERE scholarship_id = ?",
                (scholarship.scholarship_id,),
            )
            for idx, criterion in enumerate(scholarship.criteria):
                conn.execute(
                    """
                    INSERT INTO eligibility_criteria (
                        scholarship_id, field_name, criterion_label, operator,
                        expected_value, value_type, unit, is_mandatory,
                        explanation_template, display_order
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        scholarship.scholarship_id,
                        criterion.field_name.value,
                        criterion.criterion_label,
                        criterion.operator.value,
                        json.dumps(criterion.expected_value),
                        criterion.value_type.value,
                        criterion.unit,
                        1 if criterion.is_mandatory else 0,
                        criterion.explanation_template,
                        criterion.display_order if criterion.display_order else idx,
                    ),
                )
            conn.execute(
                "DELETE FROM required_documents WHERE scholarship_id = ?",
                (scholarship.scholarship_id,),
            )
            for idx, doc in enumerate(scholarship.required_documents):
                conn.execute(
                    """
                    INSERT INTO required_documents (
                        scholarship_id, doc_type, doc_label, description,
                        is_mandatory, display_order
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        scholarship.scholarship_id,
                        doc.doc_type.value,
                        doc.doc_label,
                        doc.description,
                        1 if doc.is_mandatory else 0,
                        doc.display_order if doc.display_order else idx,
                    ),
                )

    def delete_scholarship(self, scholarship_id: str) -> bool:
        """Delete a scholarship and cascade child rows; returns True if deleted."""
        with db_session(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM scholarships WHERE scholarship_id = ?",
                (scholarship_id,),
            )
            return cursor.rowcount > 0

    def list_scholarships(self, filters: ScholarshipFilter | None = None) -> list[ScholarshipSummary]:
        """Query scholarships using parameterized SQL and exact JSON-array filtering."""
        active_filters = filters or ScholarshipFilter(active_only=False)
        clauses: list[str] = []
        params: list[object] = []

        if active_filters.query:
            pattern = f"%{active_filters.query.strip()}%"
            clauses.append("(LOWER(name) LIKE LOWER(?) OR LOWER(provider_name) LIKE LOWER(?))")
            params.extend([pattern, pattern])
        if active_filters.provider_type is not None:
            clauses.append("provider_type = ?")
            params.append(active_filters.provider_type.value)
        if active_filters.active_only:
            clauses.append("is_active = 1")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM scholarships {where_sql} ORDER BY is_active DESC, name ASC"

        with db_session(self.db_path) as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()

        results: list[ScholarshipSummary] = []
        for row in rows:
            summary = _row_to_summary(row)
            if not _matches_json_filter(summary.education_levels, active_filters.education_level):
                continue
            if not _matches_json_filter(summary.eligible_states, active_filters.state):
                continue
            if not _matches_json_filter(summary.courses_streams, active_filters.course_stream):
                continue
            if not _matches_json_filter(summary.target_categories, active_filters.category):
                continue
            results.append(summary)
        return results

    def get_scholarship_detail(self, scholarship_id: str) -> ScholarshipDetail:
        """Fetch full scholarship record including ordered criteria and required documents."""
        with db_session(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM scholarships WHERE scholarship_id = ?",
                (scholarship_id,),
            ).fetchone()
            if row is None:
                raise NotFoundError(
                    user_message=f"Scholarship '{scholarship_id}' was not found.",
                    detail=f"No row in scholarships for id={scholarship_id}",
                )
            criteria_rows = conn.execute(
                """
                SELECT * FROM eligibility_criteria
                WHERE scholarship_id = ?
                ORDER BY display_order ASC, criterion_id ASC
                """,
                (scholarship_id,),
            ).fetchall()
            doc_rows = conn.execute(
                """
                SELECT * FROM required_documents
                WHERE scholarship_id = ?
                ORDER BY display_order ASC, document_req_id ASC
                """,
                (scholarship_id,),
            ).fetchall()

        summary = _row_to_summary(row)
        return ScholarshipDetail(
            **summary.model_dump(),
            criteria=[_row_to_criterion(r) for r in criteria_rows],
            required_documents=[_row_to_required_doc(r) for r in doc_rows],
        )

    def get_all_details(self) -> list[ScholarshipDetail]:
        """Fetch full details for all scholarships (used by keyword context retrieval)."""
        summaries = self.list_scholarships(ScholarshipFilter(active_only=False))
        return [self.get_scholarship_detail(item.scholarship_id) for item in summaries]

    def get_filter_options(self) -> FilterOptions:
        """Collect distinct filter options available in the database."""
        summaries = self.list_scholarships(ScholarshipFilter(active_only=False))
        provider_types = sorted({s.provider_type for s in summaries}, key=lambda p: p.label)
        education_levels = sorted(
            {lvl for s in summaries for lvl in s.education_levels if lvl.upper() != "ALL"}
        )
        states = sorted(
            {st for s in summaries for st in s.eligible_states if st.upper() != "ALL"}
        )
        courses = sorted(
            {cs for s in summaries for cs in s.courses_streams if cs.upper() != "ALL"}
        )
        categories = sorted(
            {cat for s in summaries for cat in s.target_categories if cat.upper() != "ALL"}
        )
        return FilterOptions(
            provider_types=provider_types,
            education_levels=education_levels,
            states=states,
            courses_streams=courses,
            categories=categories,
        )

    def count_scholarships(self) -> int:
        """Return total number of scholarship records currently stored."""
        with db_session(self.db_path) as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM scholarships").fetchone()
            return int(row["cnt"]) if row else 0
