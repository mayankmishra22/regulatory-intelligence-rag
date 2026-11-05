import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)


class CollectionOut(BaseModel):
    id: uuid.UUID
    name: str

    model_config = {"from_attributes": True}


class DocumentOut(BaseModel):
    id: uuid.UUID
    collection_id: uuid.UUID
    filename: str
    title: str
    sha256: str
    size_bytes: int
    page_count: int | None
    status: str
    issuer: str | None
    reference_number: str | None
    publication_date: date | None
    error: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationCreate(BaseModel):
    collection_id: uuid.UUID | None = None
    title: str = Field(default="New conversation", min_length=1, max_length=255)


class ConversationOut(BaseModel):
    id: uuid.UUID
    collection_id: uuid.UUID
    title: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)
    document_ids: list[uuid.UUID] | None = Field(default=None, max_length=30)


class CitationOut(BaseModel):
    source_id: str
    chunk_id: uuid.UUID | None
    document_id: uuid.UUID | None
    document_title: str
    page_number: int
    excerpt: str

    model_config = {"from_attributes": True}


class AnswerOut(BaseModel):
    message_id: uuid.UUID
    answer: str
    insufficient_evidence: bool
    citations: list[CitationOut]
    query_run_id: uuid.UUID
    retrieval_ms: int
    generation_ms: int
    input_tokens: int | None
    output_tokens: int | None


class MessageOut(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    created_at: datetime
    citations: list[CitationOut] = Field(default_factory=list)
