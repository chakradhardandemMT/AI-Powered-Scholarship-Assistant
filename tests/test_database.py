"""Unit tests for SQLite connection, schema, FK constraints, seeding, and repository."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from src.database.connection import db_session
from src.database.repository import ScholarshipRepository
from src.database.schema import initialize_database
from src.database.seed import seed_database
from src.models.enums import ProviderType
from src.models.scholarship import ScholarshipDetail, ScholarshipFilter
from src.utils.exceptions import NotFoundError


def test_schema_and_seed_are_idempotent(tmp_path: Path, seed_json_path: Path) -> None:
    db_path = tmp_path / "idem.db"
    first_count = seed_database(db_path, seed_json_path)
    second_count = seed_database(db_path, seed_json_path)

    repo = ScholarshipRepository(db_path)
    assert first_count == second_count == repo.count_scholarships()
    assert first_count >= 7


def test_foreign_keys_enforced_and_cascade_delete(tmp_path: Path, seed_json_path: Path) -> None:
    db_path = tmp_path / "fk.db"
    seed_database(db_path, seed_json_path)

    with db_session(db_path) as conn:
        pragma = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        assert pragma == 1
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO required_documents (scholarship_id, doc_type, doc_label)
                VALUES (?, ?, ?)
                """,
                ("NON_EXISTENT_ID", "marksheet", "Fake Marksheet"),
            )

    repo = ScholarshipRepository(db_path)
    assert repo.delete_scholarship("SYN-CENT-001") is True
    with db_session(db_path) as conn:
        c_cnt = conn.execute(
            "SELECT COUNT(*) FROM eligibility_criteria WHERE scholarship_id = ?",
            ("SYN-CENT-001",),
        ).fetchone()[0]
        d_cnt = conn.execute(
            "SELECT COUNT(*) FROM required_documents WHERE scholarship_id = ?",
            ("SYN-CENT-001",),
        ).fetchone()[0]
    assert c_cnt == 0
    assert d_cnt == 0


def test_repository_upsert_and_missing_id(repo: ScholarshipRepository) -> None:
    custom = ScholarshipDetail(
        scholarship_id="SYN-TEST-999",
        name="[SAMPLE] Custom Test Award",
        provider_name="Test Trust",
        provider_type=ProviderType.PRIVATE,
        description="Synthetic scholarship created inside unit test.",
        education_levels=["Undergraduate"],
        eligible_states=["Kerala"],
        courses_streams=["Science"],
        target_categories=["General"],
        eligibility_summary="Test summary.",
        is_synthetic=True,
    )
    repo.upsert_scholarship(custom)
    fetched = repo.get_scholarship_detail("SYN-TEST-999")
    assert fetched.name == "[SAMPLE] Custom Test Award"
    assert fetched.is_synthetic is True

    with pytest.raises(NotFoundError):
        repo.get_scholarship_detail("DOES-NOT-EXIST")


def test_parameterized_query_handles_sql_injection_string(repo: ScholarshipRepository) -> None:
    results = repo.list_scholarships(
        ScholarshipFilter(query="' OR 1=1 --", active_only=False)
    )
    assert results == []
    assert repo.count_scholarships() >= 7


def test_database_contains_no_student_profile_or_upload_tables(temp_db_path: Path) -> None:
    with db_session(temp_db_path) as conn:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        }
    assert tables == {"scholarships", "eligibility_criteria", "required_documents"}
