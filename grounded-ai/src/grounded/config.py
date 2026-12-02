"""Application settings, loaded from environment variables and an optional .env file."""

import os
from pathlib import Path
from typing import Optional

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parents[1]
SAMPLE_CORPUS_DIR = PROJECT_ROOT / "sample_corpus"
PUBLIC_DIR = PROJECT_ROOT / "public"

# Vercel sets VERCEL=1. Its filesystem is read-only except for /tmp.
ON_VERCEL = bool(os.environ.get("VERCEL"))


def _default_database_url() -> str:
    if ON_VERCEL:
        return "sqlite:////tmp/grounded.db"
    return f"sqlite:///{(PROJECT_ROOT / 'data' / 'grounded.db').as_posix()}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Postgres (e.g. Neon via the Vercel Marketplace) when set, otherwise local SQLite.
    database_url: str = Field(
        default_factory=_default_database_url,
        validation_alias=AliasChoices("DATABASE_URL", "POSTGRES_URL"),
    )

    # Compliance
    jurisdiction: str = "US"
    quote_limit: Optional[int] = None  # overrides the jurisdiction's default quote limit
    overlap_limit: float = 30.0  # max % of an answer that may be copied verbatim

    # Retrieval / ingestion
    top_k: int = 5
    chunk_size: int = 800
    chunk_overlap: int = 120
    max_upload_mb: float = 4.0  # Vercel rejects request bodies above 4.5 MB

    # Generation: any OpenAI-compatible chat API. Groq by default.
    # Without an API key, answers are built extractively from the retrieved passages.
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_api_key: Optional[str] = Field(
        default=None, validation_alias=AliasChoices("LLM_API_KEY", "GROQ_API_KEY")
    )
    llm_model: str = "llama-3.1-8b-instant"
    llm_timeout: float = 30.0

    seed_sample_corpus: bool = True
    log_level: str = "INFO"


settings = Settings()
