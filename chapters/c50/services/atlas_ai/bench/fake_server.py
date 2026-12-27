"""A local stand-in for four model APIs, with simulated latency and accuracy.

Speaks the streaming wire formats of Ollama (/api/chat and /v1), OpenAI Chat
Completions, Anthropic Messages and Gemini generateContent, so the real SDKs
can be benchmarked offline. Answers replay the golden set's reference answers.
"""

import asyncio
import hashlib
import json
import math
import random
import re
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse

GOLDEN = Path("data/eval/atlas_golden.jsonl")


@dataclass(frozen=True)
class Profile:
    ttft_s: float  # median time to first token
    tokens_per_s: float  # decode speed
    miss_rate: float  # share of answers that lose facts
    load_s: float = 0.0  # cold-start model load (local servers only)


PROFILES = {
    "fake-local-8b-q4": Profile(0.35, 38.0, 0.30, load_s=2.5),
    "fake-local-14b-q4": Profile(0.60, 21.0, 0.17, load_s=4.0),
    "fake-mini": Profile(0.55, 95.0, 0.10),
    "fake-sonnet": Profile(0.95, 70.0, 0.03),
    "fake-flash": Profile(0.45, 160.0, 0.13),
}
LOADED: set[str] = set()
ANSWERS = {
    row["question"]: row
    for row in map(json.loads, GOLDEN.read_text("utf-8").splitlines())
}

app = FastAPI(title="Fake model providers")


def answer_for(model: str, prompt: str) -> str:
    """Pick the reference answer, degraded for a deterministic share of calls."""
    question = prompt.rsplit("Question:", 1)[-1].strip()
    row = ANSWERS.get(question)
    digest = hashlib.sha256(f"{model}|{question}".encode()).digest()
    unlucky = digest[0] / 255 < PROFILES[model].miss_rate
    if row is None or row["type"] == "unanswerable":
        if unlucky:  # a confident hallucination
            return "According to the documents, it was 42 in the last review."
        return "I don't know: the documents do not cover this."
    text = row["reference_answer"]
    return re.split(r"[;,]", text)[0] + "." if unlucky else text


def count_tokens(text: str) -> int:
    return max(1, math.ceil(len(text) / 4))  # same rule of thumb as Chapter 26


async def timed_pieces(model: str, text: str) -> AsyncIterator[str]:
    """Yield word-sized pieces of text at the profile's TTFT and speed."""
    profile = PROFILES[model]
    if model not in LOADED and profile.load_s:
        await asyncio.sleep(profile.load_s)  # first request loads the weights
    LOADED.add(model)
    await asyncio.sleep(profile.ttft_s * random.lognormvariate(0, 0.25))
    pieces = re.findall(r"\S+\s*", text)
    delay = count_tokens(text) / len(pieces) / profile.tokens_per_s
    for i, piece in enumerate(pieces):
        if i:
            await asyncio.sleep(delay)
        yield piece


def sse(data: dict, event: str | None = None) -> str:
    head = f"event: {event}\n" if event else ""
    return f"{head}data: {json.dumps(data)}\n\n"


def prompt_text(messages: list[dict]) -> str:
    parts = []
    for m in messages:
        content = m["content"]
        if isinstance(content, list):  # Anthropic content blocks
            content = " ".join(b.get("text", "") for b in content)
        parts.append(content)
    return "\n".join(parts)


