import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.services.ingestion import ingest_text
from scripts import ingest

DOC = {"text": "# Peat\n\nPeatlands store large amounts of carbon in waterlogged soils for thousands of years.",
       "source": "peat.txt", "category": "Land", "title": "Peat"}


@pytest.fixture
def session_factory(test_engine):
    Session = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    with test_engine.begin() as conn:
        conn.execute(text("TRUNCATE documents RESTART IDENTITY CASCADE"))
    yield Session
    with test_engine.begin() as conn:
        conn.execute(text("TRUNCATE documents RESTART IDENTITY CASCADE"))


# ── scripts.ingest --if-empty ────────────────────────────────────────────────

def test_ingest_if_empty_loads_the_library_into_an_empty_database(session_factory):
    count = ingest.run(if_empty=True, session_factory=session_factory, loader=lambda d: [DOC])
    assert count == 1
    with session_factory() as db:
        assert db.execute(text("select count(*) from chunks")).scalar() >= 1


def test_ingest_if_empty_does_nothing_when_documents_exist(session_factory):
    with session_factory() as db:
        ingest_text(db, "peat.txt", DOC["text"])

    def must_not_be_called(_dir):
        raise AssertionError("the loader must not run when the library is already loaded")

    assert ingest.run(if_empty=True, session_factory=session_factory, loader=must_not_be_called) == 0


def test_plain_ingest_still_reloads_when_documents_exist(session_factory):
    with session_factory() as db:
        ingest_text(db, "peat.txt", DOC["text"])
    assert ingest.run(if_empty=False, session_factory=session_factory, loader=lambda d: [DOC]) == 1


# ── /api/library/status ──────────────────────────────────────────────────────

def test_status_reports_an_empty_library(db_client, session_factory):
    body = db_client.get("/api/library/status").json()
    assert body == {"documents": 0, "passages": 0, "ready": False}


def test_status_reports_a_loaded_library(db_client, session_factory):
    with session_factory() as db:
        ingest_text(db, "peat.txt", DOC["text"])
    body = db_client.get("/api/library/status").json()
    assert body["documents"] == 1 and body["passages"] >= 1 and body["ready"] is True


# ── the chat explains which problem it is ────────────────────────────────────

def _ask(client, question="How dangerous is PM2.5?"):
    client.post("/api/auth/register", json={"email": "lib@example.com", "name": "L", "password": "correct-horse-1"})
    chat_id = client.post("/api/chats", json={}).json()["id"]
    res = client.post(f"/api/chats/{chat_id}/messages", json={"content": question})
    return res.text


def test_empty_library_is_reported_as_such_not_as_off_topic(db_client, session_factory, monkeypatch):
    monkeypatch.setattr("app.api.chats.retrieve_relevant_documents", lambda db, q, top_k=5: [])
    out = _ask(db_client)
    assert "library on this server is empty" in out and "couldn't find anything relevant" not in out


def test_genuinely_off_topic_question_gets_the_polite_refusal(db_client, session_factory, monkeypatch):
    with session_factory() as db:
        ingest_text(db, "peat.txt", DOC["text"])
    monkeypatch.setattr("app.api.chats.retrieve_relevant_documents", lambda db, q, top_k=5: [])
    out = _ask(db_client, "best pizza recipe in town")
    assert "couldn't find anything relevant" in out and "library on this server is empty" not in out
