"""Environment-backed application settings."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _integer(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


@dataclass(frozen=True)
class Settings:
    provider: str
    api_key: str
    model: str
    base_url: str | None
    sqlite_path: str | None
    host: str
    port: int
    rate_limit: int
    rate_window_seconds: int
    max_message_chars: int
    max_history_messages: int
    cors_origins: tuple[str, ...]

    @classmethod
    def from_env(cls) -> "Settings":
        provider = os.getenv("JAVED_PROVIDER", "openai").strip().lower()
        if provider not in {"openai", "gemini"}:
            raise ValueError("JAVED_PROVIDER must be 'openai' or 'gemini'")
        origins = os.getenv(
            "JAVED_CORS_ORIGINS",
            "http://127.0.0.1:5500,http://localhost:5500",
        )
        return cls(
            provider=provider,
            api_key=os.getenv("JAVED_API_KEY", ""),
            model=os.getenv(
                "JAVED_MODEL", "gemini-1.5-flash" if provider == "gemini" else "gpt-4o-mini"
            ),
            base_url=os.getenv("JAVED_BASE_URL") or None,
            sqlite_path=os.getenv("JAVED_SQLITE_PATH") or None,
            host=os.getenv("JAVED_HOST", "127.0.0.1"),
            port=_integer("JAVED_PORT", 8000),
            rate_limit=_integer("JAVED_RATE_LIMIT", 60),
            rate_window_seconds=_integer("JAVED_RATE_WINDOW_SECONDS", 60),
            max_message_chars=_integer("JAVED_MAX_MESSAGE_CHARS", 8000),
            max_history_messages=_integer("JAVED_MAX_HISTORY_MESSAGES", 20),
            cors_origins=tuple(origin.strip() for origin in origins.split(",") if origin.strip()),
        )
