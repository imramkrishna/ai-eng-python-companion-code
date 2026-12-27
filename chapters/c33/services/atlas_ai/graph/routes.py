"""POST /v1/agent: run the Atlas graph on a conversation thread, streamed as SSE."""

import logging
from collections.abc import AsyncIterator, Callable
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, Field

from ..security import require_service_token
from .atlas_graph import AtlasContext

log = logging.getLogger("atlas_ai.agent")
router = APIRouter(prefix="/v1", dependencies=[Depends(require_service_token)])

ContextFactory = Callable[[int], AtlasContext]


class AgentRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2_000)
    owner_id: int  # the authenticated Django user, sent by Django
    thread_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")  # e.g. "conv-42"


def get_graph(request: Request) -> Any:
    return request.app.state.atlas_graph  # compiled once, in the lifespan


def get_context_factory() -> ContextFactory:
    from .deps import make_context  # imported lazily: it pulls in RAG and SQL

    return make_context


@router.post("/agent", response_class=EventSourceResponse)
async def run_agent(
    body: AgentRequest,
    graph: Annotated[Any, Depends(get_graph)],
    make_context: Annotated[ContextFactory, Depends(get_context_factory)],
) -> AsyncIterator[ServerSentEvent]:
    # Thread ids are namespaced by owner, so one user can never resume another's.
    config = {"configurable": {"thread_id": f"{body.owner_id}:{body.thread_id}"}}
    try:
        async for part in graph.astream(
            {"question": body.question},
            config,
            context=make_context(body.owner_id),
            stream_mode=["custom", "messages", "updates"],
            version="v2",
        ):
            if part["type"] == "custom":
                yield ServerSentEvent(data=part["data"], event="stage")
            elif part["type"] == "messages":
                chunk, meta = part["data"]
                if meta["langgraph_node"] == "generate" and chunk.content:
                    yield ServerSentEvent(data={"text": chunk.content}, event="token")
            elif problems := part["data"].get("validate", {}).get("problems"):
                # The streamed draft was rejected: tell the client to clear it.
                yield ServerSentEvent(data={"problems": problems}, event="reset")
        state = await graph.aget_state(config)
        final = {k: state.values.get(k) for k in ("answer", "citations", "route")}
        yield ServerSentEvent(data=final, event="answer")
    except Exception:
        log.exception("agent run failed on thread %s", config["configurable"])
        yield ServerSentEvent(data={"detail": "agent failed"}, event="error")
