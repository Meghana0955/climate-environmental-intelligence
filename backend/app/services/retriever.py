"""
Retrieval over the pgvector-backed knowledge base.

Public API:
    retrieve_relevant_documents(db, query, top_k)
    format_context_for_llm(chunks)
"""

from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import Chunk, Document
from app.services.embeddings import embed_query


def retrieve_relevant_documents(db: Session, query: str, top_k: int = 5, mode: str = "vector") -> List[Dict]:
    """
    Return the top_k chunks closest to the query by cosine similarity.

    pgvector's cosine_distance is in [0, 2]; similarity = 1 - distance, which
    matches the 0-1 scores the old FAISS inner-product search produced for
    normalised vectors.

    Raises ValueError for an empty query.
    """
    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")
    if mode != "vector":
        raise NotImplementedError(f"Unknown retrieval mode: {mode}")

    query_vec = embed_query(query).tolist()
    distance = Chunk.embedding.cosine_distance(query_vec)

    rows = db.execute(
        select(Chunk, Document, distance.label("distance"))
        .join(Document, Chunk.document_id == Document.id)
        .order_by(distance)
        .limit(top_k)
    ).all()

    return [
        {
            "text": chunk.text,
            "source": doc.source,
            "category": doc.category,
            "title": doc.title,
            "chunk_id": f"{doc.source}#{chunk.chunk_index}",
            "similarity_score": round(1.0 - float(dist), 4),
        }
        for chunk, doc, dist in rows
    ]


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
