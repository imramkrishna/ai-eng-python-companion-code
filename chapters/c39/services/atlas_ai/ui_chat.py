"""Browser-facing chat endpoint that speaks the AI SDK UI message stream protocol."""

import json
import uuid
from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated, Any

import jwt
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from .stub import fake_rag_stream  # Chapter 30's RagPipeline.stream in the real app


class UISettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ATLAS_AI_")
    # The same key Django's simplejwt signs with (SIMPLE_JWT["SIGNING_KEY"]).
    jwt_signing_key: SecretStr = SecretStr(
        "dev-only-insecure-key-0123456789abcdef0123456789"
    )


@lru_cache
def get_ui_settings() -> UISettings:
    return UISettings()


bearer = HTTPBearer()


def current_user_id(
    creds: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
    settings: Annotated[UISettings, Depends(get_ui_settings)],
) -> int:
    try:
        claims = jwt.decode(
            creds.credentials,
            settings.jwt_signing_key.get_secret_value(),
            algorithms=["HS256"],  # never trust the token's own "alg"
            options={"require": ["exp", "user_id", "token_type"]},
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="invalid token") from exc
    if claims["token_type"] != "access":  # refuse refresh tokens
        raise HTTPException(status_code=401, detail="access token required")
    return int(claims["user_id"])


class UIMessage(BaseModel):
    id: str
    role: str
    parts: list[dict[str, Any]]


class ChatRequest(BaseModel):
    id: str
    messages: list[UIMessage]


def part(**fields: Any) -> ServerSentEvent:
    return ServerSentEvent(raw_data=json.dumps(fields))


def ui_stream_header(response: Response) -> None:
    # Set in a dependency: headers are sent before the generator body runs.
    response.headers["x-vercel-ai-ui-message-stream"] = "v1"


router = APIRouter()


@router.post(
    "/v1/ui/chat",
    response_class=EventSourceResponse,
    dependencies=[Depends(ui_stream_header)],
)
async def ui_chat(
    body: ChatRequest, user_id: Annotated[int, Depends(current_user_id)]
) -> AsyncIterator[ServerSentEvent]:
    last = body.messages[-1]
    question = " ".join(p["text"] for p in last.parts if p.get("type") == "text")

    text_id = uuid.uuid4().hex[:8]
    yield part(type="start", messageId=f"msg-{uuid.uuid4().hex[:12]}")
    yield part(type="text-start", id=text_id)
    async for event, payload in fake_rag_stream(question, user_id):
        if event == "token":
            yield part(type="text-delta", id=text_id, delta=payload)
        else:
            yield part(type="text-end", id=text_id)
            for c in payload["citations"]:
                yield part(
                    type="source-document",
                    sourceId=f"doc-{c['document_id']}-{c['chunk_index']}",
                    mediaType="text/markdown",
                    title=f"{c['source']} > {c['section']}",
                )
    yield part(type="finish", finishReason="stop")
    yield ServerSentEvent(raw_data="[DONE]")
