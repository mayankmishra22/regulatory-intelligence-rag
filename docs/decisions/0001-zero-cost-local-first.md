# ADR-0001: Local-only inference and no paid hosting

**Status:** Accepted for initial implementation (November 2026).

## Context

User requirement is strict ₹0 in third-party/cloud billing. Vertex AI, Cloud Run, managed PostgreSQL and other hosted services could incur charges. Public or synthetic PDFs are enough for development. The developer has a local Mac and wants a GitHub portfolio project.

## Decision

- Ollama runs on the Mac with `qwen3:4b-instruct` for generation and `nomic-embed-text` for 768-dimensional embeddings.
- Local PostgreSQL 16 with pgvector holds relational and embedding data.
- PDFs live in a local Docker volume, with a separate local worker handling asynchronous jobs.
- React is served locally through nginx. No paid cloud service is provisioned.
- Public deployment remains out of scope unless a genuinely guaranteed no-billing solution exists and authentication/security are added.
- GitHub Actions has `workflow_dispatch` only to reduce unexpected private repository minutes.

## Tradeoffs

- **Pros:** repeatable offline inference after model downloads, no API key leakage, control over RAG and storage, predictable external bill of zero.
- **Cons:** user hardware must have adequate RAM, inference can be slow, macOS model serving is a prerequisite, no always-on public demo, no managed backups/observability/SLA.
- Local power/network/model download expenses and any applicable Docker Desktop/GitHub usage charges are outside the promise of no *cloud/API billing*.
- A Gemini adapter may be added in the future only if the free-service terms and zero-billing design are independently verified. No Gemini or Vertex AI connector is currently implemented.
