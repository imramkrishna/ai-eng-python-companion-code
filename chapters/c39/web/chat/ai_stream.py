"""Async client for the AI service's streaming POST /v1/ask endpoint."""

import json
from collections.abc import AsyncIterator

import httpx
from django.conf import settings


class AIStreamError(Exception):
    """The AI service reported a failure in the middle of a stream."""


def make_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=settings.ATLAS_AI_URL,
        headers={"X-Service-Token": settings.ATLAS_AI_SERVICE_TOKEN},
        # Long read timeout: the gap between tokens, not the whole answer.
        timeout=httpx.Timeout(connect=2.0, read=60.0, write=10.0, pool=5.0),
    )


async def parse_sse(lines: AsyncIterator[str]) -> AsyncIterator[tuple[str, dict]]:
    """Turn raw SSE lines into (event, json_data) pairs."""
    event, data = "message", []
    async for line in lines:
        if not line:  # a blank line ends one event
            if data:
                yield event, json.loads("\n".join(data))
            event, data = "message", []
        elif line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:"):
            data.append(line[5:].removeprefix(" "))
    if data:
        yield event, json.loads("\n".join(data))


async def ask_stream(
    question: str, owner_id: int, history: list[dict]
) -> AsyncIterator[tuple[str, dict]]:
    payload = {"question": question, "owner_id": owner_id, "history": history}
    async with make_client() as client:
        async with client.stream("POST", "/v1/ask", json=payload) as response:
            response.raise_for_status()
            async for event, data in parse_sse(response.aiter_lines()):
                if event == "error":
                    raise AIStreamError(data.get("detail", "answer failed"))
                yield event, data
