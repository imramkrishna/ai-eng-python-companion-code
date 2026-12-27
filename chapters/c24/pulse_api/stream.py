import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent

from .schemas import City

router = APIRouter(prefix="/v1/cities", tags=["streaming"])


async def fake_llm_tokens(city: str) -> AsyncIterator[str]:
    """Pretend to be a model: emit a sentence a few words at a time."""
    text = f"{city} air was worst in January; carry a mask on winter mornings."
    for word in text.split(" "):
        await asyncio.sleep(0.05)  # network latency between tokens
        yield word + " "


@router.get("/{city}/brief/raw")
async def brief_raw(city: City) -> StreamingResponse:
    async def event_stream() -> AsyncIterator[str]:
        async for token in fake_llm_tokens(city):
            yield f"event: token\ndata: {json.dumps({'text': token})}\n\n"
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/{city}/brief", response_class=EventSourceResponse)
async def brief(city: City) -> AsyncIterator[ServerSentEvent]:
    index = 0
    async for token in fake_llm_tokens(city):
        yield ServerSentEvent(data={"text": token}, event="token", id=str(index))
        index += 1
    yield ServerSentEvent(data={}, event="done")
