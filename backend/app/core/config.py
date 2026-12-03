"""Application settings, loaded from environment variables / a .env file."""

import os
from functools import lru_cache
from pathlib import Path
from typing import List, Literal

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_DATABASE_URL = "postgresql+psycopg://climate:climate_dev@localhost:5433/climate"
DEFAULT_JWT_SECRET = "dev-only-insecure-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Climate & Environmental Intelligence API"
    environment: str = "development"

    # Origins allowed to call the API from a browser (comma-separated in .env).
    cors_origins: List[str] = ["http://localhost:3000"]

    # PostgreSQL (psycopg v3 driver). Local dev uses the Homebrew instance on 5433.
    database_url: str = DEFAULT_DATABASE_URL

    # Auth. The default secret is for local development only; set JWT_SECRET
    # (e.g. `openssl rand -hex 32`) in any deployed environment.
    jwt_secret: str = DEFAULT_JWT_SECRET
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

    # ── Gemini ────────────────────────────────────────────────────────────────
    # Variable names follow Google's docs (GEMINI_API_KEY). The older LLM_* names and
    # GOOGLE_API_KEY are still accepted, in that order of preference after the new name.
    llm_provider: str = Field("gemini", validation_alias=AliasChoices("LLM_PROVIDER"))  # gemini | mock
    llm_api_key: str = Field("", validation_alias=AliasChoices("GEMINI_API_KEY", "LLM_API_KEY", "GOOGLE_API_KEY"))
    # A concrete model name (not an alias): "gemini-flash-latest" is not available to every key.
    # Run `python -m scripts.check_llm` to see which Flash models yours can use.
    llm_model: str = Field("gemini-3.5-flash-lite", validation_alias=AliasChoices("GEMINI_MODEL", "LLM_MODEL"))
    # Used once, automatically, if the main model is overloaded (503) or its name is not found and
    # no text has been sent yet. Empty disables the fallback.
    llm_fallback_model: str = Field(
        "gemini-3.5-flash-lite", validation_alias=AliasChoices("GEMINI_FALLBACK_MODEL", "LLM_FALLBACK_MODEL")
    )
    # Give up on a model that sends nothing for this many seconds (then the fallback model is tried).
    llm_timeout_seconds: int = Field(20, validation_alias=AliasChoices("GEMINI_TIMEOUT_SECONDS", "LLM_TIMEOUT_SECONDS"))
    # Which Gemini API to call. "interactions" is Google's recommended API for new projects;
    # "generate_content" is the older one, still supported. Switch if one gives trouble.
    llm_api: Literal["interactions", "generate_content"] = Field(
        "interactions", validation_alias=AliasChoices("GEMINI_API", "LLM_API")
    )
    # Reasoning effort for Gemini 3+ models: minimal | low | medium | high. Lower is faster and
    # leaves more of the output budget for the answer. Leave empty to use the model's default.
    llm_thinking_level: str = Field("low", validation_alias=AliasChoices("GEMINI_THINKING_LEVEL", "LLM_THINKING_LEVEL"))
    # Includes hidden "thinking" tokens, so keep it generous.
    llm_max_output_tokens: int = Field(
        2048, validation_alias=AliasChoices("GEMINI_MAX_OUTPUT_TOKENS", "LLM_MAX_OUTPUT_TOKENS")
    )
    @model_validator(mode="after")
    def _require_real_settings_when_hosted(self) -> "Settings":
        """On a host (ENVIRONMENT=production, or Render's own RENDER variable) refuse to start on dev defaults."""
        hosted = self.environment.lower() == "production" or bool(os.getenv("RENDER"))
        if not hosted:
            return self
        if not self.database_url.strip() or self.database_url == DEFAULT_DATABASE_URL:
            raise ValueError(
                "DATABASE_URL is not set. In your host's Environment settings, add DATABASE_URL "
                "(postgresql+psycopg://USER:PASSWORD@HOST/DBNAME?sslmode=require) and save. "
                "The app would otherwise try localhost, which does not exist there."
            )
        if not self.jwt_secret.strip() or self.jwt_secret in (DEFAULT_JWT_SECRET, "change-me"):
            raise ValueError(
                "JWT_SECRET is not set. Add a long random JWT_SECRET (for example the output of "
                "`openssl rand -hex 32`) in your host's Environment settings."
            )
        return self

    @field_validator("llm_thinking_level")
    @classmethod
    def _check_thinking_level(cls, value: str) -> str:
        level = value.strip().lower()
        if level not in ("", "minimal", "low", "medium", "high", "xhigh"):
            raise ValueError("GEMINI_THINKING_LEVEL must be empty or one of: minimal, low, medium, high, xhigh")
        return level


@lru_cache
def get_settings() -> Settings:
    return Settings()
