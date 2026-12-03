"""Integration test: needs the local Postgres with the knowledge base ingested
(run `alembic upgrade head` then `python -m scripts.ingest`). Skipped otherwise."""

import pytest
from sqlalchemy import func, select, text

from app.db.session import SessionLocal
from app.models.knowledge import Chunk
from app.services.retriever import format_context_for_llm, retrieve_relevant_documents


@pytest.fixture
def db():
    try:
        session = SessionLocal()
        session.execute(text("select 1"))
        if session.scalar(select(func.count()).select_from(Chunk)) == 0:
            pytest.skip("knowledge base not ingested")
    except Exception:
        pytest.skip("database not available")
    yield session
    session.close()


def test_pm25_question_hits_pollution_document(db):
    results = retrieve_relevant_documents(db, "How dangerous is PM2.5?", top_k=3)
    assert results[0]["source"] == "pollution.txt"
    assert 0 < results[0]["similarity_score"] <= 1


def test_empty_query_rejected(db):
    with pytest.raises(ValueError):
        retrieve_relevant_documents(db, "   ")


def test_context_formatting_labels_sources():
    ctx = format_context_for_llm([{"source": "a.txt", "category": "X", "text": "hello"}])
    assert "[Source 1: a.txt | Category: X]" in ctx
    assert format_context_for_llm([]).startswith("No relevant")
