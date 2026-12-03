"""Application settings, loaded from environment variables / a .env file."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Climate & Environmental Intelligence API"
    environment: str = "development"

    # Origins allowed to call the API from a browser (comma-separated in .env).
    cors_origins: List[str] = ["http://localhost:3000"]

    # LLM (used from Phase 3 onward)
    llm_api_key: str = ""
    llm_provider: str = "gemini"
    llm_model: str = "gemini-3.6-flash"


@lru_cache
def get_settings() -> Settings:
    return Settings()
