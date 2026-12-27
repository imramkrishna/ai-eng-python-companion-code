"""Atlas AI service (walking skeleton): ingest and agent endpoints."""

import secrets
import time
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .agents.analyst import skeleton_analyst
from .graph.atlas_graph import AtlasContext, build_atlas_graph
from .llm import get_chat_model
from .rag.ingest import ingest_document
from .rag.retrieve import retrieve
from .settings import get_ai_settings

app = FastAPI(title="Atlas AI service")


def require_service_token(x_service_token: Annotated[str, Header()] = "") -> None:
    expected = get_ai_settings().service_token
    if not secrets.compare_digest(x_service_token.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="bad service token")


Guarded = [Depends(require_service_token)]


@lru_cache
def graph():
    return build_atlas_graph()  # compiled once per process


class IngestIn(BaseModel):
    document_id: int
    path: str
    owner_id: int


class AgentIn(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    owner_id: int


class AgentOut(BaseModel):
    answer: str
    citations: list[dict]
    route: str
    trace: list[str]
    elapsed_ms: int


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "model": get_ai_settings().chat_model}


@app.post("/v1/ingest", dependencies=Guarded)
def ingest(body: IngestIn) -> dict:
    n = ingest_document(body.document_id, Path(body.path), body.owner_id)
    return {"document_id": body.document_id, "chunks": n}


@app.post("/v1/agent", dependencies=Guarded)
def agent(body: AgentIn) -> AgentOut:
    started = time.perf_counter()
    context = AtlasContext(
        owner_id=body.owner_id,  # set by Django from the JWT, never by the user
        model=get_chat_model(),
        retriever=retrieve,
        analyst=skeleton_analyst,
    )
    state = graph().invoke({"question": body.question, "trace": []}, context=context)
    return AgentOut(
        answer=state["answer"],
        citations=[
            {k: s[k] for k in ("n", "source", "document_id", "chunk_index")}
            for s in state["citations"]
        ],
        route=state["route"],
        trace=state["trace"],
        elapsed_ms=round((time.perf_counter() - started) * 1000),
    )
