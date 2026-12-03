import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.llm import LLMError

CHUNK = {
    "text": "PM2.5 are fine particles that penetrate deep into the lungs.",
    "source": "pollution.txt", "category": "Particulate Matter", "title": "PM2.5 & PM10",
    "chunk_id": "pollution.txt#0", "similarity_score": 0.72,
}


def sign_up(client, email="asha@example.com"):
    res = client.post("/api/auth/register", json={"email": email, "name": "Asha", "password": "correct-horse-1"})
    assert res.status_code == 201


def parse_sse(text):
    events = []
    for block in text.strip().split("\n\n"):
        lines = block.split("\n")
        events.append((lines[0].removeprefix("event: "), json.loads(lines[1].removeprefix("data: "))))
    return events


@pytest.fixture
def client(db_client):
    sign_up(db_client)
    return db_client


@pytest.fixture
def mock_rag(monkeypatch):
    monkeypatch.setattr("app.api.chats.retrieve_relevant_documents", lambda db, q, top_k=5: [CHUNK])
    monkeypatch.setattr("app.api.chats.llm_available", lambda: True)
    monkeypatch.setattr("app.api.chats.stream_answer", lambda q, c, live=None: iter(["PM2.5 is ", "dangerous."]))


def new_chat(client):
    return client.post("/api/chats", json={}).json()["id"]


def test_chats_require_auth(db_client):
    assert db_client.get("/api/chats").status_code == 401


def test_chat_crud(client):
    chat_id = new_chat(client)
    assert client.patch(f"/api/chats/{chat_id}", json={"title": "Air"}).json()["title"] == "Air"
    assert [c["title"] for c in client.get("/api/chats").json()] == ["Air"]
    assert client.delete(f"/api/chats/{chat_id}").status_code == 204
    assert client.get("/api/chats").json() == []


def test_user_cannot_access_another_users_chat(client):
    chat_id = new_chat(client)
    other = TestClient(app)
    sign_up(other, "bob@example.com")
    assert other.get(f"/api/chats/{chat_id}/messages").status_code == 404
    assert other.delete(f"/api/chats/{chat_id}").status_code == 404
    assert other.post(f"/api/chats/{chat_id}/messages", json={"content": "hello there"}).status_code == 404


def test_streamed_answer_is_persisted_with_sources(client, mock_rag):
    chat_id = new_chat(client)
    res = client.post(f"/api/chats/{chat_id}/messages", json={"content": "How dangerous is PM2.5?"})
    assert res.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(res.text)
    assert [e for e, _ in events] == ["sources", "token", "token", "done"]
    assert events[0][1][0]["source"] == "pollution.txt"

    messages = client.get(f"/api/chats/{chat_id}/messages").json()
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[1]["content"] == "PM2.5 is dangerous."
    assert messages[1]["sources"][0]["similarity_score"] == 0.72
    assert client.get("/api/chats").json()[0]["title"] == "How dangerous is PM2.5?"


def test_out_of_scope_question_skips_the_llm(client, monkeypatch):
    low = {**CHUNK, "similarity_score": 0.05}
    monkeypatch.setattr("app.api.chats.retrieve_relevant_documents", lambda db, q, top_k=5: [low])
    monkeypatch.setattr("app.api.chats.stream_answer", lambda *a, **k: pytest.fail("LLM must not be called"))
    chat_id = new_chat(client)
    events = parse_sse(client.post(f"/api/chats/{chat_id}/messages", json={"content": "best pizza recipe"}).text)
    assert events[0] == ("sources", [])
    assert "couldn't find anything relevant" in events[1][1]


def test_without_api_key_returns_sources_and_notice(client, mock_rag, monkeypatch):
    monkeypatch.setattr("app.api.chats.llm_available", lambda: False)
    chat_id = new_chat(client)
    events = parse_sse(client.post(f"/api/chats/{chat_id}/messages", json={"content": "How dangerous is PM2.5?"}).text)
    assert events[0][1][0]["source"] == "pollution.txt"
    assert "no Gemini API key" in events[1][1]


def test_llm_failure_sends_error_event_and_saves_no_answer(client, mock_rag, monkeypatch):
    def failing(q, c, live=None):
        raise LLMError("quota", "The LLM quota is exhausted.")
        yield  # pragma: no cover

    monkeypatch.setattr("app.api.chats.stream_answer", failing)
    chat_id = new_chat(client)
    events = parse_sse(client.post(f"/api/chats/{chat_id}/messages", json={"content": "How dangerous is PM2.5?"}).text)
    assert events[-1][0] == "error" and events[-1][1]["kind"] == "quota"
    assert [m["role"] for m in client.get(f"/api/chats/{chat_id}/messages").json()] == ["user"]


def test_message_validation(client):
    chat_id = new_chat(client)
    assert client.post(f"/api/chats/{chat_id}/messages", json={"content": "x"}).status_code == 422


def test_saved_locations(client):
    body = {"name": "Bengaluru", "country": "India", "latitude": 12.97, "longitude": 77.59}
    created = client.post("/api/locations", json=body)
    assert created.status_code == 201
    assert client.post("/api/locations", json=body).status_code == 409
    assert len(client.get("/api/locations").json()) == 1

    other = TestClient(app)
    sign_up(other, "bob@example.com")
    assert other.get("/api/locations").json() == []
    assert other.delete(f"/api/locations/{created.json()['id']}").status_code == 404

    assert client.delete(f"/api/locations/{created.json()['id']}").status_code == 204


def test_message_flood_is_rate_limited(client, mock_rag):
    chat_id = new_chat(client)
    codes = [client.post(f"/api/chats/{chat_id}/messages", json={"content": "How dangerous is PM2.5?"}).status_code for _ in range(13)]
    assert codes[:12] == [200] * 12
    assert codes[12] == 429


def test_place_named_in_the_question_is_used_for_live_data(client, mock_rag, monkeypatch):
    from app.schemas.chat import LocationContext

    used = []
    monkeypatch.setattr(
        "app.api.chats.find_place_in_question",
        lambda q: LocationContext(name="Lincoln, England, United Kingdom", latitude=53.2, longitude=-0.5),
    )
    monkeypatch.setattr("app.api.chats._live_data_text", lambda loc: used.append(loc.name if loc else None) or "live")
    chat_id = new_chat(client)
    body = {"content": "Is the air safe to breathe in Lincoln today?",
            "location": {"name": "Chennai", "latitude": 13.0, "longitude": 80.2}}
    client.post(f"/api/chats/{chat_id}/messages", json=body)
    assert used == ["Lincoln, England, United Kingdom"]   # not the selected Chennai


def test_selected_place_is_used_when_the_question_names_none(client, mock_rag, monkeypatch):
    used = []
    monkeypatch.setattr("app.api.chats.find_place_in_question", lambda q: None)
    monkeypatch.setattr("app.api.chats._live_data_text", lambda loc: used.append(loc.name if loc else None) or "live")
    chat_id = new_chat(client)
    body = {"content": "Is the air safe to breathe today?", "location": {"name": "Chennai", "latitude": 13.0, "longitude": 80.2}}
    client.post(f"/api/chats/{chat_id}/messages", json=body)
    assert used == ["Chennai"]
