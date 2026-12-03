"""
Load the knowledge base into Postgres.

Reads every .txt file in the knowledge-base folder, chunks it, embeds the
chunks and upserts them. Safe to re-run: a document is replaced when its
filename already exists.

Usage (from backend/):
    python -m scripts.ingest
"""

from sqlalchemy import delete

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.knowledge import Chunk, Document
from app.services.document_loader import load_documents
from app.services.embeddings import create_embeddings
from app.services.text_splitter import split_documents


def main() -> None:
    kb_dir = get_settings().knowledge_base_dir
    print(f"Loading documents from {kb_dir} ...")
    documents = load_documents(kb_dir)
    chunks = split_documents(documents)
    print(f"  {len(documents)} documents -> {len(chunks)} chunks")

    print("Embedding chunks (downloads the model on first run)...")
    vectors = create_embeddings([c["text"] for c in chunks])

    by_source = {}
    for chunk, vec in zip(chunks, vectors):
        by_source.setdefault(chunk["source"], []).append((chunk, vec))

    with SessionLocal() as db:
        for doc in documents:
            db.execute(delete(Document).where(Document.source == doc["source"]))
            row = Document(source=doc["source"], title=doc["title"], category=doc["category"])
            for i, (chunk, vec) in enumerate(by_source.get(doc["source"], [])):
                row.chunks.append(Chunk(chunk_index=i, text=chunk["text"], embedding=vec.tolist()))
            db.add(row)
        db.commit()
    print("Done.")


if __name__ == "__main__":
    main()
