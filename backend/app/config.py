"""Credit AI Platform — Application Configuration."""

import os
from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration loaded from environment / .env file."""

    # ── App ───────────────────────────────────────────────
    APP_ENV: str = "development"
    SECRET_KEY: str = "change-me"
    API_V1_PREFIX: str = "/api/v1"

    # ── Database (MongoDB) ─────────────────────────────────
    MONGO_URL: str = "mongodb://localhost:27017/credit_ai"
    MONGO_DB_NAME: str = "credit_ai"

    # ── OpenRouter / LLM ─────────────────────────────────
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    # ── Google Gemini (native API) ────────────────────────
    GEMINI_API_KEY: str = ""

    # Model assignments per pipeline stage
    MODEL_INGESTION: str = "google/gemini-2.0-flash-001"
    MODEL_RESEARCH: str = "x-ai/grok-4.1-fast"
    MODEL_MEMO: str = "anthropic/claude-3.5-sonnet"
    MODEL_FALLBACK: str = "gemini-2.5-flash-lite"

    # ── External APIs ─────────────────────────────────────
    SERPAPI_KEY: str = ""
    NEWSAPI_KEY: str = ""

    # ── Storage ───────────────────────────────────────────
    UPLOAD_DIR: str = "./uploads"
    REPORTS_DIR: str = "./reports"

    # ── CORS ──────────────────────────────────────────────
    ALLOWED_ORIGINS: str = "http://localhost:5173"

    class Config:
        env_file = (".env", "../.env")
        env_file_encoding = "utf-8"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",")]

    def ensure_dirs(self) -> None:
        """Create upload / report directories if they don't exist."""
        Path(self.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
        Path(self.REPORTS_DIR).mkdir(parents=True, exist_ok=True)


@lru_cache()
def get_settings() -> Settings:
    return Settings()
