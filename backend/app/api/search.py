"""Knowledge-base search endpoint (retrieval only, no LLM)."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.knowledge import Chunk, Document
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


@router.get("/library/status")
def library_status(db: Session = Depends(get_db)):
    """How much is loaded. Zero passages means the knowledge base was never ingested into this database."""
    documents = db.scalar(select(func.count()).select_from(Document)) or 0
    passages = db.scalar(select(func.count()).select_from(Chunk)) or 0
    return {"documents": documents, "passages": passages, "ready": passages > 0}
