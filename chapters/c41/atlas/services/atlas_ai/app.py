import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text

from .llm import get_chat_model
from .rag.answer import RetrievedChunk, answer_from_chunks
from .security import require_service_token
from .settings import Settings, get_settings

__version__ = "0.1.0"
log = logging.getLogger("atlas_ai")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()  # fails fast if ATLAS_AI_SERVICE_TOKEN is missing
    app.state.engine = create_engine(settings.database_url, pool_pre_ping=True)
    log.info("atlas_ai %s starting (%s)", __version__, settings.environment)
    yield
    app.state.engine.dispose()


ops = APIRouter(tags=["ops"])
v1 = APIRouter(prefix="/v1", dependencies=[Depends(require_service_token)])


@ops.get("/health")
def health(request: Request) -> JSONResponse:
    """Liveness + database check for load balancers; deliberately unauthenticated."""
    try:
        with request.app.state.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        log.exception("database health check failed")
        database = "unavailable"
    body = {
        "status": "ok" if database == "ok" else "degraded",
        "version": __version__,
        "database": database,
    }
    return JSONResponse(body, status_code=200 if database == "ok" else 503)


@v1.get("/info", tags=["meta"])
def info(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, str]:
    """Which models this deployment is configured to use."""
    return {
        "chat_model": settings.chat_model,
        "embedding_model": settings.embedding_model,
        "environment": settings.environment,
    }


class Retriever:
    """Hybrid pgvector + full-text search (Chapter 30); stubbed in this service."""

    def __call__(self, query: str, owner_id: int) -> list[RetrievedChunk]:
        raise NotImplementedError("wire up rag.retrieve here")


def get_retriever() -> Retriever:
    return Retriever()


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=2_000)
    owner_id: int


class AskOut(BaseModel):
    text: str
    citations: list[str]


@v1.post("/answer")
def answer(
    body: AskIn,
    retriever: Annotated[Retriever, Depends(get_retriever)],
    model: Annotated[BaseChatModel, Depends(get_chat_model)],
) -> AskOut:
    """Non-streaming twin of /v1/ask, used by batch jobs and tests."""
    result = answer_from_chunks(
        body.question, retriever(body.question, body.owner_id), model
    )
    return AskOut(text=result.text, citations=result.citations)


def create_app() -> FastAPI:
    app = FastAPI(title="Atlas AI service", version=__version__, lifespan=lifespan)
    app.include_router(ops)
    app.include_router(v1)  # Chapter 30 adds /v1/ingest and /v1/ask here
    return app


app = create_app()
