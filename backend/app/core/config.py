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

    # Auth. The default secret is for local development only; set JWT_SECRET
    # (e.g. `openssl rand -hex 32`) in any deployed environment.
    jwt_secret: str = "dev-only-insecure-secret-change-me"
    access_token_minutes: int = 30
    refresh_token_days: int = 14
    cookie_secure: bool = False  # True behind HTTPS in production
    google_client_id: str = ""   # OAuth 2.0 Web client ID for Google sign-in

    # Rate limiting (in-memory, per process). When running behind proxies, set
    # this to how many proxy hops append to X-Forwarded-For so the real client
    # IP is read from the right place instead of trusting a spoofable header.
    rate_limit_enabled: bool = True
    trusted_proxy_hops: int = 0

    # Below this cosine similarity the question is treated as out of scope and
    # no LLM call is made (saves quota, avoids made-up answers).
    min_similarity: float = 0.3

    # Folder containing the .txt knowledge-base files.
    knowledge_base_dir: str = str(Path(__file__).resolve().parents[3] / "data")

    # LLM (used from Phase 3 onward)
    llm_api_key: str = ""
    llm_provider: str = "gemini"
    # "gemini-flash-latest" is an alias that always points at Google's current Flash model.
    # Pin a specific name (e.g. gemini-3.6-flash) if you want reproducible behaviour.
    llm_model: str = "gemini-flash-latest"
    # Includes any hidden "thinking" tokens on newer Gemini models, so keep it generous.
    llm_max_output_tokens: int = 2048


@lru_cache
def get_settings() -> Settings:
    return Settings()
