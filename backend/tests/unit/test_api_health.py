from fastapi.testclient import TestClient

from app.main import app


def test_liveness_is_independent_of_ollama_and_database():
    with TestClient(app) as client:
        response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
