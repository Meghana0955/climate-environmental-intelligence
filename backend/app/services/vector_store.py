"""
src/vector_store.py

Builds and manages a FAISS vector index over environmental knowledge chunks.

Responsibilities:
    - Create a FAISS index from chunk embeddings
    - Save the index and chunk metadata to disk so it is not rebuilt
      on every application start
    - Load an existing index from disk
    - Search the index for the top-k nearest neighbours of a query vector

Storage layout:
    vector_store/
        index.faiss      — FAISS binary index
        metadata.json    — list of chunk metadata dicts (text, source, etc.)
"""

import os
import json
from typing import List, Dict, Tuple, Optional

import numpy as np
import faiss

from app.services.embeddings import create_embeddings


VECTOR_STORE_DIR = "vector_store"
INDEX_PATH = os.path.join(VECTOR_STORE_DIR, "index.faiss")
METADATA_PATH = os.path.join(VECTOR_STORE_DIR, "metadata.json")

EMBEDDING_DIM = 384  # dimension produced by all-MiniLM-L6-v2


# ─────────────────────────────────────────────────────────────────────────────
# Build
# ─────────────────────────────────────────────────────────────────────────────

def build_vector_store(chunks: List[Dict]) -> Tuple[faiss.Index, List[Dict]]:
    """
    Create a FAISS index from a list of document chunks.

    Uses an IndexFlatIP (inner product) index.  Because embeddings are
    L2-normalised in embeddings.py, inner product == cosine similarity.

    Parameters
    ----------
    chunks : list of dict — output from text_splitter.split_documents()

    Returns
    -------
    (faiss.Index, list of chunk metadata dicts)
    """
    if not chunks:
        raise ValueError("Cannot build vector store: chunk list is empty.")

    texts = [chunk["text"] for chunk in chunks]
    embeddings = create_embeddings(texts)

    index = faiss.IndexFlatIP(EMBEDDING_DIM)
    index.add(embeddings)

    return index, chunks


def save_vector_store(index: faiss.Index, metadata: List[Dict]) -> None:
    """
    Persist the FAISS index and chunk metadata to disk.

    Parameters
    ----------
    index    : faiss.Index
    metadata : list of chunk dicts
    """
    os.makedirs(VECTOR_STORE_DIR, exist_ok=True)
    faiss.write_index(index, INDEX_PATH)
    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)


# ─────────────────────────────────────────────────────────────────────────────
# Load
# ─────────────────────────────────────────────────────────────────────────────

def load_vector_store() -> Tuple[Optional[faiss.Index], Optional[List[Dict]]]:
    """
    Load a previously saved FAISS index and metadata from disk.

    Returns
    -------
    (faiss.Index, list of chunk dicts)  if files exist
    (None, None)                        if no saved index is found
    """
    if not os.path.exists(INDEX_PATH) or not os.path.exists(METADATA_PATH):
        return None, None

    index = faiss.read_index(INDEX_PATH)
    with open(METADATA_PATH, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    return index, metadata


def vector_store_exists() -> bool:
    """Return True if a saved vector store is available on disk."""
    return os.path.exists(INDEX_PATH) and os.path.exists(METADATA_PATH)


# ─────────────────────────────────────────────────────────────────────────────
# Search
# ─────────────────────────────────────────────────────────────────────────────

def search_index(
    index: faiss.Index,
    metadata: List[Dict],
    query_embedding: np.ndarray,
    top_k: int = 5,
) -> List[Dict]:
    """
    Search the FAISS index for the top-k chunks most similar to the query.

    Parameters
    ----------
    index           : faiss.Index
    metadata        : list of chunk dicts (parallel to index)
    query_embedding : np.ndarray, shape (1, 384)
    top_k           : int — number of results to return

    Returns
    -------
    list of dict, each containing all chunk metadata fields plus:
        - similarity_score : float — cosine similarity (higher = more relevant)
    """
    if index is None or not metadata:
        return []

    k = min(top_k, index.ntotal)
    if k == 0:
        return []

    scores, indices = index.search(query_embedding, k)

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(metadata):
            continue  # FAISS returns -1 for empty slots
        chunk = dict(metadata[idx])
        chunk["similarity_score"] = round(float(score), 4)
        results.append(chunk)

    return results
