"""Knowledge-base search endpoint (retrieval only, no LLM)."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.retriever import retrieve_relevant_documents

router = APIRouter(tags=["knowledge base"])


@router.get("/search")
def search(
    q: str = Query(..., min_length=2, max_length=500),
    top_k: int = Query(5, ge=1, le=20),
    mode: Literal["vector", "hybrid"] = "hybrid",
    db: Session = Depends(get_db),
):
    """Return the best-matching chunks, each with its cosine similarity score."""
    return {"query": q, "results": retrieve_relevant_documents(db, q, top_k, mode)}
