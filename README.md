# Regulatory Intelligence — Evidence-grounded PDF Assistant

**Local-first, zero-cloud-billing RAG project** | FastAPI · PostgreSQL/pgvector · Ollama · React · Docker

> **Implementation status (November 2026):** Application source, local stack, ingest worker, hybrid retrieval, grounded generation, citations, UI, automated tests, and evaluation harness have been implemented in the repository. Runtime verification with a running PostgreSQL, Ollama models and frontend build is still required. No unmeasured benchmarks are presented as results. **Not production-ready or legal advice.**

## Problem

Financial circulars and compliance guidance can be long, overlapping, versioned and difficult to search. General-purpose chatbots may invent clauses or cite non-existent pages. This project accepts user-supplied *public or synthetic* PDFs, retrieves source passages, generates answers constrained to that evidence and provides inspectable PDF page citations.

## What works in the code

- Accepts text-extractable PDF uploads (15 MB / 150 pages by default), hashes duplicates and stores original bytes locally.
- Separate database-backed ingestion worker with job claiming, retry handling, page text extraction, word-overlap chunking and batch local embeddings.
- `pgvector` cosine search and PostgreSQL full-text search, fused with reciprocal rank fusion and a transparent lexical reranker.
- Local Ollama Qwen3 answer generation with structured source identifiers, backend citation validation and abstention for missing or uncited evidence.
- Conversations, persisted questions/answers, source passage snapshots and per-query token/latency metrics when supplied by Ollama.
- Responsive React document library, processing state, chat, citation expansion and original-PDF links.
- Pytest unit tests, an opt-in real-PostgreSQL integration test and an executable 50-question synthetic retrieval benchmark.

**Limitations:** digitally generated text PDFs only (no OCR), single trusted local user, no user authentication, no cross-encoder reranker, no automatic regulatory supersession determination, no provider other than Ollama implemented, non-streaming chat, no remote deployment. The lexical reranker is *not* claimed to be a neural reranker. A citation ID being valid is not proof that every generated claim is supported; human faithfulness evaluation remains necessary.

## Architecture

```mermaid
flowchart TD
  UI[React + Vite] --> API[FastAPI API]
  API --> DB[(PostgreSQL + pgvector)]
  API --> FS[(Local PDF volume)]
  API --> O[Ollama on host machine]
  W[Python ingest worker] --> DB
  W --> FS
  W --> O
  O --> LM[Qwen3 local LLM]
  O --> EM[nomic-embed-text embeddings]
```

**Upload:** client → PDF validation, SHA-256 and local file storage → document and processing job → worker → PDF page extraction → normalization → chunking → Ollama embedding → atomic persistence of pages/chunks/vectors → document marked `ready`.

**Question:** question → Ollama embedding → scoped vector + keyword search → RRF → lexical reranker → untrusted evidence packet → Ollama JSON response → backend validates citation IDs → saved response, source snapshots and metrics. A missing result or citation produces an abstention.

Architecture, schema, threats and decisions: [docs/architecture.md](docs/architecture.md) · [docs/data-model.md](docs/data-model.md).

## Requirements (all free/open source)

