"""Real PostgreSQL+pgvector test; run only with TEST_DATABASE_URL set.

Requires a disposable test database. Never point this variable at production.
"""
import io
import os

import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

pytestmark = pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="Requires TEST_DATABASE_URL")


class LocalFakeProvider:
    model = "fake-llm"
    embedding_model = "nomic-embed-text"

    def __init__(self, *_args, **_kwargs):
        pass

    def embed(self, texts):
        return [[1.0] + [0.0] * 767 for _ in texts]

    def generate(self, system_prompt, user_prompt):
        from app.providers.interfaces import Generation
        return Generation('{"answer":"Three working days [S1]","citation_ids":["S1"],"insufficient_evidence":false}', 20, 8)


def pdf_fixture() -> bytes:
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf)
    pdf.drawString(50, 700, "Synthetic complaint circular requires acknowledgement within three working days.")
    pdf.showPage()
    pdf.save()
    return buf.getvalue()


def test_real_db_document_to_cited_answer(tmp_path, monkeypatch):
    from app.api import chat as chat_api
    from app.api import documents as docs_api
    from app.api.dependencies import db_dependency
    from app.api import search as search_api
    from app.core.config import Settings
    from app.db.base import Base
    from app.db import models  # noqa: F401
    from app.ingestion import jobs
    from app.main import app

    db_url = os.environ["TEST_DATABASE_URL"]
    engine = create_engine(db_url)
    with engine.begin() as c:
        c.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Base.metadata.drop_all(c)
        Base.metadata.create_all(c)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    settings = Settings(_env_file=None, database_url=db_url, storage_dir=tmp_path)
    monkeypatch.setattr(docs_api, "get_settings", lambda: settings)
    monkeypatch.setattr(chat_api, "get_settings", lambda: settings)
    monkeypatch.setattr(search_api, "get_settings", lambda: settings)
    monkeypatch.setattr(jobs, "SessionLocal", sessions)
    monkeypatch.setattr(chat_api, "create_provider", LocalFakeProvider)
    monkeypatch.setattr(search_api, "create_provider", LocalFakeProvider)

    def test_db():
        with sessions() as session:
            yield session

    app.dependency_overrides[db_dependency] = test_db
    try:
        with TestClient(app) as client:
            result = client.post("/v1/documents", files={"file": ("test.pdf", pdf_fixture(), "application/pdf")})
            assert result.status_code == 202, result.text
            doc_id = result.json()["id"]
            with sessions() as session:
                job = jobs.claim_job(session)
                assert job is not None
                job_id = job.id
            jobs.process_job(job_id, provider=LocalFakeProvider(), settings=settings)
            assert client.get(f"/v1/documents/{doc_id}").json()["status"] == "ready"
            conversation = client.post("/v1/conversations", json={}).json()
            answer = client.post(f"/v1/conversations/{conversation['id']}/messages",
                                 json={"question": "When should complaints be acknowledged?"})
            assert answer.status_code == 200, answer.text
            assert answer.json()["citations"][0]["page_number"] == 1
            assert answer.json()["citations"][0]["document_id"] == doc_id
            assert client.get(f"/v1/documents/{doc_id}/file").status_code == 200
    finally:
        app.dependency_overrides.clear()
        with engine.begin() as c:
            Base.metadata.drop_all(c)
        engine.dispose()
