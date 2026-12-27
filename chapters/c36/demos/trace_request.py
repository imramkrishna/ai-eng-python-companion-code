"""Follow one chat message from the web tier into the AI service."""

import asyncio

import httpx
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.trace.export import ConsoleSpanExporter

from services.atlas_ai.observability import (
    configure_logging,
    configure_tracing,
    span_line,
)

exporter = ConsoleSpanExporter(formatter=span_line)
configure_tracing("atlas-ai", exporter, batch=False)  # global: the AI service
web = configure_tracing("atlas-web", exporter, batch=False, set_global=False)
LOGS = open("logs.jsonl", "w")
configure_logging("atlas-ai", stream=LOGS)

from services.atlas_ai.app import app  # noqa: E402  (after tracing is set up)
from services.atlas_ai.fakes import fake_chat_model  # noqa: E402
from services.atlas_ai.llm import get_chat_model  # noqa: E402

app.dependency_overrides[get_chat_model] = fake_chat_model  # offline model


async def main() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://ai") as client:
        HTTPXClientInstrumentor.instrument_client(client, tracer_provider=web)
        tracer = web.get_tracer("atlas.web")
        with tracer.start_as_current_span("POST /api/v1/conversations/7/messages"):
            resp = await client.post(
                "/v1/ask",
                json={
                    "question": "How do I recover from a sensor outage?",
                    "owner_id": 7,
                },
                headers={"X-Request-ID": "c2d9cf628047", "X-Service-Token": "dev"},
            )
    print(resp.status_code, resp.json()["citations"])


asyncio.run(main())
