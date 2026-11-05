import hashlib
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import db_dependency, require_collection
from app.core.config import get_settings
from app.db.models import Collection, Document, ProcessingJob
from app.domain.schemas import CollectionCreate, CollectionOut, DocumentOut

router = APIRouter(prefix="/v1", tags=["documents"])


@router.get("/collections", response_model=list[CollectionOut])
def list_collections(db: Session = Depends(db_dependency)):
    rows = db.scalars(select(Collection).order_by(Collection.created_at)).all()
    return list(rows)


@router.post("/collections", response_model=CollectionOut, status_code=201)
def create_collection(payload: CollectionCreate, db: Session = Depends(db_dependency)):
    name = payload.name.strip()
    if not name:
        raise HTTPException(422, "Collection name cannot be blank")
    row = Collection(name=name)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Collection name already exists") from exc
    db.refresh(row)
    return row


@router.post("/documents", response_model=DocumentOut, status_code=202)
def upload_document(
    file: UploadFile = File(...),
    collection_id: uuid.UUID | None = Form(default=None),
    db: Session = Depends(db_dependency),
):
    settings = get_settings()
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(415, "Only PDF files are supported")
    payload = file.file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(payload) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, "PDF exceeds configured size limit")
    if not payload.startswith(b"%PDF-"):
        raise HTTPException(415, "Invalid PDF file signature")
    collection = require_collection(collection_id, db)
    digest = hashlib.sha256(payload).hexdigest()
    existing = db.scalar(
        select(Document).where(Document.collection_id == collection.id, Document.sha256 == digest)
    )
    if existing:
        db.commit()
        return existing
    # Sanitized display name only; stored file path is an independent UUID.
    filename = re.sub(r"[^a-zA-Z0-9_. -]", "_", Path(file.filename).name)[:255] or "uploaded.pdf"
    document_id = uuid.uuid4()
    storage_key = f"{document_id}.pdf"
    path = settings.storage_dir / storage_key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    document = Document(
        id=document_id, collection_id=collection.id, filename=filename,
        title=filename[:-4] or filename, sha256=digest,
        storage_key=storage_key, size_bytes=len(payload), status="queued",
    )
    db.add(document)
    db.add(ProcessingJob(document_id=document_id))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        path.unlink(missing_ok=True)
        existing = db.scalar(
            select(Document).where(Document.collection_id == collection.id, Document.sha256 == digest)
        )
        if existing:
            return existing
        raise HTTPException(409, "Document already exists") from exc
    db.refresh(document)
    return document


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(
    collection_id: uuid.UUID | None = None,
    db: Session = Depends(db_dependency),
):
    query = select(Document).order_by(Document.created_at.desc())
    if collection_id is not None:
        query = query.where(Document.collection_id == collection_id)
    return list(db.scalars(query).all())


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(document_id: uuid.UUID, db: Session = Depends(db_dependency)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    return document


@router.get("/documents/{document_id}/file")
def download_document(document_id: uuid.UUID, db: Session = Depends(db_dependency)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    path = get_settings().storage_dir / document.storage_key
    if not path.is_file():
        raise HTTPException(404, "Original document unavailable")
    return FileResponse(
        path, media_type="application/pdf", filename=document.filename,
        content_disposition_type="inline",
    )


@router.post("/documents/{document_id}/retry", response_model=DocumentOut)
def retry_document(document_id: uuid.UUID, db: Session = Depends(db_dependency)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    if document.status != "failed":
        raise HTTPException(409, "Only failed documents can be retried")
    document.status = "queued"
    document.error = None
    db.add(ProcessingJob(document_id=document_id))
    db.commit()
    db.refresh(document)
    return document


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: uuid.UUID, db: Session = Depends(db_dependency)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    path = get_settings().storage_dir / document.storage_key
    db.delete(document)
    db.commit()
    path.unlink(missing_ok=True)
