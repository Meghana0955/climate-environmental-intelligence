import pytest

from app.services import llm


class Settings:
    llm_provider = "gemini"
    llm_api_key = "test-key-123"
    llm_model = "gemini-main"
    llm_fallback_model = ""
    llm_timeout_seconds = 20
    llm_api = "interactions"
    llm_thinking_level = "low"
    llm_max_output_tokens = 2048


class Capture:
    """Records what the code sends to the (fake) Gemini client."""
    kwargs = None


def _client(events=None, error=None):
    """A fake genai.Client exposing both APIs."""

    class Interactions:
        def create(self, **kwargs):
            Capture.kwargs = kwargs
            if error:
                raise error
            return iter(events or [])

    class Models:
        def generate_content_stream(self, **kwargs):
            Capture.kwargs = kwargs
            if error:
                raise error
            return iter(events or [])

    class Client:
        def __init__(self, api_key, http_options=None):
            self.interactions = Interactions()
            self.models = Models()
            Capture.http_options = http_options

    return Client


class Delta:
    def __init__(self, text, type="text"):
        self.type, self.text = type, text


class Event:
    def __init__(self, text, event_type="step.delta", type="text"):
        self.event_type = event_type
        self.delta = Delta(text, type)


class Chunk:  # generate_content chunk
    def __init__(self, text, finish=None):
        self.text = text
        self.candidates = [type("C", (), {"finish_reason": type("R", (), {"name": finish})()})()] if finish else []


@pytest.fixture(autouse=True)
def _settings(monkeypatch):
    s = Settings()
    monkeypatch.setattr(llm, "get_settings", lambda: s)
    return s


def run(question="q?", ctx="ctx", live=None):
    return "".join(llm.stream_answer(question, ctx, live))


# ── Interactions API (default) ───────────────────────────────────────────────

def test_interactions_streams_text_deltas_only(monkeypatch):
    events = [
        Event("", event_type="interaction.created"),
        Event("Hello "),
        Event("(thinking)", type="thought"),
        Event("world"),
        Event("", event_type="step.stop"),
    ]
    monkeypatch.setattr(llm.genai, "Client", _client(events=events))
    assert run() == "Hello world"


def test_interactions_request_follows_the_docs(monkeypatch):
    monkeypatch.setattr(llm.genai, "Client", _client(events=[Event("ok")]))
    run("What is PM2.5?", "[Source 1: a.txt | Category: X]\nPM2.5 is small.", live="Location: Chennai")
    sent = Capture.kwargs
    assert sent["model"] == "gemini-main"
    assert sent["timeout"] == 20.0
    assert sent["stream"] is True and sent["store"] is False          # stateless, nothing kept server-side
    assert "ONLY the KNOWLEDGE BASE CONTEXT" in sent["system_instruction"]
    assert "ONLY" not in sent["input"]                                  # rules are not mixed into user input
    assert "What is PM2.5?" in sent["input"] and "LIVE DATA" in sent["input"] and "Chennai" in sent["input"]
    assert sent["generation_config"] == {"max_output_tokens": 2048, "thinking_level": "low"}
    assert "temperature" not in str(sent)                               # ignored by newer Flash models


def test_empty_thinking_level_is_omitted(monkeypatch, _settings):
    _settings.llm_thinking_level = ""
    monkeypatch.setattr(llm.genai, "Client", _client(events=[Event("ok")]))
    run()
    assert Capture.kwargs["generation_config"] == {"max_output_tokens": 2048}


def test_no_live_data_section_when_absent(monkeypatch):
    monkeypatch.setattr(llm.genai, "Client", _client(events=[Event("ok")]))
    run()
    sent = Capture.kwargs["input"]
    assert "LIVE DATA (from Open-Meteo" not in sent and "none provided" in sent
    assert "AIR QUALITY GUIDE" not in sent


# ── generate_content API (fallback) ──────────────────────────────────────────

def test_generate_content_path_uses_system_instruction_and_thinking_level(monkeypatch, _settings):
    _settings.llm_api = "generate_content"
    monkeypatch.setattr(llm.genai, "Client", _client(events=[Chunk("Hello "), Chunk("world")]))
    assert run() == "Hello world"
    sent = Capture.kwargs
    cfg = sent["config"]
    assert sent["model"] == "gemini-main"
    assert "ONLY the KNOWLEDGE BASE CONTEXT" in cfg.system_instruction
    assert cfg.max_output_tokens == 2048
    assert cfg.thinking_config.thinking_level.name == "LOW"
    assert cfg.temperature is None


