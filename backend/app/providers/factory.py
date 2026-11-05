"""Composition root for model providers.

A second provider can be introduced here without changing ingestion, retrieval
or HTTP endpoint business logic. Only the local Ollama provider is supported.
"""
from app.core.config import Settings, get_settings
from app.providers.ollama import OllamaProvider


def create_provider(settings: Settings | None = None) -> OllamaProvider:
    return OllamaProvider(settings or get_settings())
