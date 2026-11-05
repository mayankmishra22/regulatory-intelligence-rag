# Engineering roadmap and implementation checklist

Status is based on **source implementation**, not an assertion of passing integration tests.

| Phase | Source status | Validation gate remaining |
| --- | --- | --- |
| 0. Architecture | Completed design | Review with maintainer |
| 1. Repository | Local Git and files prepared | Create private GitHub repository and verify remote commits |
| 2. Backend | FastAPI, schema, Alembic, REST API implemented | Run DB-backed smoke tests |
| 3. PDF processing | Validation, parsing, chunking, durable worker implemented | Real-world PDF regression corpus |
| 4. Embeddings | Local Ollama batch embeddings + pgvector storage implemented | Ollama/pgvector integration run |
| 5. Retrieval | Vector + FTS + RRF + lexical rerank implemented | Measure retrieval quality and latency |
| 6. Generation | JSON source IDs, abstention, citations implemented | Model-backed faithfulness and injection testing |
| 7. Frontend | React UI, upload, history, evidence expansion implemented | TypeScript build + screenshot/demo |
| 8. Evaluation | 50-question synthetic dataset, evaluation harness and manual scorer implemented | Run benchmark and expand to >=50 questions |
| 9. Quality | Unit/integration tests and manual CI created | Execute full suite and fix any environment-specific issues |
| 10. Deployment | Compose local stack created | Full Mac verification; **no paid cloud deployment** |
| 11. Documentation | Architecture/API/security/development/evaluation docs written | Replace unknown results with measured values and add screenshots |

## Remaining engineering work before portfolio release

1. Run end-to-end on a Mac with `ollama pull ...`, `docker compose up --build` and real PDF fixture uploads.
2. Run the unit/integration suite, frontend build, and manually dispatched CI without exceeding GitHub's included free-tier minutes.
3. Measure the benchmark. Do not claim accuracy without 50+ manually checked questions, negative examples, and source-level audit.
4. Add OCR, layout-aware table support, supersession/version reasoning, authenticated access and local neural reranking only when justified.
5. Capture actual UI screenshots (not mockups) and publish a demo walkthrough based on real functionality.

## Interview discussion points

- Exact vector scan versus HNSW; why a small corpus does not automatically need approximate indexing.
- Why RRF fuses ordinal rankings instead of incompatible score scales.
- Why citations are mapped to stored chunk identities instead of generated free-text page numbers.
- Distinction between citation existence and answer faithfulness.
- Why model embeddings cannot be mixed across spaces without reindexing.
- How SKIP LOCKED, retries and atomic commits prevent partial search visibility.
- Why local Ollama avoids hosted API charges but not compute cost and memory requirements.
