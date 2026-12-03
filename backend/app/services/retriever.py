"""
Retrieval over the Postgres knowledge base.

Two modes:
  vector  — cosine similarity on pgvector embeddings (understands paraphrase).
  hybrid  — vector search plus Postgres full-text search, merged with
            reciprocal rank fusion (also finds exact terms, names and numbers).

Every result carries `similarity_score` (cosine, 0-1) regardless of mode, so
the UI and the out-of-scope guard have one consistent signal.

Public API:
    retrieve_relevant_documents(db, query, top_k, mode)
    format_context_for_llm(chunks)
"""

import re
from typing import Dict, List

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.knowledge import Chunk, Document
from app.services.embeddings import embed_query

CANDIDATES = 20   # how many hits each search contributes before fusion
RRF_K = 60        # standard reciprocal-rank-fusion constant
# Postgres full-text ranking has no inverse-document-frequency term, so common
# words ("climate", "warming") can rank noise highly. Keyword hits therefore
# count half as much as vector hits. Chosen by comparing 1.0 and 0.5 on the
# evaluation set (hit-rate@1 69.7% -> 75.8%); see scripts/eval_retrieval.py.
KEYWORD_WEIGHT = 0.5


def _vector_ids(db: Session, query_vec: List[float], n: int) -> List[int]:
    return list(
        db.scalars(select(Chunk.id).order_by(Chunk.embedding.cosine_distance(query_vec)).limit(n))
    )


def _keyword_ids(db: Session, query: str, n: int) -> List[int]:
    """
    Full-text search with OR semantics: a question like "What does the Kigali
    Amendment regulate?" should match on its distinctive words, not require
    every word. Stop words are dropped by the 'english' configuration.
    """
    terms = sorted({t.lower() for t in re.findall(r"[A-Za-z0-9]{2,}", query)})
    if not terms:
        return []
    ts_query = func.to_tsquery("english", " | ".join(terms))
    return list(
        db.scalars(
            select(Chunk.id)
            .where(Chunk.text_search.op("@@")(ts_query))
            .order_by(func.ts_rank_cd(Chunk.text_search, ts_query).desc())
            .limit(n)
        )
    )


def _fuse(rankings: List[List[int]], weights: List[float]) -> List[int]:
    """Weighted reciprocal rank fusion: score = sum of weight / (k + rank)."""
    scores: Dict[int, float] = {}
    for ranking, weight in zip(rankings, weights):
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + weight / (RRF_K + rank)
    return sorted(scores, key=lambda cid: (-scores[cid], cid))


def retrieve_relevant_documents(db: Session, query: str, top_k: int = 5, mode: str = "hybrid") -> List[Dict]:
    """
    Return the top_k most relevant chunks, best first.

    Raises ValueError for an empty query or an unknown mode.
    """
    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")
    if mode not in ("vector", "hybrid"):
        raise ValueError(f"Unknown retrieval mode: {mode}")

    query_vec = embed_query(query).tolist()
    ranked = _vector_ids(db, query_vec, CANDIDATES)
    if mode == "hybrid":
        ranked = _fuse([ranked, _keyword_ids(db, query, CANDIDATES)], [1.0, KEYWORD_WEIGHT])
    ranked = ranked[:top_k]
    if not ranked:
        return []

    # Cosine similarity for every returned chunk, including keyword-only hits.
    distance = Chunk.embedding.cosine_distance(query_vec)
    rows = {
        chunk.id: (chunk, doc, dist)
        for chunk, doc, dist in db.execute(
            select(Chunk, Document, distance.label("distance"))
            .join(Document, Chunk.document_id == Document.id)
            .where(Chunk.id.in_(ranked))
        ).all()
    }

    results = []
    for chunk_id in ranked:
        chunk, doc, dist = rows[chunk_id]
        results.append(
            {
                "text": chunk.text,
                "source": doc.source,
                "category": doc.category,
                "title": doc.title,
                "chunk_id": f"{doc.source}#{chunk.chunk_index}",
                "similarity_score": round(1.0 - float(dist), 4),
            }
        )
    return results


def format_context_for_llm(chunks: List[Dict]) -> str:
    """Assemble retrieved chunks into one labelled context block for the prompt."""
    if not chunks:
        return "No relevant information found in the knowledge base."

    sections = []
    for i, chunk in enumerate(chunks, start=1):
        source = chunk.get("source", "unknown")
        category = chunk.get("category", "")
        text = chunk.get("text", "").strip()
        sections.append(f"[Source {i}: {source} | Category: {category}]\n{text}")

    return "\n\n---\n\n".join(sections)
