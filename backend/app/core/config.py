from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://rag:local_development_only@localhost:5432/rag"
    storage_dir: Path = Path("./data/documents")
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "qwen3:4b-instruct"
    embedding_model: str = "nomic-embed-text"
    embedding_dimensions: int = Field(default=768, ge=1)
    chunk_words: int = Field(default=450, ge=50)
    chunk_overlap_words: int = Field(default=60, ge=0)
    max_upload_mb: int = Field(default=15, ge=1)
    max_pdf_pages: int = Field(default=150, ge=1)
    retrieval_top_k: int = Field(default=6, ge=1, le=20)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    worker_poll_seconds: float = Field(default=3.0, gt=0)
    log_level: str = "INFO"

    @model_validator(mode="after")
    def validate_chunking(self):
        if self.chunk_overlap_words >= self.chunk_words:
            raise ValueError("chunk_overlap_words must be less than chunk_words")
        return self

    @property
    def origins(self) -> list[str]:
        return [s.strip() for s in self.cors_origins.split(",") if s.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
