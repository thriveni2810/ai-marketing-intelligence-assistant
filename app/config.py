"""Application configuration loaded from environment variables."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Load variables from .env file if present (never raises if missing)
load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for the application."""

    gemini_api_key: str
    gemini_model: str
    crawler_max_pages: int
    crawler_max_depth: int
    crawler_timeout_seconds: int
    crawler_request_delay: float
    user_agent: str
    api_base_url: str
    log_level: str


def _parse_int(env_name: str, default: int, minimum: int = 0) -> int:
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
        return max(value, minimum)
    except ValueError:
        return default


def _parse_float(env_name: str, default: float, minimum: float = 0.0) -> float:
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
        return max(value, minimum)
    except ValueError:
        return default


def get_settings() -> Settings:
    """Build Settings from current environment variables."""
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash",
        crawler_max_pages=_parse_int("CRAWLER_MAX_PAGES", 30, minimum=1),
        crawler_max_depth=_parse_int("CRAWLER_MAX_DEPTH", 3, minimum=0),
        crawler_timeout_seconds=_parse_int("CRAWLER_TIMEOUT_SECONDS", 10, minimum=1),
        crawler_request_delay=_parse_float("CRAWLER_REQUEST_DELAY", 0.25, minimum=0.0),
        user_agent=(
            os.getenv("CRAWLER_USER_AGENT", "").strip()
            or "AIMarketingIntelligenceBot/1.0 (+https://github.com/ai-marketing-intelligence-assistant)"
        ),
        api_base_url=os.getenv("API_BASE_URL", "http://127.0.0.1:8000").strip() or "http://127.0.0.1:8000",
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
    )


def configure_logging(level: str | None = None) -> None:
    """Configure root logger cleanly without exposing secrets."""
    resolved_level = (level or get_settings().log_level).upper()
    numeric_level = getattr(logging, resolved_level, logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
