import httpx
import pytest

from app.core.config import Settings
from app.core.errors import ModelUnavailable
from app.providers.ollama import OllamaProvider


def test_embedding_batch_and_dimension(monkeypatch):
    calls = []

    def handler(request):
        calls.append(request.url.path)
        assert request.url.path == "/api/embed"
        assert b'"truncate":false' in request.content
        import json
        payload = json.loads(request.content)
        return httpx.Response(200, json={"embeddings": [[0.1] * 768 for _ in payload["input"]]})

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: real_client(transport=transport, **kwargs))
    result = OllamaProvider(Settings(_env_file=None)).embed(["text"] * 9)
    assert len(result) == 9
    assert calls == ["/api/embed", "/api/embed"]


def test_embedding_dimension_mismatch_rejected(monkeypatch):
    transport = httpx.MockTransport(lambda _request: httpx.Response(200, json={"embeddings": [[0.1]]}))
    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: real_client(transport=transport, **kwargs))
    with pytest.raises(ModelUnavailable, match="dimension"):
        OllamaProvider(Settings(_env_file=None)).embed(["text"])


def test_chat_usage_from_local_response(monkeypatch):
    transport = httpx.MockTransport(lambda _request: httpx.Response(200, json={
        "message": {"content": '{"answer":"ok"}'},
        "prompt_eval_count": 45, "eval_count": 8,
    }))
    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: real_client(transport=transport, **kwargs))
    output = OllamaProvider(Settings(_env_file=None)).generate("system", "question")
    assert output.input_tokens == 45
    assert output.output_tokens == 8
