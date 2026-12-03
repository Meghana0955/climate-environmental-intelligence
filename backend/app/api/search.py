"""Knowledge-base search endpoint (retrieval only, no LLM)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.retriever import retrieve_relevant_documents

router = APIRouter(tags=["knowledge base"])


@router.get("/search")
def search(
    q: str = Query(..., min_length=2, max_length=500),
    top_k: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    """Return the chunks most similar to the query, with cosine similarity scores."""
    return {"query": q, "results": retrieve_relevant_documents(db, q, top_k)}
