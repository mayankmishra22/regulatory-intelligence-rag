import httpx

from app.core.config import Settings, get_settings
from app.core.errors import ModelUnavailable
from app.providers.interfaces import Generation


class OllamaProvider:
    """One local HTTP adapter implementing both provider interfaces.

    Never sends document data to a hosted AI provider.
    """

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.model = self.settings.llm_model
        self.embedding_model = self.settings.embedding_model

    def _post(self, path: str, payload: dict) -> dict:
        try:
            with httpx.Client(base_url=self.settings.ollama_base_url, timeout=180.0) as client:
                response = client.post(path, json=payload)
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ModelUnavailable(
                "Local Ollama is unavailable. Start Ollama and pull the configured models."
            ) from exc

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        output: list[list[float]] = []
        for start in range(0, len(texts), 8):
            batch = texts[start : start + 8]
            result = self._post(
                "/api/embed", {"model": self.embedding_model, "input": batch, "truncate": False}
            )
            vectors = result.get("embeddings")
            if not isinstance(vectors, list) or len(vectors) != len(batch):
                raise ModelUnavailable("Embedding model returned an unexpected batch")
            for vector in vectors:
                if not isinstance(vector, list) or len(vector) != self.settings.embedding_dimensions:
                    raise ModelUnavailable(
                        "Embedding dimension mismatch; update the model/profile and reindex."
                    )
                output.append([float(x) for x in vector])
        return output

    def generate(self, system_prompt: str, user_prompt: str) -> Generation:
        result = self._post(
            "/api/chat",
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "format": "json",
                "stream": False,
                "options": {"temperature": 0},
            },
        )
        message = result.get("message") or {}
        content = message.get("content")
        if not isinstance(content, str):
            raise ModelUnavailable("Language model returned no response")
        return Generation(content, result.get("prompt_eval_count"), result.get("eval_count"))
