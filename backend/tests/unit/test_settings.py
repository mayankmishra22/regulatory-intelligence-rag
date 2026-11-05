import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_overlapping_chunks_rejected():
    with pytest.raises(ValidationError):
        Settings(chunk_words=50, chunk_overlap_words=50)


def test_defaults_are_local_only():
    cfg = Settings(_env_file=None)
    assert cfg.ollama_base_url.startswith("http")
    assert cfg.embedding_dimensions == 768
    assert "localhost" in cfg.database_url
