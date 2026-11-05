# Database schema

PostgreSQL 16 and `pgvector` extension. SQLAlchemy models live in `backend/app/db/models.py`; Alembic initial revision lives in `backend/alembic/versions/0001_initial.py`.

```mermaid
erDiagram
  collections ||--o{ documents : contains
  collections ||--o{ conversations : scopes
  documents ||--o{ document_pages : stores
  documents ||--o{ chunks : yields
  documents ||--o{ processing_jobs : processed_by
  chunks ||--o{ chunk_embeddings : represented_by
  conversations ||--o{ messages : includes
  messages ||--o{ message_citations : cites
  messages ||--o{ query_runs : measured_by
  chunks ||--o{ message_citations : evidence
```

| Table | Principal columns and constraints |
| --- | --- |
| collections | UUID primary key, unique name, created timestamp |
| documents | UUID, collection FK, sanitized display filename, title, SHA-256, UUID storage key, byte size, page count, status, optional issuer/reference/publication date, timestamp; unique(collection, SHA-256) |
| document_pages | UUID, document FK, physical 1-indexed page number, normalized text; unique(document,page) |
| chunks | UUID, document FK, page, ordinal, heading, text, chunker version; unique(document,ordinal); GIN full-text expression index |
| chunk_embeddings | UUID, chunk FK, embedding model name, `vector(768)`; unique(chunk,model) |
| processing_jobs | UUID, document FK, state, attempts, available timestamp, lock timestamp, error, created timestamp |
| conversations | UUID, collection FK, title, timestamp |
| messages | UUID, conversation FK, role, content, created timestamp |
| message_citations | UUID, message FK, nullable chunk/document FKs, source token, title/page/excerpt snapshots |
| query_runs | UUID, assistant message FK, retrieval/generation milliseconds, model names, optional input/output token counts |

## Decisions and limitations

- Source citations come from persisted chunks and the user's original PDF file, **not** from free-form LLM page-number output.
- A physical PDF page may have a different printed page number. OCR and printed-page label detection are not implemented.
- The first schema pins vector dimensions to 768. Model name identifies embeddings; dimension and preprocessing version should eventually be normalized to an explicit profile table before expanding to multiple embedding families.
- Document effective dates and supersession relationships are **not yet automatically extracted**. The optional issuer, reference and publication date fields are currently unused; conflicting regulations must be reviewed by humans.
- Initial Alembic migration snapshots ORM tables with `create_all`; subsequent schema modifications must be explicit revision scripts.
- Full-text search uses English stemming. No multilingual language detection is implemented.
- Document deletion relies on referential `ON DELETE` behavior and ORM cascades; indexed content is removed while saved citation snapshots persist.