@app.post("/ollama/api/chat")
async def ollama_chat(request: Request) -> StreamingResponse:
    body = await request.json()
    model, prompt = body["model"], prompt_text(body["messages"])
    text = answer_for(model, prompt)

    async def stream() -> AsyncIterator[str]:
        start = time.perf_counter_ns()
        first = None
        async for piece in timed_pieces(model, text):
            first = first or time.perf_counter_ns()
            chunk = {"model": model, "message": {"role": "assistant", "content": piece}}
            yield json.dumps(chunk | {"done": False}) + "\n"
        end = time.perf_counter_ns()
        yield (
            json.dumps(
                {
                    "model": model,
                    "message": {"role": "assistant", "content": ""},
                    "done": True,
                    "done_reason": "stop",
                    "total_duration": end - start,
                    "load_duration": 0,
                    "prompt_eval_count": count_tokens(prompt),
                    "prompt_eval_duration": first - start,
                    "eval_count": count_tokens(text),
                    "eval_duration": end - first,
                }
            )
            + "\n"
        )

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@app.post("/ollama/v1/chat/completions")
@app.post("/openai/v1/chat/completions")
async def chat_completions(request: Request) -> StreamingResponse:
    body = await request.json()
    model, prompt = body["model"], prompt_text(body["messages"])
    text = answer_for(model, prompt)

    def chunk(delta: dict, finish: str | None = None, usage: dict | None = None):
        choices = [{"index": 0, "delta": delta, "finish_reason": finish}]
        return sse(
            {
                "id": "chatcmpl-fake",
                "object": "chat.completion.chunk",
                "created": int(time.time()),
                "model": model,
                "choices": [] if usage else choices,
                "usage": usage,
            }
        )

    async def stream() -> AsyncIterator[str]:
        yield chunk({"role": "assistant", "content": ""})
        async for piece in timed_pieces(model, text):
            yield chunk({"content": piece})
        yield chunk({}, finish="stop")
        usage = {
            "prompt_tokens": count_tokens(prompt),
            "completion_tokens": count_tokens(text),
            "total_tokens": count_tokens(prompt) + count_tokens(text),
        }
        yield chunk({}, usage=usage)
        yield "data: [DONE]\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.post("/anthropic/v1/messages")
async def anthropic_messages(request: Request) -> StreamingResponse:
    body = await request.json()
    model = body["model"]
    prompt = body.get("system", "") + "\n" + prompt_text(body["messages"])
    text = answer_for(model, prompt)
    usage_in = {"input_tokens": count_tokens(prompt), "output_tokens": 1}

    async def stream() -> AsyncIterator[str]:
        message = {
            "id": "msg_fake",
            "type": "message",
            "role": "assistant",
            "model": model,
            "content": [],
            "stop_reason": None,
            "stop_sequence": None,
            "usage": usage_in,
        }
        yield sse({"type": "message_start", "message": message}, "message_start")
        block = {"type": "text", "text": ""}
        start = {"type": "content_block_start", "index": 0, "content_block": block}
        yield sse(start, "content_block_start")
        async for piece in timed_pieces(model, text):
            delta = {"type": "text_delta", "text": piece}
            event = {"type": "content_block_delta", "index": 0, "delta": delta}
            yield sse(event, "content_block_delta")
        yield sse({"type": "content_block_stop", "index": 0}, "content_block_stop")
        yield sse(
            {
                "type": "message_delta",
                "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                "usage": {"output_tokens": count_tokens(text)},
            },
            "message_delta",
        )
        yield sse({"type": "message_stop"}, "message_stop")

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.post("/gemini/{version}/models/{model}:streamGenerateContent")
async def gemini_stream(
    version: str, model: str, request: Request
) -> StreamingResponse:
    body = await request.json()
    system = body.get("systemInstruction", {}).get("parts", [{}])[0].get("text", "")
    user = " ".join(p.get("text", "") for c in body["contents"] for p in c["parts"])
    prompt = system + "\n" + user
    text = answer_for(model, prompt)

    async def stream() -> AsyncIterator[str]:
        sent = ""
        async for piece in timed_pieces(model, text):
            sent += piece
            done = sent == text
            yield sse(
                {
                    "candidates": [
                        {
                            "content": {"role": "model", "parts": [{"text": piece}]},
                            **({"finishReason": "STOP"} if done else {}),
                        }
                    ],
                    "usageMetadata": {
                        "promptTokenCount": count_tokens(prompt),
                        "candidatesTokenCount": count_tokens(sent),
                        "totalTokenCount": count_tokens(prompt) + count_tokens(sent),
                    },
                    "modelVersion": model,
                }
            )

    return StreamingResponse(stream(), media_type="text/event-stream")
