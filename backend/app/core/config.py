"""Application settings, loaded from environment variables / a .env file."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Climate & Environmental Intelligence API"
    environment: str = "development"

    # Origins allowed to call the API from a browser (comma-separated in .env).
    cors_origins: List[str] = ["http://localhost:3000"]

    # PostgreSQL (psycopg v3 driver). Local dev uses the Homebrew instance on 5433.
    database_url: str = "postgresql+psycopg://climate:climate_dev@localhost:5433/climate"

    # Folder containing the .txt knowledge-base files.
    knowledge_base_dir: str = str(Path(__file__).resolve().parents[3] / "data")

    # LLM (used from Phase 3 onward)
    llm_api_key: str = ""
    llm_provider: str = "gemini"
    llm_model: str = "gemini-3.6-flash"


@lru_cache
def get_settings() -> Settings:
    return Settings()
