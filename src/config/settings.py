"""Environment-driven application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _load_env_file() -> None:
    """Load .env from the project root without overwriting explicit environment vars."""
    env_path = PROJECT_ROOT / ".env"
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=False)


def _get_int(name: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
        return max(value, minimum)
    except ValueError:
        return default


def _get_float(name: str, default: float, minimum: float = 0.5) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
        return max(value, minimum)
    except ValueError:
        return default


def _resolve_path(raw: str, default_relative: str) -> Path:
    value = raw.strip() if raw.strip() else default_relative
    path = Path(value)
    if not path.is_absolute():
        return PROJECT_ROOT / path
    return path


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings loaded from environment variables."""

    app_env: str
    database_path: Path
    seed_data_path: Path
    ollama_base_url: str
    ollama_model: str
    ollama_timeout_seconds: float
    max_upload_size_mb: int
    min_extracted_text_chars: int
    log_level: str

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


def load_settings() -> Settings:
    """Read current environment variables into a Settings instance."""
    _load_env_file()
    return Settings(
        app_env=os.getenv("APP_ENV", "development").strip() or "development",
        database_path=_resolve_path(os.getenv("DATABASE_PATH", ""), "data/scholarships.db"),
        seed_data_path=_resolve_path(os.getenv("SEED_DATA_PATH", ""), "data/seed_scholarships.json"),
        ollama_base_url=(os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip().rstrip("/") or "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2:3b").strip() or "llama3.2:3b",
        ollama_timeout_seconds=_get_float("OLLAMA_TIMEOUT_SECONDS", 60.0, minimum=1.0),
        max_upload_size_mb=_get_int("MAX_UPLOAD_SIZE_MB", 10, minimum=1),
        min_extracted_text_chars=_get_int("MIN_EXTRACTED_TEXT_CHARS", 20, minimum=1),
        log_level=(os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO"),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance for application runtime."""
    return load_settings()