def test_generate_content_safety_block_is_reported(monkeypatch, _settings):
    _settings.llm_api = "generate_content"
    monkeypatch.setattr(llm.genai, "Client", _client(events=[Chunk("", finish="SAFETY")]))
    with pytest.raises(llm.LLMError) as caught:
        run()
    assert caught.value.kind == "blocked"


# ── Errors ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "message,kind",
    [
        ("400 INVALID_ARGUMENT. API key not valid. Please pass a valid API key.", "invalid_key"),
        ("429 RESOURCE_EXHAUSTED. Quota exceeded", "quota"),
        ("404 NOT_FOUND. models/gemini-9-flash is not found for API version v1beta", "bad_model"),
        ("403 PERMISSION_DENIED. User location is not supported", "permission"),
        ("400 INVALID_ARGUMENT. thinking_level is not supported by this model", "bad_request"),
        ("503 UNAVAILABLE. This model is currently experiencing high demand.", "overloaded"),
        ("504 DEADLINE_EXCEEDED: the request timed out", "timeout"),
        ("500 something unexpected", "failed"),
    ],
)
def test_errors_are_classified(monkeypatch, message, kind):
    monkeypatch.setattr(llm.genai, "Client", _client(error=Exception(message)))
    with pytest.raises(llm.LLMError) as caught:
        run()
    assert caught.value.kind == kind


def test_bad_model_message_names_the_model_and_the_check_command():
    err = llm.classify_error(Exception("404 NOT_FOUND"), "gemini-nope")
    assert "gemini-nope" in err.message and "scripts.check_llm" in err.message


def test_error_message_never_contains_the_raw_exception_or_key():
    err = llm.classify_error(Exception("boom test-key-123 secret details"), "m")
    assert "test-key-123" not in err.message and "secret" not in err.message


def test_empty_response_is_reported_not_saved_as_blank(monkeypatch):
    monkeypatch.setattr(llm.genai, "Client", _client(events=[Event(""), Event("", event_type="step.stop")]))
    with pytest.raises(llm.LLMError) as caught:
        run()
    assert caught.value.kind == "empty"


# ── Fallback model ───────────────────────────────────────────────────────────

def _two_model_client(behaviours):
    """A fake client whose behaviour depends on the model: 'ok', an Exception, or 'empty'."""
    calls = []

    class Interactions:
        def create(self, **kwargs):
            calls.append(kwargs["model"])
            what = behaviours[kwargs["model"]]
            if isinstance(what, Exception):
                raise what
            return iter([] if what == "empty" else [Event("from " + kwargs["model"])])

    class Client:
        def __init__(self, api_key, http_options=None):
            self.interactions = Interactions()

    return Client, calls


def test_overloaded_model_falls_back_to_the_fallback_model(monkeypatch, _settings):
    _settings.llm_fallback_model = "gemini-lite"
    client, calls = _two_model_client({"gemini-main": Exception("503 UNAVAILABLE high demand"), "gemini-lite": "ok"})
    monkeypatch.setattr(llm.genai, "Client", client)
    assert run() == "from gemini-lite"
    assert calls == ["gemini-main", "gemini-lite"]


def test_missing_model_also_falls_back(monkeypatch, _settings):
    _settings.llm_fallback_model = "gemini-lite"
    client, calls = _two_model_client({"gemini-main": Exception("404 NOT_FOUND model is not found"), "gemini-lite": "ok"})
    monkeypatch.setattr(llm.genai, "Client", client)
    assert run() == "from gemini-lite"


def test_a_bad_key_is_not_retried_on_another_model(monkeypatch, _settings):
    _settings.llm_fallback_model = "gemini-lite"
    client, calls = _two_model_client({"gemini-main": Exception("400 API key not valid"), "gemini-lite": "ok"})
    monkeypatch.setattr(llm.genai, "Client", client)
    with pytest.raises(llm.LLMError) as caught:
        run()
    assert caught.value.kind == "invalid_key" and calls == ["gemini-main"]


def test_fallback_error_is_reported_when_both_models_fail(monkeypatch, _settings):
    _settings.llm_fallback_model = "gemini-lite"
    busy = Exception("503 UNAVAILABLE")
    client, calls = _two_model_client({"gemini-main": busy, "gemini-lite": busy})
    monkeypatch.setattr(llm.genai, "Client", client)
    with pytest.raises(llm.LLMError) as caught:
        run()
    assert caught.value.kind == "overloaded" and calls == ["gemini-main", "gemini-lite"]


