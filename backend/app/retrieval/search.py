import re
import uuid

from sqlalchemy import func, literal_column, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import Chunk, ChunkEmbedding, Document
from app.retrieval.fusion import Passage, reciprocal_rank_fusion


def _passage(row) -> Passage:
    chunk, document = row
    return Passage(chunk.id, document.id, document.title, chunk.page_number, chunk.content)


def _scope(statement, collection_id: uuid.UUID, document_ids: list[uuid.UUID] | None):
    statement = statement.where(
        Document.collection_id == collection_id, Document.status == "ready"
    )
    if document_ids is not None:
        statement = statement.where(Document.id.in_(document_ids))
    return statement


def lexical_rerank(question: str, passages: list[Passage]) -> list[Passage]:
    """Transparent local tie-breaker; not a cross-encoder."""
    terms = set(re.findall(r"\w+", question.lower())) - {
        "what", "does", "the", "a", "an", "of", "for", "and", "in", "is", "to", "are"
    }
    if not terms:
        return passages
    return sorted(
        passages,
        key=lambda p: (
            -(p.score + 0.004 * len(terms & set(re.findall(r"\w+", p.content.lower())))
              / max(len(terms), 1)),
            str(p.chunk_id),
        ),
    )


def hybrid_search(
    db: Session,
    question: str,
    query_vector: list[float],
    collection_id: uuid.UUID,
    settings: Settings,
    document_ids: list[uuid.UUID] | None = None,
    top_k: int | None = None,
) -> list[Passage]:
    limit = min(max((top_k or settings.retrieval_top_k) * 4, 12), 80)
    vector_query = _scope(
        select(Chunk, Document)
        .join(Document, Chunk.document_id == Document.id)
        .join(ChunkEmbedding, ChunkEmbedding.chunk_id == Chunk.id)
        .where(ChunkEmbedding.model == settings.embedding_model)
        .order_by(ChunkEmbedding.embedding.cosine_distance(query_vector))
        .limit(limit),
        collection_id, document_ids,
    )
    # Fixed regconfig literal to match expression GIN index.
    tsv = func.to_tsvector(literal_column("'english'"), Chunk.content)
    tsq = func.plainto_tsquery(literal_column("'english'"), question)
    lexical_query = _scope(
        select(Chunk, Document)
        .join(Document, Chunk.document_id == Document.id)
        .where(tsv.op("@@")(tsq))
        .order_by(func.ts_rank_cd(tsv, tsq).desc())
        .limit(limit),
        collection_id, document_ids,
    )
    vector = [_passage(row) for row in db.execute(vector_query).all()]
    lexical = [_passage(row) for row in db.execute(lexical_query).all()]
    merged = reciprocal_rank_fusion([vector, lexical])
    return lexical_rerank(question, merged)[: top_k or settings.retrieval_top_k]
