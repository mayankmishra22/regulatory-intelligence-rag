# Architecture and component boundaries

## Architectural style

Single deployable FastAPI application plus a separate ingestion worker, backed by one PostgreSQL database and a local PDF filesystem. React is a static client. This is a **modular monolith**, not a microservice system. Neither the API nor the worker calls a managed/cloud AI provider by default.

```mermaid
flowchart LR
    B[Browser / React] --> HTTP[FastAPI HTTP handlers]
    HTTP --> USE[Use-case orchestration]
    USE --> PG[(PostgreSQL)]
    USE --> SRCH[Hybrid Retrieval]
    SRCH --> PG
    USE --> LLM[Ollama adapter]
    WORK[Worker process] --> PG
    WORK --> PDF[(Local PDF volume)]
    WORK --> PARSE[PDF parsing and chunking]
    PARSE --> LLM
    LLM --> MODELS[Local embeddings / Qwen3]
```

### Ingestion sequence

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant DB as PostgreSQL
    participant W as Worker
    participant FS as Local PDF store
    participant O as Ollama
    U->>API: POST /v1/documents (PDF)
    API->>API: Size/type/signature/hash validation
    API->>FS: Store bytes under generated UUID
    API->>DB: Create document and processing job
    API-->>U: 202 queued
    W->>DB: Claim job FOR UPDATE SKIP LOCKED
    W->>FS: Read PDF
    W->>W: Extract page text, normalize, chunk
    W->>O: POST /api/embed (batch)
    O-->>W: 768-dim vectors
    W->>DB: Commit pages, chunks, vectors atomically
    W->>DB: Set document ready
```

### Answer sequence

```mermaid
sequenceDiagram
    participant U as Browser
    participant API as Chat endpoint
    participant O as Ollama
    participant DB as PostgreSQL
    U->>API: Ask question + optional document filters
    API->>O: Embed question
    API->>DB: Cosine search + full-text search
    DB-->>API: Ranked candidate passages
    API->>API: RRF + lexical rerank + bounded context
    API->>O: Structured prompt with S1, S2... evidence IDs
    O-->>API: JSON answer + citation IDs
    API->>API: Validate cited IDs against retrieved list
    API->>DB: Store answer + citation snapshots + metrics
    API-->>U: Answer, citations, evidence excerpts
```

## Layer boundaries

| Module | Owns | Must not own |
| --- | --- | --- |
| `api/` | HTTP parsing, validation, response schemas | PDF chunking rules |
| `ingestion/` | extraction, chunking, durable jobs | HTTP or React |
| `providers/` | local Ollama HTTP and provider protocols | PostgreSQL persistence |
| `retrieval/` | vector/FTS ranking, RRF and reranking | answer prompt design |
| `generation/` | prompt, source ID validation and abstention | file storage |
| `db/` | relational models and session lifecycle | model prompts |
| `worker/` | ingestion scheduling/process loop | frontend |

## Indexing choices

Chunks are page-bounded for stable, physical PDF citations. Default chunk size 450 whitespace-separated words with 60-word overlap; this is **word-based**, not tokenizer-exact. A GIN index accelerates PostgreSQL `to_tsvector('english', content)` lexical search. Semantic ranking uses `cosine_distance` on a `vector(768)` column. Start with exact vector scans; add HNSW only after retrieval performance and corpus size justify it. Combining lists uses RRF (`k=60`), with transparent keyword-overlap reranking. Real cross-encoder reranking is not implemented.

## Provider seam

`EmbeddingProvider.embed(list[str])` and `LLMProvider.generate(system,user)` are Python protocols. `OllamaProvider` implements both. Query and ingestion require the same embedding model and dimension. Swapping embedding models requires **reindexing**; model names are stored per embedding so mismatched model retrieval is filtered. The initial migration statically defines 768 dimensions. Adding Gemini requires a new provider adapter and explicit no-billing review; it is **not part of this default stack**.

## Data integrity

Document status transitions: `queued` → `processing` → `ready` or `failed`. Temporary model outages are retried up to three attempts with a delay. Jobs use PostgreSQL `SKIP LOCKED` and can be reclaimed after a 30-minute stale lock. Page/chunk/vector writes are transactional. Duplicate byte-identical PDFs in the same collection reuse an existing document. Deletion removes indexed content and the original stored file. Citations snapshot document title/page/excerpt even if a source is deleted later.

**Known failure modes:** stale lease reclamation during genuinely long jobs, large PDF table layout extraction, malicious PDFs, incomplete legal supersession metadata, unavailable Ollama, generation whose IDs are valid but claims still misinterpret evidence, non-streaming long inference. See [security](security.md).
