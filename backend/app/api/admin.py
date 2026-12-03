"""Knowledge-base management (admin only)."""

from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.knowledge import Chunk, Document
from app.models.user import User
from app.services.ingestion import IngestionError, ingest_text

router = APIRouter(prefix="/admin", tags=["admin"])

MAX_UPLOAD_BYTES = 200 * 1024
ALLOWED_SUFFIXES = (".txt", ".md")


class DocumentOut(BaseModel):
    id: int
    source: str
    title: str
    category: str
    chunks: int


def _out(doc: Document, chunks: int) -> DocumentOut:
    return DocumentOut(id=doc.id, source=doc.source, title=doc.title, category=doc.category, chunks=chunks)


@router.get("/documents", response_model=List[DocumentOut])
def list_documents(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Document, func.count(Chunk.id))
        .outerjoin(Chunk, Chunk.document_id == Document.id)
        .group_by(Document.id)
        .order_by(Document.source)
    ).all()
    return [_out(d, n) for d, n in rows]


@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form(default="", max_length=120),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Upload a .txt or .md file; it is chunked, embedded and searchable immediately."""
    name = file.filename or ""
    if not name.lower().endswith(ALLOWED_SUFFIXES):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only .txt and .md files are supported.")

    data = await file.read(MAX_UPLOAD_BYTES + 1)  # read one extra byte to detect oversize
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File is larger than 200 KB.")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File must be UTF-8 text.")

    try:
        doc = ingest_text(db, name, text, category)
    except IngestionError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    return _out(doc, len(doc.chunks))


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found.")
    db.delete(doc)
    db.commit()
