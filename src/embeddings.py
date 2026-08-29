"""
src/embeddings.py

Wraps the Sentence Transformer model for generating text embeddings.

Model: all-MiniLM-L6-v2
    - 384-dimensional embeddings
    - Fast inference, small memory footprint
    - Well-suited for semantic similarity tasks
    - Fully local — no API key required

The model is loaded once at module level and reused across all calls
to avoid the overhead of repeated initialisation.
"""

import numpy as np
from typing import List
from sentence_transformers import SentenceTransformer


# Load once when this module is first imported.
# Streamlit's @st.cache_resource handles caching at the app level,
# but this module-level singleton prevents double-loading in tests.
_MODEL_NAME = "all-MiniLM-L6-v2"
_model: SentenceTransformer = None  # lazy-loaded on first use


def _get_model() -> SentenceTransformer:
    """Return the shared embedding model, loading it if necessary."""
    global _model
    if _model is None:
        _model = SentenceTransformer(_MODEL_NAME)
    return _model


def create_embeddings(texts: List[str]) -> np.ndarray:
    """
    Convert a list of text strings into embedding vectors.

    Parameters
    ----------
    texts : list of str — document chunks or any text

    Returns
    -------
    np.ndarray of shape (len(texts), 384), dtype float32
    """
    if not texts:
        return np.empty((0, 384), dtype=np.float32)

    model = _get_model()
    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True,  # cosine similarity via inner product
    )
    return embeddings.astype(np.float32)


def embed_query(query: str) -> np.ndarray:
    """
    Convert a single query string into an embedding vector.

    Parameters
    ----------
    query : str — user question

    Returns
    -------
    np.ndarray of shape (1, 384), dtype float32
    """
    if not query or not query.strip():
        raise ValueError("Query text cannot be empty.")

    model = _get_model()
    embedding = model.encode(
        [query.strip()],
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    return embedding.astype(np.float32)
