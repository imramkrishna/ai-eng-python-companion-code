"""A minimal ASGI application with one streaming route."""

import asyncio
import json


async def send_json(send, status: int, data: object) -> None:
    body = json.dumps(data).encode()
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [(b"content-type", b"application/json")],
        }
    )
    await send({"type": "http.response.body", "body": body})


async def stream_tokens(send) -> None:
    """Send a response in pieces, the way an LLM answer is streamed."""
    await send(
        {
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"text/event-stream")],
        }
    )
    for token in ["Kathmandu ", "air ", "is ", "moderate", "."]:
        await asyncio.sleep(0.2)  # pretend the model is thinking
        event = f"data: {token}\n\n".encode()
        await send({"type": "http.response.body", "body": event, "more_body": True})
    await send({"type": "http.response.body", "body": b"", "more_body": False})


async def app(scope: dict, receive, send) -> None:
    if scope["type"] != "http":  # ignore "lifespan" and "websocket" here
        return
    if scope["path"] == "/stream":
        await stream_tokens(send)
    else:
        await send_json(send, 404, {"error": "not found"})