def test_empty_reply_from_the_main_model_tries_the_fallback(monkeypatch, _settings):
    _settings.llm_fallback_model = "gemini-lite"
    client, calls = _two_model_client({"gemini-main": "empty", "gemini-lite": "ok"})
    monkeypatch.setattr(llm.genai, "Client", client)
    assert run() == "from gemini-lite"


def test_no_fallback_when_it_is_the_same_model_or_disabled(monkeypatch, _settings):
    client, calls = _two_model_client({"gemini-main": Exception("503 UNAVAILABLE")})
    monkeypatch.setattr(llm.genai, "Client", client)
    with pytest.raises(llm.LLMError):
        run()
    assert calls == ["gemini-main"]


def test_fallback_is_never_used_after_text_was_streamed(monkeypatch, _settings):
    _settings.llm_fallback_model = "gemini-lite"
    calls = []

    class Interactions:
        def create(self, **kwargs):
            calls.append(kwargs["model"])
            def gen():
                yield Event("partial answer ")
                raise Exception("503 UNAVAILABLE mid-stream")
            return gen()

    class Client:
        def __init__(self, api_key, http_options=None):
            self.interactions = Interactions()

    monkeypatch.setattr(llm.genai, "Client", Client)
    received = []
    with pytest.raises(llm.LLMError) as caught:
        for piece in llm.stream_answer("q?", "ctx"):
            received.append(piece)
    assert received == ["partial answer "] and calls == ["gemini-main"] and caught.value.kind == "overloaded"


# ── Hard deadline ────────────────────────────────────────────────────────────

def test_a_model_that_never_answers_is_abandoned_and_the_fallback_is_used(monkeypatch, _settings):
    import time

    _settings.llm_fallback_model = "gemini-lite"
    _settings.llm_timeout_seconds = 0.3
    calls = []

    class Interactions:
        def create(self, **kwargs):
            calls.append(kwargs["model"])
            if kwargs["model"] == "gemini-main":
                time.sleep(2)  # the SDK retrying a busy model
                return iter([Event("too late")])
            return iter([Event("from fallback")])

    class Client:
        def __init__(self, api_key, http_options=None):
            self.interactions = Interactions()

    monkeypatch.setattr(llm.genai, "Client", Client)
    started = time.monotonic()
    assert run() == "from fallback"
    assert time.monotonic() - started < 1.5   # did not wait for the slow model
    assert calls == ["gemini-main", "gemini-lite"]


def test_timeout_is_reported_when_there_is_no_fallback(monkeypatch, _settings):
    import time

    _settings.llm_timeout_seconds = 0.2

    class Interactions:
        def create(self, **kwargs):
            time.sleep(1)
            return iter([])

    class Client:
        def __init__(self, api_key, http_options=None):
            self.interactions = Interactions()

    monkeypatch.setattr(llm.genai, "Client", Client)
    with pytest.raises(llm.LLMError) as caught:
        run()
    assert caught.value.kind == "timeout" and "gemini-main" in caught.value.message


# ── Prompt content ───────────────────────────────────────────────────────────

def test_live_readings_come_with_the_air_quality_guide(monkeypatch):
    monkeypatch.setattr(llm.genai, "Client", _client(events=[Event("ok")]))
    run("Is the air safe in Lincoln today?", "ctx", live="Location: Lincoln, England\nPM2.5: 12 ug/m3 (Moderate)")
    sent = Capture.kwargs["input"]
    assert "Location: Lincoln, England" in sent and "LIVE DATA (from Open-Meteo" in sent
    for band in ("Good", "Moderate", "Unhealthy for Sensitive Groups", "Unhealthy", "Very Unhealthy", "Hazardous"):
        assert band in sent
    assert "N95" in sent and "HEPA" in sent


def test_guide_bands_match_the_ones_the_app_reports():
    from app.services.air_quality_api import PM25_THRESHOLDS

    labels = {label for _, label in PM25_THRESHOLDS}
    assert all(label in llm.AIR_QUALITY_GUIDE for label in labels)
    for cutoff in (5, 15, 25, 35, 75):
        assert any(limit == cutoff for limit, _ in PM25_THRESHOLDS)
        assert str(cutoff) in llm.AIR_QUALITY_GUIDE


def test_system_prompt_demands_a_direct_natural_answer():
    prompt = llm._SYSTEM_PROMPT
    assert "Start with a direct answer" in prompt
    assert "Never just list the data" in prompt
    assert "different place" in prompt                 # mismatch between question and readings
    assert "region and country" in prompt              # ambiguous names such as Lincoln
    assert "file name in parentheses" in prompt
    assert "Only say you cannot help if nothing supplied is relevant" in prompt  # no reflexive refusal
