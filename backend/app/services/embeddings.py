"""
Local text embeddings with fastembed (ONNX runtime).

Uses the same all-MiniLM-L6-v2 model as before (384 dimensions) but without
PyTorch, which keeps the deployed image small and cold starts fast.
Vectors are L2-normalised, so cosine similarity == dot product.
"""

from typing import List, Optional

import numpy as np
from fastembed import TextEmbedding

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIM = 384

_model: Optional[TextEmbedding] = None  # lazy-loaded on first use


def _get_model() -> TextEmbedding:
    global _model
    if _model is None:
        _model = TextEmbedding(model_name=MODEL_NAME)
    return _model


def _normalise(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return (vectors / np.clip(norms, 1e-12, None)).astype(np.float32)


def create_embeddings(texts: List[str]) -> np.ndarray:
    """Embed many texts. Returns an array of shape (len(texts), 384)."""
    if not texts:
        return np.empty((0, EMBEDDING_DIM), dtype=np.float32)
    vectors = np.array(list(_get_model().embed(texts)), dtype=np.float32)
    return _normalise(vectors)


def embed_query(query: str) -> np.ndarray:
    """Embed one query. Returns a 1-D array of length 384."""
    if not query or not query.strip():
        raise ValueError("Query text cannot be empty.")
    return create_embeddings([query.strip()])[0]
