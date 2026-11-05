import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.api.search import router as search_router
from app.core.config import get_settings
from app.core.errors import InvalidModelOutput, ModelUnavailable
from app.core.logging import configure_logging
from app.db.session import engine

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)
app = FastAPI(title="Regulatory Intelligence", version="0.1.0", description="Local-first RAG API")
app.add_middleware(
    CORSMiddleware, allow_origins=settings.origins, allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"], allow_headers=["Content-Type"],
)
app.include_router(documents_router)
app.include_router(chat_router)
app.include_router(search_router)


@app.exception_handler(ModelUnavailable)
def model_unavailable(_request: Request, _exc: ModelUnavailable):
    return JSONResponse(status_code=503, content={"detail": "Local AI model unavailable"})


@app.exception_handler(InvalidModelOutput)
def model_output_invalid(_request: Request, _exc: InvalidModelOutput):
    return JSONResponse(status_code=502, content={"detail": "AI output failed grounding validation"})


@app.get("/healthz", tags=["health"])
def health():
    return {"status": "ok"}


@app.get("/readyz", tags=["health"])
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        logger.warning("Database readiness check failed")
        return JSONResponse(status_code=503, content={"status": "not_ready"})
    return {"status": "ready", "database": "connected"}
