# API contract — implemented endpoints

Base: `http://localhost:8000`. OpenAPI UI: `/docs`; schema: `/openapi.json`. All IDs are UUID strings. No authentication (local use only).

| Verb | URL | Request / response |
| --- | --- | --- |
| GET | `/healthz` | `{ "status": "ok" }` |
| GET | `/readyz` | DB readiness; 200 or 503 |
| GET | `/v1/collections` | List collections |
| POST | `/v1/collections` | JSON `{ "name": "..." }`; 201 |
| POST | `/v1/documents` | `multipart/form-data` PDF file and optional `collection_id`; 202 |
| GET | `/v1/documents?collection_id=...` | Documents with status/error/page count |
| GET | `/v1/documents/{id}` | Document metadata |
| GET | `/v1/documents/{id}/file` | Original `application/pdf` inline |
| POST | `/v1/documents/{id}/retry` | Requeue failed document |
| DELETE | `/v1/documents/{id}` | Delete document and index; 204 |
| POST | `/v1/conversations` | JSON optional `collection_id`, `title`; 201 |
| GET | `/v1/conversations` | Conversation list |
| GET | `/v1/conversations/{id}/messages` | Message history with citations |
| POST | `/v1/conversations/{id}/messages` | JSON `{ "question": "...", "document_ids": null }`; answer |
| POST | `/v1/search` | JSON question, optional filters, `top_k`; ranked passages for reproducible retrieval evaluation |

## Example upload

```bash
curl -X POST http://localhost:8000/v1/documents \
  -F 'file=@/path/to/public-circular.pdf'
```

Returns `202` and a document with `status: "queued"`. Poll `GET /v1/documents/{id}` until `ready` or `failed`. Byte-identical reuploads to the same collection return the existing document; no second processing job is created.

## Example conversation and answer

```bash
curl -X POST http://localhost:8000/v1/conversations \
  -H 'Content-Type: application/json' -d '{}'

curl -X POST http://localhost:8000/v1/conversations/<UUID>/messages \
  -H 'Content-Type: application/json' \
  -d '{"question":"When must complaints be acknowledged?"}'
```

Shape of a successful answer (illustrative **schema example**, not measured model output):

```json
{
  "message_id": "00000000-0000-0000-0000-000000000001",
  "answer": "The document requires acknowledgement within three working days.",
  "insufficient_evidence": false,
  "citations": [{
    "source_id": "S1",
    "chunk_id": "00000000-0000-0000-0000-000000000002",
    "document_id": "00000000-0000-0000-0000-000000000003",
    "document_title": "synthetic-complaints-2025",
    "page_number": 1,
    "excerpt": "Each complaint ..."
  }],
  "query_run_id": "00000000-0000-0000-0000-000000000004",
  "retrieval_ms": 0,
  "generation_ms": 0,
  "input_tokens": null,
  "output_tokens": null
}
```

Latency zeros and placeholder UUIDs above are **not performance results**. Actual response uses live IDs/timings from the running stack.

`POST /v1/search` allows evaluation without generation:

```json
{"question":"How long do we retain complaints?","top_k":6}
```

Returns `{ "retrieval_ms": <int>, "embedding_model": "...", "passages": [{"source_id":"S1","chunk_id":"...","document_id":"...","document_title":"...","page_number":1,"content":"...","score":0.01}] }`.

## Error handling

- `413` upload too large, `415` unsupported file/signature, `422` schema validation, `404` unknown resource, `409` duplicate collection or illegal retry, `503` Ollama unavailable, `502` LLM produced invalid or fabricated citations.
- PDF corruption or scanned-only text is usually surfaced later as document status `failed` with a sanitized error, not an upload-time synchronous exception.
- Model tokens may be null if Ollama does not provide usage fields. Estimated billing cost is not reported because only local inference is used.

## Data security

No authentication, rate limits, CSRF protection or multi-tenant access controls. This API is explicitly **not safe for internet exposure**. Serve on loopback, avoid confidential PDFs and add authentication before any sharing.
