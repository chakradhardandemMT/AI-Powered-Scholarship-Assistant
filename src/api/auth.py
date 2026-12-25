"""SQLite-backed student authentication with short-lived HttpOnly JWT cookies."""

from __future__ import annotations

import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import HTTPException, Request, Response, status

from src.config.settings import get_settings
from src.database.auth_repository import StudentAccountRepository
from src.utils.exceptions import DatabaseError

COOKIE_NAME = "scholarship_session"
TOKEN_TTL_HOURS = 12
_hasher = PasswordHasher()
def _secret() -> str:
    configured = os.getenv("AUTH_SECRET_KEY", "").strip()
    if configured:
        return configured
    if get_settings().app_env.lower() == "production":
        raise RuntimeError("AUTH_SECRET_KEY must be configured in production.")
    return _dev_secret()


@lru_cache(maxsize=1)
def _dev_secret() -> str:
    return secrets.token_urlsafe(48)


def initialize_auth_database(db_path: Path) -> None:
    StudentAccountRepository(db_path).initialize()


def create_user(db_path: Path, email: str, password: str) -> None:
    initialize_auth_database(db_path)
    repository = StudentAccountRepository(db_path)
    try:
        repository.create(email, _hasher.hash(password), datetime.now(timezone.utc))
    except DatabaseError as exc:
        if "UNIQUE constraint failed: student_users.email" in exc.detail:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.") from exc
        raise


def authenticate_user(db_path: Path, email: str, password: str) -> dict[str, object] | None:
    initialize_auth_database(db_path)
    repository = StudentAccountRepository(db_path)
    row = repository.get_by_email(email)
    if row is None:
        return None
    try:
        valid = _hasher.verify(str(row["password_hash"]), password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        valid = False
    if not valid:
        return None
    if _hasher.check_needs_rehash(str(row["password_hash"])):
        repository.update_password_hash(int(row["user_id"]), _hasher.hash(password))
    return {"user_id": int(row["user_id"]), "email": str(row["email"])}


def issue_token(user: dict[str, object]) -> tuple[str, str]:
    session_id = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": str(user["user_id"]), "email": str(user["email"]), "sid": session_id,
         "iat": now, "exp": now + timedelta(hours=TOKEN_TTL_HOURS)},
        _secret(), algorithm="HS256",
    )
    return token, session_id


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME, token, httponly=True, secure=get_settings().app_env.lower() == "production",
        samesite="lax", max_age=TOKEN_TTL_HOURS * 3600, path="/",
    )


def current_user(request: Request) -> dict[str, object]:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please sign in to continue.")
    try:
        payload = jwt.decode(token, _secret(), algorithms=["HS256"])
        return {"user_id": int(payload["sub"]), "email": str(payload["email"]), "session_id": str(payload["sid"])}
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Your session is invalid or expired.") from exc


def optional_current_user(request: Request) -> dict[str, object] | None:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    try:
        payload = jwt.decode(token, _secret(), algorithms=["HS256"])
        return {"user_id": int(payload["sub"]), "email": str(payload["email"]), "session_id": str(payload["sid"])}
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        COOKIE_NAME,
        path="/",
        httponly=True,
        secure=get_settings().app_env.lower() == "production",
        samesite="lax",
    )
