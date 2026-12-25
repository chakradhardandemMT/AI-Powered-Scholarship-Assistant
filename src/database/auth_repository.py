"""SQLite persistence for student account credentials."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from src.database.connection import db_session


class StudentAccountRepository:
    """Parameterized account queries; passwords arrive only as Argon2 hashes."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def initialize(self) -> None:
        with db_session(self.db_path) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS student_users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )"""
            )

    def create(self, email: str, password_hash: str, created_at: datetime) -> None:
        with db_session(self.db_path) as conn:
            conn.execute(
                "INSERT INTO student_users (email, password_hash, created_at) VALUES (?, ?, ?)",
                (email.strip().lower(), password_hash, created_at.isoformat()),
            )

    def get_by_email(self, email: str) -> dict[str, object] | None:
        with db_session(self.db_path) as conn:
            row = conn.execute(
                "SELECT user_id, email, password_hash FROM student_users WHERE email = ?",
                (email.strip().lower(),),
            ).fetchone()
        if row is None:
            return None
        return {"user_id": int(row["user_id"]), "email": str(row["email"]), "password_hash": str(row["password_hash"])}

    def update_password_hash(self, user_id: int, password_hash: str) -> None:
        with db_session(self.db_path) as conn:
            conn.execute("UPDATE student_users SET password_hash = ? WHERE user_id = ?", (password_hash, user_id))
