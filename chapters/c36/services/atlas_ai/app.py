"""Atlas AI service, instrumented: request ids, traces, metrics."""

import time
import uuid

import structlog
from fastapi import Depends, FastAPI, Request
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from prometheus_client import make_asgi_app
from pydantic import BaseModel

from .llm import get_chat_model
from .llm_calls import tracked_invoke
from .metrics import REGISTRY

log = structlog.get_logger()
tracer = trace.get_tracer("atlas.ai")
app = FastAPI(title="Atlas AI service")
app.mount("/metrics", make_asgi_app(registry=REGISTRY))
FastAPIInstrumentor.instrument_app(
    app, excluded_urls="metrics", exclude_spans=["receive", "send"]
)


@app.middleware("http")
async def bind_request_context(request: Request, call_next):
    """Adopt the caller's X-Request-ID so every log line carries it."""
    structlog.contextvars.clear_contextvars()
    rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    structlog.contextvars.bind_contextvars(request_id=rid)
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    return response


class AskIn(BaseModel):
    question: str
    owner_id: int


def retrieve(question: str, owner_id: int) -> list[str]:
    with tracer.start_as_current_span("retrieve") as span:
        time.sleep(0.12)  # stands in for pgvector + full-text search
        chunks = ["pipeline-runbook.md#3", "incident-2025-03-sensor-outage.md#1"]
        span.set_attribute("atlas.owner_id", owner_id)
        span.set_attribute("atlas.chunks", len(chunks))
        return chunks


@app.post("/v1/ask")
def ask(body: AskIn, model: BaseChatModel = Depends(get_chat_model)) -> dict:
    structlog.contextvars.bind_contextvars(owner_id=body.owner_id)
    chunks = retrieve(body.question, body.owner_id)
    log.info("retrieved", chunks=len(chunks))
    reply = tracked_invoke(
        model,
        [SystemMessage("Answer from the context."), HumanMessage(body.question)],
        model_name="gpt-5.4-mini",
    )
    return {"answer": reply.content, "citations": chunks}
