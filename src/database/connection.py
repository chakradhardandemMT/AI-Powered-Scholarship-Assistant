"""SQLite3 connection helper enforcing foreign keys and Row factory."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from src.utils.exceptions import DatabaseError


def get_connection(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite3 connection with foreign keys enabled."""
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn
    except sqlite3.Error as exc:
        raise DatabaseError(
            user_message="Unable to connect to the scholarship database. Please try again later.",
            detail=f"SQLite connection failed for {db_path}: {exc}",
        ) from exc


@contextmanager
def db_session(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a transactional SQLite3 connection."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except DatabaseError:
        conn.rollback()
        raise
    except sqlite3.Error as exc:
        conn.rollback()
        raise DatabaseError(
            user_message="A database error occurred while reading or saving scholarship data.",
            detail=f"SQLite error: {exc}",
        ) from exc
    finally:
        conn.close()
