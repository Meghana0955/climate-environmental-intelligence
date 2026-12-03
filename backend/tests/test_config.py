import pytest

from app.core.config import Settings

KEYS = ("DATABASE_URL", "JWT_SECRET", "ENVIRONMENT", "RENDER", "GEMINI_FALLBACK_MODEL", "GEMINI_TIMEOUT_SECONDS", "GEMINI_API_KEY", "LLM_API_KEY", "GOOGLE_API_KEY", "GEMINI_MODEL", "LLM_MODEL", "GEMINI_API",
        "GEMINI_THINKING_LEVEL", "GEMINI_MAX_OUTPUT_TOKENS", "LLM_PROVIDER")


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for k in KEYS:
        monkeypatch.delenv(k, raising=False)


def make():
    return Settings(_env_file=None)


def test_defaults_follow_the_docs():
    s = make()
    assert (s.llm_model, s.llm_api, s.llm_thinking_level, s.llm_max_output_tokens) == ("gemini-3.5-flash-lite", "interactions", "low", 2048)
    assert (s.llm_fallback_model, s.llm_timeout_seconds) == ("gemini-3.5-flash-lite", 20)
    assert s.llm_api_key == ""


def test_gemini_api_key_is_the_primary_name(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "new")
    monkeypatch.setenv("LLM_API_KEY", "old")
    assert make().llm_api_key == "new"


@pytest.mark.parametrize("name", ["LLM_API_KEY", "GOOGLE_API_KEY"])
def test_older_key_names_still_work(monkeypatch, name):
    monkeypatch.setenv(name, "abc")
    assert make().llm_api_key == "abc"


def test_model_api_and_thinking_can_be_set(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.6-flash")
    monkeypatch.setenv("GEMINI_API", "generate_content")
    monkeypatch.setenv("GEMINI_THINKING_LEVEL", "")
    s = make()
    assert (s.llm_model, s.llm_api, s.llm_thinking_level) == ("gemini-3.6-flash", "generate_content", "")


def test_bad_values_fail_fast_with_a_clear_error(monkeypatch):
    monkeypatch.setenv("GEMINI_THINKING_LEVEL", "turbo")
    with pytest.raises(ValueError, match="GEMINI_THINKING_LEVEL"):
        make()
    monkeypatch.setenv("GEMINI_THINKING_LEVEL", "low")
    monkeypatch.setenv("GEMINI_API", "carrier-pigeon")
    with pytest.raises(ValueError):
        make()


# ── Hosted environments must not start on development defaults ───────────────

def test_hosted_without_database_url_fails_with_a_clear_message(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET", "x" * 40)
    with pytest.raises(ValueError, match="DATABASE_URL is not set"):
        make()


def test_render_is_detected_even_without_environment_production(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("JWT_SECRET", "x" * 40)
    with pytest.raises(ValueError, match="DATABASE_URL is not set"):
        make()


@pytest.mark.parametrize("secret", [None, "change-me"])
def test_hosted_without_a_real_jwt_secret_fails(monkeypatch, secret):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db.example.com/app?sslmode=require")
    if secret:
        monkeypatch.setenv("JWT_SECRET", secret)
    with pytest.raises(ValueError, match="JWT_SECRET is not set"):
        make()


def test_hosted_with_real_values_starts(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db.example.com/app?sslmode=require")
    monkeypatch.setenv("JWT_SECRET", "a" * 40)
    assert make().database_url.startswith("postgresql+psycopg://u:p@db.example.com")


def test_local_development_keeps_working_with_defaults():
    assert make().environment == "development"


@pytest.mark.parametrize("blank", ["", "   "])
def test_a_blank_database_url_counts_as_missing(monkeypatch, blank):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("DATABASE_URL", blank)
    monkeypatch.setenv("JWT_SECRET", "x" * 40)
    with pytest.raises(ValueError, match="DATABASE_URL is not set"):
        make()
