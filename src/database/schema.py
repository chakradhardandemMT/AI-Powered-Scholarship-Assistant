"""Idempotent SQLite3 schema creation for the scholarship catalogue."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from src.database.connection import db_session

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS scholarships (
    scholarship_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    provider_name TEXT NOT NULL,
    provider_type TEXT NOT NULL CHECK (
        provider_type IN (
            'CENTRAL_GOVERNMENT',
            'STATE_GOVERNMENT',
            'PRIVATE',
            'EDUCATIONAL_INSTITUTION'
        )
    ),
    description TEXT NOT NULL,
    education_levels TEXT NOT NULL,
    eligible_states TEXT NOT NULL,
    courses_streams TEXT NOT NULL,
    target_categories TEXT NOT NULL,
    amount_benefits TEXT,
    start_date TEXT,
    closing_date TEXT,
    eligibility_summary TEXT NOT NULL,
    official_source_url TEXT,
    application_url TEXT,
    last_verified_date TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS eligibility_criteria (
    criterion_id INTEGER PRIMARY KEY AUTOINCREMENT,
    scholarship_id TEXT NOT NULL,
    field_name TEXT NOT NULL,
    criterion_label TEXT NOT NULL,
    operator TEXT NOT NULL CHECK (
        operator IN (
            'eq', 'neq', 'gt', 'gte', 'lt', 'lte',
            'in', 'not_in', 'range', 'bool', 'contains'
        )
    ),
    expected_value TEXT NOT NULL,
    value_type TEXT NOT NULL CHECK (
        value_type IN ('number', 'integer', 'string', 'boolean', 'list', 'range')
    ),
    unit TEXT,
    is_mandatory INTEGER NOT NULL DEFAULT 1 CHECK (is_mandatory IN (0, 1)),
    explanation_template TEXT,
    display_order INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (scholarship_id) REFERENCES scholarships(scholarship_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS required_documents (
    document_req_id INTEGER PRIMARY KEY AUTOINCREMENT,
    scholarship_id TEXT NOT NULL,
    doc_type TEXT NOT NULL CHECK (
        doc_type IN (
            'marksheet',
            'income_certificate',
            'admission_letter',
            'bonafide_certificate',
            'domicile_certificate',
            'caste_certificate',
            'disability_certificate',
            'id_proof',
            'other'
        )
    ),
    doc_label TEXT NOT NULL,
    description TEXT,
    is_mandatory INTEGER NOT NULL DEFAULT 1 CHECK (is_mandatory IN (0, 1)),
    display_order INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (scholarship_id) REFERENCES scholarships(scholarship_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_scholarships_provider_type ON scholarships(provider_type);
CREATE INDEX IF NOT EXISTS idx_scholarships_is_active ON scholarships(is_active);
CREATE INDEX IF NOT EXISTS idx_scholarships_name ON scholarships(name);
CREATE INDEX IF NOT EXISTS idx_criteria_scholarship_id ON eligibility_criteria(scholarship_id);
CREATE INDEX IF NOT EXISTS idx_req_docs_scholarship_id ON required_documents(scholarship_id);
"""


def init_schema(conn: sqlite3.Connection) -> None:
    """Create all tables and indexes if they do not already exist."""
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_SQL)
    conn.execute("PRAGMA foreign_keys = ON;")


def initialize_database(db_path: Path) -> None:
    """Create the SQLite database file and initialize its schema."""
    with db_session(db_path) as conn:
        init_schema(conn)
