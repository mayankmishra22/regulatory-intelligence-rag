import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import db_dependency, require_collection
from app.core.config import get_settings
from app.db.models import (
    Conversation, Document, Message, MessageCitation, QueryRun,
)
from app.domain.schemas import (
    AnswerOut, AskRequest, CitationOut, ConversationCreate, ConversationOut, MessageOut,
)
from app.generation.grounding import generate_grounded
from app.providers.factory import create_provider
from app.retrieval.search import hybrid_search

router = APIRouter(prefix="/v1", tags=["chat"])


@router.post("/conversations", response_model=ConversationOut, status_code=201)
def create_conversation(
    payload: ConversationCreate, db: Session = Depends(db_dependency)
):
    collection = require_collection(payload.collection_id, db)
    row = Conversation(collection_id=collection.id, title=payload.title)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(db: Session = Depends(db_dependency)):
    return list(db.scalars(select(Conversation).order_by(Conversation.created_at.desc())).all())


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
def list_messages(conversation_id: uuid.UUID, db: Session = Depends(db_dependency)):
    if not db.get(Conversation, conversation_id):
        raise HTTPException(404, "Conversation not found")
    messages = db.scalars(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at)
    ).all()
    result = []
    for row in messages:
        citations = db.scalars(select(MessageCitation).where(MessageCitation.message_id == row.id)).all()
        result.append(MessageOut(
            id=row.id, role=row.role, content=row.content,
            created_at=row.created_at, citations=[CitationOut.model_validate(c) for c in citations],
        ))
    return result


@router.post("/conversations/{conversation_id}/messages", response_model=AnswerOut)
def ask_question(
    conversation_id: uuid.UUID,
    payload: AskRequest,
    db: Session = Depends(db_dependency),
):
    conversation = db.get(Conversation, conversation_id)
    if not conversation:
        raise HTTPException(404, "Conversation not found")
    if payload.document_ids is not None:
        if len(set(payload.document_ids)) != len(payload.document_ids):
            raise HTTPException(422, "Duplicate document filters")
        found = db.scalars(select(Document).where(Document.id.in_(payload.document_ids))).all()
        if len(found) != len(payload.document_ids) or any(
            doc.collection_id != conversation.collection_id for doc in found
        ):
            raise HTTPException(400, "Document filters must belong to the conversation collection")

    settings = get_settings()
    provider = create_provider(settings)
    t0 = time.perf_counter()
    ready_docs = db.scalar(
        select(Document.id).where(
            Document.collection_id == conversation.collection_id, Document.status == "ready"
        ).limit(1)
    )
    if ready_docs is not None and payload.document_ids != []:
        vector = provider.embed([payload.question])[0]
        passages = hybrid_search(
            db, payload.question, vector, conversation.collection_id, settings,
            document_ids=payload.document_ids,
        )
    else:
        passages = []
    retrieval_ms = round((time.perf_counter() - t0) * 1000)
    t1 = time.perf_counter()
    grounded = generate_grounded(payload.question, passages, provider)
    generation_ms = round((time.perf_counter() - t1) * 1000)

    question = Message(conversation_id=conversation_id, role="user", content=payload.question)
    answer = Message(conversation_id=conversation_id, role="assistant", content=grounded.answer)
    db.add_all([question, answer])
    db.flush()
    citations = []
    by_id = {f"S{i}": passage for i, passage in enumerate(passages, 1)}
    for source_id in grounded.citation_ids:
        passage = by_id[source_id]
        row = MessageCitation(
            message_id=answer.id, chunk_id=passage.chunk_id, document_id=passage.document_id,
            source_id=source_id, document_title=passage.document_title,
            page_number=passage.page_number, excerpt=passage.content[:2600],
        )
        db.add(row)
        citations.append(CitationOut.model_validate(row))
    run = QueryRun(
        message_id=answer.id, retrieval_ms=retrieval_ms, generation_ms=generation_ms,
        llm_model=settings.llm_model, embedding_model=settings.embedding_model,
        input_tokens=grounded.input_tokens, output_tokens=grounded.output_tokens,
    )
    db.add(run)
    db.commit()
    return AnswerOut(
        message_id=answer.id, answer=grounded.answer,
        insufficient_evidence=grounded.insufficient_evidence, citations=citations,
        query_run_id=run.id, retrieval_ms=retrieval_ms, generation_ms=generation_ms,
        input_tokens=run.input_tokens, output_tokens=run.output_tokens,
    )
