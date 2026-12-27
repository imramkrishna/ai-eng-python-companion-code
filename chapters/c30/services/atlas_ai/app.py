"""Atlas AI service: ingestion and streaming question answering."""

import logging
import secrets
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent
from langchain_core.embeddings import Embeddings
from pydantic import BaseModel, Field

from .llm import get_embeddings
from .rag.answer import RagPipeline
from .rag.ingest import ingest_document
from .settings import get_ai_settings

log = logging.getLogger("atlas_ai")
app = FastAPI(title="Atlas AI service")


def require_service_token(x_service_token: Annotated[str, Header()] = "") -> None:
    expected = get_ai_settings().service_token.get_secret_value()
    if not secrets.compare_digest(x_service_token.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="invalid service token")


def get_embedder() -> Embeddings:
    return get_embeddings()


def get_rag() -> RagPipeline:
    return RagPipeline()


class IngestRequest(BaseModel):
    document_id: int
    path: str
    owner_id: int


class IngestResponse(BaseModel):
    document_id: int
    chunks: int
    status: Literal["ingested", "unchanged"]


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2_000)
    owner_id: int  # Django sends the authenticated user's id
    history: list[Turn] = Field(default_factory=list, max_length=20)


@app.post(
    "/v1/ingest",
    response_model=IngestResponse,
    dependencies=[Depends(require_service_token)],
)
def ingest(
    body: IngestRequest, embedder: Annotated[Embeddings, Depends(get_embedder)]
) -> IngestResponse:
    path = Path(body.path)
    if not path.is_file():
        raise HTTPException(status_code=422, detail=f"no such file: {path.name}")
    try:
        result = ingest_document(
            body.document_id, path, body.owner_id, embeddings=embedder
        )
    except ValueError as exc:  # empty or unreadable document: do not retry
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return IngestResponse(
        document_id=result.document_id, chunks=result.chunks, status=result.status
    )


@app.post(
    "/v1/ask",
    response_class=EventSourceResponse,
    dependencies=[Depends(require_service_token)],
)
def ask(
    body: AskRequest, rag: Annotated[RagPipeline, Depends(get_rag)]
) -> Iterator[ServerSentEvent]:
    history = [(t.role, t.content) for t in body.history]
    try:
        for event, payload in rag.stream(body.question, body.owner_id, history):
            if event == "token":
                yield ServerSentEvent(data={"text": payload}, event="token")
            else:  # the final Answer with validated citations
                yield ServerSentEvent(data=payload, event="answer")
    except Exception:
        # Headers (200) are already sent: report the failure as an event.
        log.exception("ask failed for owner %s", body.owner_id)
        yield ServerSentEvent(data={"detail": "answer failed"}, event="error")
