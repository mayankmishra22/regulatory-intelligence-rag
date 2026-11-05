import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import DocumentError, ModelUnavailable
from app.db.models import Chunk, ChunkEmbedding, Document, DocumentPage, ProcessingJob
from app.db.session import SessionLocal
from app.ingestion.chunking import split_pages
from app.ingestion.metadata import extract_metadata
from app.ingestion.pdf import extract_pdf
from app.providers.factory import create_provider

log = logging.getLogger(__name__)


def claim_job(db: Session) -> ProcessingJob | None:
    now = datetime.now(timezone.utc)
    expired = now - timedelta(minutes=30)
    job = db.scalar(
        select(ProcessingJob)
        .where(
            or_(
                (ProcessingJob.status == "queued") & (ProcessingJob.available_at <= now),
                (ProcessingJob.status == "processing") & (ProcessingJob.locked_at < expired),
            )
        )
        .order_by(ProcessingJob.created_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    if job is not None:
        job.status = "processing"
        job.locked_at = now
        job.attempts += 1
        document = db.get(Document, job.document_id)
        if document:
            document.status = "processing"
            document.error = None
        db.commit()
    return job


def process_job(job_id, provider=None, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    provider = provider or create_provider(settings)
    with SessionLocal() as db:
        job = db.get(ProcessingJob, job_id)
        if job is None or job.status != "processing":
            return
        document = db.get(Document, job.document_id)
        if document is None:
            return
        document_id = document.id
        storage_key = document.storage_key
    try:
        pdf_path = settings.storage_dir / storage_key
        pages = extract_pdf(pdf_path.read_bytes(), settings.max_pdf_pages)
        metadata = extract_metadata(pages)
        chunks = split_pages(pages, settings.chunk_words, settings.chunk_overlap_words)
        if not chunks:
            raise DocumentError("PDF does not contain indexable text")
        vectors = provider.embed([c.content for c in chunks])
        if len(vectors) != len(chunks):
            raise ModelUnavailable("Embedding batch count mismatch")
        with SessionLocal.begin() as db:
            document = db.get(Document, document_id)
            job = db.get(ProcessingJob, job_id)
            if document is None or job is None:
                return
            db.execute(delete(DocumentPage).where(DocumentPage.document_id == document_id))
            db.execute(delete(Chunk).where(Chunk.document_id == document_id))
            db.flush()
            db.add_all([DocumentPage(document_id=document_id, page_number=p.page_number,
                                     content=p.content) for p in pages])
            for chunk, vector in zip(chunks, vectors, strict=True):
                row = Chunk(document_id=document_id, page_number=chunk.page_number,
                            ordinal=chunk.ordinal, heading=chunk.heading, content=chunk.content)
                db.add(row)
                db.flush()
                db.add(ChunkEmbedding(chunk_id=row.id, model=settings.embedding_model, embedding=vector))
            document.page_count = len(pages)
            document.title = metadata.title or document.title
            document.issuer = metadata.issuer
            document.reference_number = metadata.reference_number
            document.publication_date = metadata.publication_date
            document.status = "ready"
            document.error = None
            job.status = "completed"
            job.error = None
        log.info("Document processed document_id=%s chunks=%s", document_id, len(chunks))
    except Exception as exc:
        # Do not leak traceback contents into user-facing API responses.
        log.exception("Document processing failed document_id=%s", document_id)
        with SessionLocal.begin() as db:
            job = db.get(ProcessingJob, job_id)
            document = db.get(Document, document_id)
            if job is None or document is None:
                return
            retryable = isinstance(exc, ModelUnavailable) and job.attempts < 3
            if retryable:
                job.status = "queued"
                job.available_at = datetime.now(timezone.utc) + timedelta(seconds=30 * job.attempts)
                document.status = "queued"
            else:
                job.status = "failed"
                document.status = "failed"
            job.error = type(exc).__name__
            document.error = "Model unavailable" if isinstance(exc, ModelUnavailable) else (
                str(exc) if isinstance(exc, DocumentError) else "Document processing failed"
            )


def run_once(provider=None, settings: Settings | None = None) -> bool:
    with SessionLocal() as db:
        job = claim_job(db)
    if job is None:
        return False
    process_job(job.id, provider=provider, settings=settings)
    return True
