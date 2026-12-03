"""
Load the knowledge base folder into Postgres.

Safe to re-run: a document is replaced when its filename already exists.

Usage (from backend/):
    python -m scripts.ingest
"""

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.document_loader import load_documents
from app.services.ingestion import ingest_text


def main() -> None:
    kb_dir = get_settings().knowledge_base_dir
    print(f"Loading documents from {kb_dir} ...")
    documents = load_documents(kb_dir)

    with SessionLocal() as db:
        for doc in documents:
            row = ingest_text(db, doc["source"], doc["text"], doc["category"])
            print(f"  {row.source}: {len(row.chunks)} chunks")
    print("Done.")


if __name__ == "__main__":
    main()
