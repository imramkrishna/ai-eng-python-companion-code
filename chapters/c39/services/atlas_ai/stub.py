"""A stand-in for the Chapter 30 AI service: same endpoints, canned answers.

It keeps the /v1/ask contract (token events, then one answer event) so the web
tier can be built and tested without model keys or a vector store.
"""

import asyncio
import os
import secrets
from collections.abc import AsyncIterator
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, Field

SERVICE_TOKEN = os.environ.get("ATLAS_AI_SERVICE_TOKEN", "dev-service-token")
TOKEN_DELAY = float(os.environ.get("STUB_TOKEN_DELAY", "0.05"))

app = FastAPI(title="Atlas AI service (stub)")

CANNED = {
    "text": "API keys must be rotated every 90 days, and a key expires 90 days "
    "after it was created [1]. Report a leaked key to #security at once [2].",
    "citations": [
        {"n": 1, "document_id": 4, "chunk_index": 3,
         "source": "api-usage-policy.md", "section": "API keys"},
        {"n": 2, "document_id": 7, "chunk_index": 1,
         "source": "security-policy.md", "section": "Reporting incidents"},
    ],
    "abstained": False,
}


def require_service_token(x_service_token: Annotated[str, Header()] = "") -> None:
    if not secrets.compare_digest(x_service_token.encode(), SERVICE_TOKEN.encode()):
        raise HTTPException(status_code=401, detail="invalid service token")


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2_000)
    owner_id: int
    history: list[Turn] = Field(default_factory=list, max_length=20)


class IngestRequest(BaseModel):
    document_id: int
    path: str
    owner_id: int


async def fake_rag_stream(
    question: str, owner_id: int = 0
) -> AsyncIterator[tuple[str, object]]:
    for word in CANNED["text"].split(" "):
        await asyncio.sleep(TOKEN_DELAY)
        yield "token", word + " "
    yield "answer", CANNED


@app.post(
    "/v1/ask",
    response_class=EventSourceResponse,
    dependencies=[Depends(require_service_token)],
)
async def ask(body: AskRequest) -> AsyncIterator[ServerSentEvent]:
    async for event, payload in fake_rag_stream(body.question):
        if event == "token":
            yield ServerSentEvent(data={"text": payload}, event="token")
        else:
            yield ServerSentEvent(data=payload, event="answer")


@app.post("/v1/ingest", dependencies=[Depends(require_service_token)])
async def ingest(body: IngestRequest) -> dict:
    await asyncio.sleep(1.5)  # pretend to chunk and embed
    return {"document_id": body.document_id, "chunks": 7, "status": "ingested"}
