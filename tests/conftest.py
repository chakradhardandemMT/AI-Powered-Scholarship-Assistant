"""Shared Pytest fixtures using isolated temporary SQLite DBs and in-memory PDFs."""

from __future__ import annotations

from pathlib import Path

import fitz
import pytest

from src.config.settings import PROJECT_ROOT
from src.database.repository import ScholarshipRepository
from src.database.seed import seed_database


@pytest.fixture
def seed_json_path() -> Path:
    return PROJECT_ROOT / "data" / "seed_scholarships.json"


@pytest.fixture
def temp_db_path(tmp_path: Path, seed_json_path: Path) -> Path:
    db_file = tmp_path / "test_scholarships.db"
    seed_database(db_file, seed_json_path)
    return db_file


@pytest.fixture
def repo(temp_db_path: Path) -> ScholarshipRepository:
    return ScholarshipRepository(temp_db_path)


def make_pdf_bytes(text: str, pages: int = 1) -> bytes:
    """Create a valid selectable-text PDF in memory using PyMuPDF."""
    doc = fitz.open()
    for page_idx in range(pages):
        page = doc.new_page()
        content = text if page_idx == 0 else f"Page {page_idx + 1}\n{text}"
        page.insert_text((72, 72), content)
    data = doc.tobytes()
    doc.close()
    return data


def make_blank_pdf_bytes() -> bytes:
    """Create a valid PDF with no selectable text (simulates scanned/image-only PDF)."""
    doc = fitz.open()
    doc.new_page()
    data = doc.tobytes()
    doc.close()
    return data
