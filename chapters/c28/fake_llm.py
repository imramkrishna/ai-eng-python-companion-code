"""Offline fake for the OpenAI and Anthropic HTTP APIs (tests/fake_llm.py in the book)."""

import json
from collections import deque
from typing import Any

import httpx2


def openai_text(text: str, model: str = "gpt-5.4-mini", inp: int = 42, out: int = 18):
    return {
        "id": "resp_001",
        "object": "response",
        "created_at": 1765000000,
        "model": model,
        "status": "completed",
        "output": [
            {
                "type": "message",
                "id": "msg_001",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": text, "annotations": []}],
            }
        ],
        "usage": {
            "input_tokens": inp,
            "output_tokens": out,
            "total_tokens": inp + out,
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens_details": {"reasoning_tokens": 0},
        },
    }


def openai_tool_call(name: str, args: dict, call_id: str = "call_001"):
    body = openai_text("", inp=120, out=25)
    body["output"] = [
        {
            "type": "function_call",
            "id": "fc_001",
            "call_id": call_id,
            "name": name,
            "arguments": json.dumps(args),
            "status": "completed",
        }
    ]
    return body


def chat_text(text: str, model: str = "gpt-5.4-mini"):
    return {
        "id": "chatcmpl_001",
        "object": "chat.completion",
        "created": 1765000000,
        "model": model,
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": text},
            }
        ],
        "usage": {"prompt_tokens": 40, "completion_tokens": 17, "total_tokens": 57},
    }


def anthropic_text(text: str, model: str = "claude-sonnet-5-5"):
    return {
        "id": "msg_01",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": [{"type": "text", "text": text}],
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 38, "output_tokens": 21},
    }


def openai_stream(chunks: list[str]) -> bytes:
    events = [("response.created", {"response": openai_text("") | {"status": "in_progress"}})]
    for i, c in enumerate(chunks):
        events.append(
            (
                "response.output_text.delta",
                {"item_id": "msg_001", "output_index": 0, "content_index": 0,
                 "delta": c, "logprobs": []},
            )
        )
    events.append(("response.completed", {"response": openai_text("".join(chunks))}))
    out = []
    for n, (name, data) in enumerate(events):
        data = {"type": name, "sequence_number": n} | data
        out.append(f"event: {name}\ndata: {json.dumps(data)}\n\n")
    return "".join(out).encode()


def anthropic_stream(chunks: list[str]) -> bytes:
    start = anthropic_text("") | {"content": [], "stop_reason": None}
    start["usage"] = {"input_tokens": 38, "output_tokens": 1}
    events = [
        ("message_start", {"message": start}),
        ("content_block_start", {"index": 0, "content_block": {"type": "text", "text": ""}}),
    ]
    for c in chunks:
        events.append(
            ("content_block_delta",
             {"index": 0, "delta": {"type": "text_delta", "text": c}})
        )
    events += [
        ("content_block_stop", {"index": 0}),
        ("message_delta", {"delta": {"stop_reason": "end_turn", "stop_sequence": None},
                           "usage": {"output_tokens": 24}}),
        ("message_stop", {}),
    ]
    return "".join(
        f"event: {n}\ndata: {json.dumps({'type': n} | d)}\n\n" for n, d in events
    ).encode()


class FakeLLM:
    """Replays queued responses and records every request body."""

    def __init__(self) -> None:
        self.queue: deque[httpx2.Response] = deque()
        self.requests: list[dict[str, Any]] = []
        self.headers: list[httpx2.Headers] = []

    def add_json(self, body: dict, status: int = 200, headers: dict | None = None):
        self.queue.append(httpx2.Response(status, json=body, headers=headers))

    def add_sse(self, payload: bytes):
        self.queue.append(
            httpx2.Response(200, content=payload,
                            headers={"content-type": "text/event-stream"})
        )

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(json.loads(request.content or b"{}"))
        self.headers.append(request.headers)
        return self.queue.popleft()

    def client(self) -> httpx2.Client:
        return httpx2.Client(transport=httpx2.MockTransport(self.handler))

    def async_client(self) -> httpx2.AsyncClient:
        async def ahandler(request):
            return self.handler(request)

        return httpx2.AsyncClient(transport=httpx2.MockTransport(ahandler))
