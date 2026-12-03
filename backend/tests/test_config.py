import pytest

from app.core.config import Settings

KEYS = ("GEMINI_FALLBACK_MODEL", "GEMINI_TIMEOUT_SECONDS", "GEMINI_API_KEY", "LLM_API_KEY", "GOOGLE_API_KEY", "GEMINI_MODEL", "LLM_MODEL", "GEMINI_API",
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
