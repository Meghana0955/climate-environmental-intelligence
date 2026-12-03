import pytest

from app.services import llm


class Settings:
    llm_provider = "gemini"
    llm_api_key = "test-key-123"
    llm_model = "gemini-flash-latest"
    llm_max_output_tokens = 2048


def _client_factory(chunks=None, error=None):
    class Models:
        def generate_content_stream(self, **kwargs):
            if error:
                raise error
            return iter(chunks or [])

    class Client:
        def __init__(self, api_key):
            self.models = Models()

    return Client


class Chunk:
    def __init__(self, text):
        self.text = text


@pytest.fixture(autouse=True)
def _settings(monkeypatch):
    monkeypatch.setattr(llm, "get_settings", lambda: Settings())


@pytest.mark.parametrize(
    "message,kind",
    [
        ("400 INVALID_ARGUMENT. API key not valid. Please pass a valid API key.", "invalid_key"),
        ("429 RESOURCE_EXHAUSTED. Quota exceeded", "quota"),
        ("404 NOT_FOUND. models/gemini-9-flash is not found for API version v1beta", "bad_model"),
        ("403 PERMISSION_DENIED. User location is not supported", "permission"),
        ("500 something unexpected", "failed"),
    ],
)
def test_errors_are_classified(monkeypatch, message, kind):
    monkeypatch.setattr(llm.genai, "Client", _client_factory(error=Exception(message)))
    with pytest.raises(llm.LLMError) as caught:
        list(llm.stream_answer("q?", "ctx"))
    assert caught.value.kind == kind


def test_bad_model_message_names_the_model_and_the_check_command():
    err = llm.classify_error(Exception("404 NOT_FOUND"), "gemini-nope")
    assert "gemini-nope" in err.message and "scripts.check_llm" in err.message


def test_error_message_never_contains_the_raw_exception_or_key():
    err = llm.classify_error(Exception("boom test-key-123 secret details"), "m")
    assert "test-key-123" not in err.message and "secret" not in err.message


def test_empty_response_is_reported_not_saved_as_blank(monkeypatch):
    monkeypatch.setattr(llm.genai, "Client", _client_factory(chunks=[Chunk(""), Chunk(None)]))
    with pytest.raises(llm.LLMError) as caught:
        list(llm.stream_answer("q?", "ctx"))
    assert caught.value.kind == "empty"


def test_text_is_streamed_through(monkeypatch):
    monkeypatch.setattr(llm.genai, "Client", _client_factory(chunks=[Chunk("Hello "), Chunk("world")]))
    assert "".join(llm.stream_answer("q?", "ctx")) == "Hello world"
