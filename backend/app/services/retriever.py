"""
src/retriever.py

High-level retrieval interface that combines:
    - Query embedding (via embeddings.py)
    - FAISS similarity search (via vector_store.py)
    - Deduplication of results by source

Public API:
    retrieve_relevant_documents(query, index, metadata, top_k=5)
"""

from typing import List, Dict, Optional

import faiss

from app.services.embeddings import embed_query
from app.services.vector_store import search_index


def retrieve_relevant_documents(
    query: str,
    index: faiss.Index,
    metadata: List[Dict],
    top_k: int = 5,
) -> List[Dict]:
    """
    Retrieve the most relevant knowledge-base chunks for a user query.

    Pipeline:
        1. Convert the query text to an embedding vector.
        2. Search the FAISS index for the top-k nearest neighbours.
        3. Return the chunks with their similarity scores.

    Parameters
    ----------
    query    : str          — user question (non-empty)
    index    : faiss.Index  — loaded FAISS index
    metadata : list[dict]   — parallel metadata list
    top_k    : int          — number of chunks to retrieve

    Returns
    -------
    list of dict with fields:
        - text             : str   — chunk text
        - source           : str   — filename
        - category         : str   — document category
        - title            : str   — document title
        - chunk_id         : str
        - similarity_score : float — cosine similarity (0–1 range since
                                     embeddings are L2-normalised)

    Raises
    ------
    ValueError  if query is empty
    RuntimeError if index or metadata is None
    """
    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if index is None or metadata is None:
        raise RuntimeError(
            "Vector store is not initialised. "
            "Call build_vector_store() or load_vector_store() first."
        )

    query_embedding = embed_query(query)
    results = search_index(index, metadata, query_embedding, top_k=top_k)
    return results


def format_context_for_llm(chunks: List[Dict]) -> str:
    """
    Assemble retrieved chunks into a single context string for the LLM prompt.

    Each chunk is labelled with its source so the LLM can cite it.

    Parameters
    ----------
    chunks : list of dict — output of retrieve_relevant_documents()

    Returns
    -------
    str — formatted context block
    """
    if not chunks:
        return "No relevant information found in the knowledge base."

    sections = []
    for i, chunk in enumerate(chunks, start=1):
        source = chunk.get("source", "unknown")
        category = chunk.get("category", "")
        text = chunk.get("text", "").strip()
        sections.append(
            f"[Source {i}: {source} | Category: {category}]\n{text}"
        )

    return "\n\n---\n\n".join(sections)