- Mac or Linux with Docker Engine / [Colima](https://github.com/abiosoft/colima) / Docker Desktop under terms applicable to you, and 8–16 GB RAM recommended for local models.
- [Ollama](https://ollama.com/) running **on the host**, not inside Docker.
- Free disk space for local Ollama models, Postgres volumes and PDFs.
- Python 3.12+ and Node.js 22 only for non-Docker development, tests or evaluation.

No credit card, GCP project, Vertex AI key or paid embedding API is required. There are no hosted model calls. Hardware, power, internet download and GitHub quota usage are not literally free resources; the setup deliberately creates **no cloud billing**.

## Run locally (Mac)

```bash
# Install/run Ollama on Mac, then download both local models:
ollama pull qwen3:4b-instruct
ollama pull nomic-embed-text
ollama list

# If Docker needs host-side Ollama access, allow Ollama to listen on the host interface
# appropriate for your environment (see docs/development.md).
cp .env.example .env
# Docker Compose reads .env for local-only database settings.
docker compose up --build -d

docker compose ps
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz
```

Open **http://localhost:5173** for the interface and **http://localhost:8000/docs** for OpenAPI.

If Ollama is only bound to `127.0.0.1`, Docker's `host.docker.internal` may not be able to reach it on some hosts. On macOS, if required, start Ollama with `OLLAMA_HOST=0.0.0.0:11434` and keep your firewall enabled; do not expose that port publicly. See [local development](docs/development.md) for troubleshooting and a non-Docker backend option.

### API example

```bash
curl -F 'file=@./public-circular.pdf' http://localhost:8000/v1/documents
curl http://localhost:8000/v1/documents
curl -X POST http://localhost:8000/v1/conversations \
  -H 'Content-Type: application/json' -d '{}'
# Use the returned conversation ID:
curl -X POST http://localhost:8000/v1/conversations/<CONVERSATION_ID>/messages \
  -H 'Content-Type: application/json' \
  -d '{"question":"What is the complaint resolution deadline?"}'
```

Document ingest is asynchronous. Wait for `ready` before asking. Pages in citations are physical PDF pages (1-indexed), not necessarily printed document page labels.

## Evaluate (no paid services)

```bash
python -m pip install 'reportlab>=4,<5' httpx
python evaluation/fixtures/build_synthetic_pdfs.py
python evaluation/run.py --load
# Wait until the five files are ready at /v1/documents
python evaluation/run.py --top-k 6
python evaluation/collect_answers.py # actual LLM responses and token/latency log
```

The dataset contains **50 synthetic questions** with expected document/page targets. The script saves actual retrieval Precision@K, Recall@K, MRR and latency to an ignored JSON file. It aborts if documents are not ready and does not invent results. Answer relevance, faithfulness and citation correctness require explicit independent human annotations; see [docs/evaluation.md](docs/evaluation.md). Model inference is locally billed at **₹0**, not guaranteed free of time/power costs.

## Tests and quality

```bash
python -m pip install -e './backend[dev]'
pytest backend/tests/unit -q
ruff check backend/app backend/tests evaluation
# Integration tests require a disposable PostgreSQL database with pgvector:
TEST_DATABASE_URL=postgresql+psycopg://rag:test_only@localhost:5432/rag_test pytest backend/tests/integration -q
cd frontend && npm install --no-audit --no-fund && npm run build
```

**Never point `TEST_DATABASE_URL` at a database containing real data:** the integration test drops and recreates its own tables. The GitHub Actions workflow runs only when manually dispatched to avoid unexpected private-repository minutes. See [docs/development.md](docs/development.md).

## Repository map

```text
backend/         FastAPI, business logic, providers, migrations, worker, tests
frontend/        React, TypeScript, upload/chat/citation UI, nginx
infra/           Local deployment notes
scripts/         Repository hygiene check
evaluation/      Synthetic PDF fixture generator, gold questions, metrics, runner
docs/            Architecture, data model, API, development, evaluation, security
.github/         Manual CI workflow
compose.yaml     PostgreSQL, migration, API, worker, frontend containers
```

## API and metadata

[docs/api.md](docs/api.md) covers endpoints and response formats. [docs/data-model.md](docs/data-model.md) documents `collections`, `documents`, `document_pages`, `chunks`, `chunk_embeddings`, `processing_jobs`, `conversations`, `messages`, `message_citations` and `query_runs`.

## Security and cost boundaries

- This is an unauthenticated local research tool. Docker binds web endpoints and PostgreSQL to `127.0.0.1`; do **not** make it internet-facing without authentication, access control and upload security hardening.
- Uploaded PDFs and generated reports are ignored by Git. `.env` is ignored. Never use confidential CAMS/customer documents.
- PDF text is treated as untrusted data, never model system instructions. Invalid or fabricated citation IDs fail validation. This is a mitigation, **not a proof** of prompt-injection immunity.
- Docker does not provision Cloud Run, Vertex AI, Cloud SQL or any paid cloud service.

## Documentation

- [Architecture and request flows](docs/architecture.md)
- [API](docs/api.md)
- [Schema](docs/data-model.md)
- [Development and troubleshooting](docs/development.md)
- [Evaluation and methodology](docs/evaluation.md)
- [Threat model](docs/security.md)
- [Roadmap and checklist](docs/roadmap.md)
- [Architecture decision: zero-cost local inference](docs/decisions/0001-zero-cost-local-first.md)

## Deployment status and roadmap

**Designed for local Docker Compose only.** Remote deployment is intentionally deferred because permanent free hosted database + local AI compute is not guaranteed, and any cloud billing violates this project's requirements. There are no screenshots or measured evaluation results until a full end-to-end run is completed. Upcoming work: verify full stack on Mac, improve source extraction/layout, add optional local neural reranker, expand measured evaluation, security hardening and screenshot/demo capture.

## License

Apache License 2.0. Synthetic fixture circulars are **fictional**, not authoritative regulatory guidance.
