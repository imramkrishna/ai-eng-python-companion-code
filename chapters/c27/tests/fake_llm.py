"""An offline stand-in for provider APIs: queue responses, record requests."""

import json
from collections import deque
from typing import Any

import httpx2


def openai_text(text: str, input_tokens: int = 42, output_tokens: int = 18) -> dict:
    """A minimal Responses API body containing one assistant message."""
    return {
        "id": "resp_001",
        "object": "response",
        "model": "gpt-5.4-mini",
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
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
        },
    }


def openai_tool_call(name: str, arguments: dict, call_id: str = "call_001") -> dict:
    """A Responses API body in which the model asks us to run a function."""
    body = openai_text("", input_tokens=120, output_tokens=25)
    body["output"] = [
        {
            "type": "function_call",
            "id": f"fc_{call_id}",
            "call_id": call_id,
            "name": name,
            "arguments": json.dumps(arguments),
            "status": "completed",
        }
    ]
    return body


def chat_text(text: str) -> dict:
    """A minimal Chat Completions body (the wire format Ollama also speaks)."""
    return {
        "id": "chatcmpl_001",
        "object": "chat.completion",
        "model": "gpt-5.4-mini",
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": text},
            }
        ],
        "usage": {"prompt_tokens": 40, "completion_tokens": 17, "total_tokens": 57},
    }


class FakeLLM:
    """Replays queued HTTP responses and records every request body."""

    def __init__(self) -> None:
        self.queue: deque[httpx2.Response] = deque()
        self.requests: list[dict[str, Any]] = []

    def add_json(self, body: dict, status: int = 200, headers: dict | None = None):
        self.queue.append(httpx2.Response(status, json=body, headers=headers))

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(json.loads(request.content or b"{}"))
        return self.queue.popleft()

    def client(self) -> httpx2.Client:
        return httpx2.Client(transport=httpx2.MockTransport(self.handler))

    def async_client(self) -> httpx2.AsyncClient:
        async def handle(request: httpx2.Request) -> httpx2.Response:
            return self.handler(request)

        return httpx2.AsyncClient(transport=httpx2.MockTransport(handle))
