import pytest

from app.services import llm


class Settings:
    llm_provider = "gemini"
    llm_api_key = "test-key-123"
    llm_model = "gemini-flash-latest"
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
        def __init__(self, api_key):
            self.interactions = Interactions()
            self.models = Models()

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
    assert sent["model"] == "gemini-flash-latest"
    assert sent["stream"] is True and sent["store"] is False          # stateless, nothing kept server-side
    assert "ONLY the provided knowledge-base context" in sent["system_instruction"]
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
    assert "LIVE DATA" not in Capture.kwargs["input"]


# ── generate_content API (fallback) ──────────────────────────────────────────

def test_generate_content_path_uses_system_instruction_and_thinking_level(monkeypatch, _settings):
    _settings.llm_api = "generate_content"
    monkeypatch.setattr(llm.genai, "Client", _client(events=[Chunk("Hello "), Chunk("world")]))
    assert run() == "Hello world"
    sent = Capture.kwargs
    cfg = sent["config"]
    assert sent["model"] == "gemini-flash-latest"
    assert "ONLY the provided knowledge-base context" in cfg.system_instruction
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
