"""Integration test: needs the local Postgres with the knowledge base ingested
(run `alembic upgrade head` then `python -m scripts.ingest`). Skipped otherwise."""

import pytest
from sqlalchemy import func, select, text

from app.db.session import SessionLocal
from app.models.knowledge import Chunk
from app.services.retriever import _fuse, format_context_for_llm, retrieve_relevant_documents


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


def test_hybrid_finds_an_exact_term_that_wording_alone_misses(db):
    results = retrieve_relevant_documents(db, "What does the Kigali Amendment regulate?", top_k=5, mode="hybrid")
    assert any("Kigali Amendment" in r["text"] for r in results)


def test_unknown_mode_rejected(db):
    with pytest.raises(ValueError):
        retrieve_relevant_documents(db, "climate", mode="magic")


def test_fusion_rewards_agreement_between_rankings():
    # chunk 2 is 2nd in both lists, chunk 1 is 1st in only one: agreement wins.
    assert _fuse([[1, 2], [3, 2]], [1.0, 1.0])[0] == 2


def test_fusion_weight_lets_one_ranking_count_less():
    assert _fuse([[1], [2]], [1.0, 0.5]) == [1, 2]
    assert _fuse([[1], [2]], [0.5, 1.0]) == [2, 1]
