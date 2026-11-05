# Infrastructure notes

`compose.yaml` at the repository root defines local PostgreSQL/pgvector, one-shot migrations, FastAPI, worker and nginx frontend. The two named volumes retain PostgreSQL data and PDFs across restarts. Ollama is deliberately **not** containerized because the user's Mac can provide acceleration through its native runtime.

The `migrate` service runs Alembic before the API and worker launch. Do not expose any service beyond localhost. No Terraform, Cloud Run, Cloud SQL or paid deployment is provided.
