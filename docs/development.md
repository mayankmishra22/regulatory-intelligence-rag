# Local development and operations

## Environment

- macOS or Linux, Ollama installed on host, Docker Engine/Colima or Docker Desktop per its license, free disk for model weights and PDF files.
- For Python-only backend development: Python >=3.12. For frontend: Node 22.
- This project **does not require a Google Cloud project, API key, credit card or hosted database**.

## Setup

```bash
cp .env.example .env
ollama pull qwen3:4b-instruct
ollama pull nomic-embed-text
ollama list
ollama serve   # only if not already running as a Mac service

docker compose up --build -d
docker compose logs -f worker
```

Open `http://localhost:5173` and check `curl http://localhost:8000/readyz`. Ollama defaults to port 11434; the backend/worker reach it via `http://host.docker.internal:11434`. Test from the Mac: `curl http://localhost:11434/api/tags`. If Docker cannot reach the host Ollama, review Ollama's bind address; on macOS a temporary launch with `OLLAMA_HOST=0.0.0.0:11434 ollama serve` may be necessary. **Do not forward or expose port 11434 to the internet.**

### Smaller hardware

Choose a local Ollama model that fits your RAM and change `LLM_MODEL` in `.env` (for example, if locally available, `qwen3:1.7b`). The prompt expects structured JSON and source IDs; verify its output before claiming quality. Do **not** change the embedding model to one with a different dimension without a database migration/reindex. Default `nomic-embed-text` is 768-dimensional.

## API and worker development outside Docker

```bash
# Start only database; use host-relative DSN for local Python.
docker compose up -d db
cd backend
python -m pip install -e '.[dev]'
export DATABASE_URL=postgresql+psycopg://rag:local_development_only@localhost:5432/rag
export STORAGE_DIR=../data/documents
export OLLAMA_BASE_URL=http://localhost:11434
alembic upgrade head
uvicorn app.main:app --reload --port 8000
# In another shell from backend/ with the same exports:
python -m app.worker.main
```

For frontend development from `frontend/`: `npm install --no-audit --no-fund` then `npm run dev`; Vite proxies `/v1` to localhost:8000. There is no need to put API credentials into frontend assets.

## Operations

```bash
docker compose ps
docker compose logs -f api worker
docker compose exec db psql -U rag -d rag -c 'SELECT status, count(*) FROM documents GROUP BY status;'
docker compose exec db psql -U rag -d rag -c 'SELECT count(*) FROM chunk_embeddings;'
docker compose down          # preserve Postgres and PDF volumes
docker compose down -v       # DESTRUCTIVE: deletes all stored data
```

The migration container runs Alembic before the API/worker start. The DB volume and PDF volume preserve data across `down`/`up`. A duplicate is checked by SHA-256 **within its collection**. Processing statuses are `queued`, `processing`, `ready` and `failed`. Failed documents can be requeued with `POST /v1/documents/{id}/retry`.

## Testing

```bash
python -m pip install -e './backend[dev]'
pytest backend/tests/unit -q
ruff check backend/app backend/tests evaluation
```

Real integration test: run a **disposable** PostgreSQL `rag_test` database with pgvector enabled and set `TEST_DATABASE_URL`. The integration test **drops and recreates its test tables**; never use the main `rag` database for this variable. `TEST_DATABASE_URL=... pytest backend/tests/integration -q`.

The GitHub Actions workflow is `workflow_dispatch` only. Avoid running it if your GitHub free-tier minutes are depleted or a spending cap is not configured. GitHub Actions is not a paid hosting service here.

## Common failures

| Symptom | Cause / response |
| --- | --- |
| API health passes but UI cannot answer | Ollama unreachable or missing models; check `ollama list` and container host connectivity |
| Document stuck in queued | Worker not running; `docker compose logs worker` |
| Document failed with `No usable text` | Scanned PDF/OCR required; only text-based PDFs are supported |
| Embedding dimension mismatch | Wrong local embedding model; restore `nomic-embed-text` or plan schema migration |
| Missing `vector` extension | Run migrations against pgvector image; never start against vanilla Postgres without extension |
| 413 upload error | PDF larger than `MAX_UPLOAD_MB` |
| SQL connection failed | DATABASE_URL host should be `db` inside Docker and `localhost` outside Docker |
| 502 answer error | Model returned missing/invalid source identifiers or malformed JSON; see logs |
| Docker services build slowly | Cold Python/Node dependency installation and local model pulls need internet initially |

## Secret and Git checks

```bash
git status --short
git diff --cached --stat
python scripts/check_repository.py
git log --oneline -8
```

Do not add uploaded documents, `.env`, production credentials or local evaluation run outputs to Git. `scripts/check_repository.py` is intentionally a heuristic scanner; it does not replace a full security audit or GitHub secret scanning.
