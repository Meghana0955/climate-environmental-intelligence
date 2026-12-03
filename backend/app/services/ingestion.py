"""Turn a text document into embedded chunks stored in Postgres."""

import re
from typing import Optional

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.knowledge import Chunk, Document
from app.services.document_loader import _extract_title, _infer_category
from app.services.embeddings import create_embeddings
from app.services.text_splitter import split_document

MAX_CHUNKS_PER_DOCUMENT = 500


class IngestionError(ValueError):
    """The document cannot be ingested (empty, too large, bad name)."""


def safe_filename(name: str) -> str:
    """Keep only a plain basename with letters, digits, dot, dash and underscore."""
    base = re.split(r"[\\/]", name or "")[-1].strip()
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", base)
    if not base or base.startswith("."):
        raise IngestionError("Invalid file name.")
    return base[:200]


def ingest_text(db: Session, filename: str, text: str, category: Optional[str] = None) -> Document:
    """
    Chunk, embed and store a document, replacing any existing one with the
    same filename (so re-uploading an edited file updates it).
    """
    text = text.strip()
    if not text:
        raise IngestionError("The document is empty.")

    source = safe_filename(filename)
    stem = re.sub(r"\.(txt|md)$", "", source)
    doc = {
        "text": text,
        "source": source,
        "category": (category or "").strip() or _infer_category(source),
        "title": _extract_title(text, fallback=stem.replace("_", " ").title()),
    }
    chunks = split_document(doc)
    if not chunks:
        raise IngestionError("The document produced no text chunks.")
    if len(chunks) > MAX_CHUNKS_PER_DOCUMENT:
        raise IngestionError(f"The document is too long (over {MAX_CHUNKS_PER_DOCUMENT} chunks).")

    vectors = create_embeddings([c["text"] for c in chunks])

    # Delete + insert in one transaction: a failure leaves the old version intact.
    db.execute(delete(Document).where(Document.source == source))
    row = Document(source=source, title=doc["title"], category=doc["category"])
    for i, (chunk, vec) in enumerate(zip(chunks, vectors)):
        row.chunks.append(Chunk(chunk_index=i, text=chunk["text"], embedding=vec.tolist()))
    db.add(row)
    db.commit()
    return row
