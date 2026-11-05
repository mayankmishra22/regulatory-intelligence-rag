import time
import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.dependencies import db_dependency, require_collection
from app.core.config import get_settings
from app.providers.factory import create_provider
from app.retrieval.search import hybrid_search

router = APIRouter(prefix="/v1", tags=["retrieval"])


class SearchRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)
    collection_id: uuid.UUID | None = None
    document_ids: list[uuid.UUID] | None = None
    top_k: int = Field(default=6, ge=1, le=20)


@router.post("/search")
def search(request: SearchRequest, db: Session = Depends(db_dependency)):
    collection = require_collection(request.collection_id, db)
    settings = get_settings()
    start = time.perf_counter()
    provider = create_provider(settings)
    vector = provider.embed([request.question])[0]
    passages = hybrid_search(
        db, request.question, vector, collection.id, settings,
        document_ids=request.document_ids, top_k=request.top_k,
    )
    db.commit()
    return {
        "retrieval_ms": round((time.perf_counter() - start) * 1000),
        "embedding_model": settings.embedding_model,
        "passages": [
            {
                "source_id": f"S{i}", "chunk_id": str(p.chunk_id),
                "document_id": str(p.document_id), "document_title": p.document_title,
                "page_number": p.page_number, "content": p.content, "score": p.score,
            }
            for i, p in enumerate(passages, 1)
        ],
    }
