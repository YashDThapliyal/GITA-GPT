"""Runtime configuration, read once from environment variables."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from gita_gpt.exceptions import ConfigError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL = "openai/gpt-oss-20b"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
COLLECTION_NAME = "gita_verse_index"
MAX_PORT = 65535


@dataclass(frozen=True, slots=True)
class Settings:
    """Everything the application needs to know about its environment."""

    groq_api_key: str | None
    groq_model: str
    data_path: Path
    chroma_path: Path
    static_dir: Path
    collection_name: str
    cors_origins: tuple[str, ...]
    host: str
    port: int


def _parse_port(raw: str | None) -> int:
    if raw is None:
        return DEFAULT_PORT
    try:
        port = int(raw)
    except ValueError as exc:
        raise ConfigError(f"PORT must be a number, got {raw!r}") from exc
    if not 1 <= port <= MAX_PORT:
        raise ConfigError(f"PORT must be between 1 and {MAX_PORT}, got {port}")
    return port


def _parse_origins(raw: str | None) -> tuple[str, ...]:
    return tuple(origin.strip() for origin in (raw or "").split(",") if origin.strip())


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build settings from `env` (defaults to the process environment)."""
    source = os.environ if env is None else env
    return Settings(
        groq_api_key=(source.get("GROQ_API_KEY") or "").strip() or None,
        groq_model=source.get("GROQ_MODEL") or DEFAULT_MODEL,
        data_path=Path(source.get("GITA_DATA_PATH") or PROJECT_ROOT / "gita.csv"),
        chroma_path=Path(source.get("CHROMA_PATH") or PROJECT_ROOT / "chroma_db"),
        static_dir=PROJECT_ROOT / "static",
        collection_name=COLLECTION_NAME,
        cors_origins=_parse_origins(source.get("CORS_ORIGINS")),
        host=source.get("HOST") or DEFAULT_HOST,
        port=_parse_port(source.get("PORT")),
    )
