"""Idempotent, Pydantic-validated JSON seed loader for SQLite scholarship catalogue."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import ValidationError

from src.config.settings import get_settings
from src.database.repository import ScholarshipRepository
from src.database.schema import initialize_database
from src.models.scholarship import ScholarshipDetail
from src.utils.exceptions import InputValidationError


def load_seed_file(seed_path: Path) -> list[ScholarshipDetail]:
    """Read and validate scholarship records from a JSON seed file."""
    if not seed_path.exists():
        raise InputValidationError(
            user_message=f"Seed data file was not found at {seed_path.name}.",
            detail=f"Missing seed file: {seed_path}",
        )
    try:
        raw_data = json.loads(seed_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputValidationError(
            user_message="Seed data file contains invalid JSON.",
            detail=str(exc),
        ) from exc

    if not isinstance(raw_data, list):
        raise InputValidationError(
            user_message="Seed data file must contain a JSON array of scholarship records."
        )

    records: list[ScholarshipDetail] = []
    for idx, entry in enumerate(raw_data):
        try:
            records.append(ScholarshipDetail.model_validate(entry))
        except ValidationError as exc:
            errors = [f"{e['loc']}: {e['msg']}" for e in exc.errors()]
            raise InputValidationError(
                user_message=f"Seed record at index {idx} failed validation.",
                field_errors=errors,
                detail=str(exc),
            ) from exc
    return records


def seed_database(db_path: Path, seed_path: Path) -> int:
    """Initialize schema and upsert all validated records from seed_path."""
    initialize_database(db_path)
    records = load_seed_file(seed_path)
    repo = ScholarshipRepository(db_path)
    for record in records:
        repo.upsert_scholarship(record)
    return len(records)


def ensure_database_ready(db_path: Path | None = None, seed_path: Path | None = None) -> int:
    """Ensure SQLite schema exists and seed only when the catalogue is empty."""
    settings = get_settings()
    target_db = db_path or settings.database_path
    target_seed = seed_path or settings.seed_data_path
    initialize_database(target_db)
    repo = ScholarshipRepository(target_db)
    existing = repo.count_scholarships()
    if existing == 0 and target_seed.exists():
        return seed_database(target_db, target_seed)
    return existing


def main() -> None:
    """CLI entrypoint: python -m src.database.seed."""
    settings = get_settings()
    count = seed_database(settings.database_path, settings.seed_data_path)
    print(f"Initialized and seeded {count} scholarship record(s) into {settings.database_path}")


if __name__ == "__main__":
    main()
