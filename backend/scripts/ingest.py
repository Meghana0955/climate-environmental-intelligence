"""
Load the knowledge base folder into Postgres.

Safe to re-run: a document is replaced when its filename already exists.
With --if-empty it does nothing when the library already has documents, so it can run on every
deploy (it only does work the first time, when the hosted database is still empty).

Usage (from backend/):
    python -m scripts.ingest
    python -m scripts.ingest --if-empty
"""

import sys
from typing import Callable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.knowledge import Document
from app.services.document_loader import load_documents
from app.services.ingestion import ingest_text


def run(if_empty: bool = False, session_factory: Callable[[], Session] = SessionLocal, loader=load_documents) -> int:
    """Load the library. Returns how many documents were ingested (0 if skipped)."""
    with session_factory() as db:
        existing = db.scalar(select(func.count()).select_from(Document)) or 0
        if if_empty and existing > 0:
            print(f"Library already has {existing} documents; nothing to do.")
            return 0

        kb_dir = get_settings().knowledge_base_dir
        print(f"Loading documents from {kb_dir} ...")
        documents = loader(kb_dir)
        for doc in documents:
            row = ingest_text(db, doc["source"], doc["text"], doc["category"])
            print(f"  {row.source}: {len(row.chunks)} chunks")
    print("Done.")
    return len(documents)


def main() -> None:
    run(if_empty="--if-empty" in sys.argv)


if __name__ == "__main__":
    main()
