"""Draw the trace from demos/trace_request.py as a waterfall chart."""

import asyncio

import httpx
import matplotlib.pyplot as plt
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from services.atlas_ai.observability import configure_tracing

mem = InMemorySpanExporter()
configure_tracing("atlas-ai", mem, batch=False)
web = configure_tracing("atlas-web", mem, batch=False, set_global=False)
from services.atlas_ai.app import app  # noqa: E402
from services.atlas_ai.fakes import fake_chat_model  # noqa: E402
from services.atlas_ai.llm import get_chat_model  # noqa: E402

app.dependency_overrides[get_chat_model] = fake_chat_model


async def main():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://ai"
    ) as c:
        HTTPXClientInstrumentor.instrument_client(c, tracer_provider=web)
        with web.get_tracer("w").start_as_current_span(
            "POST /api/v1/conversations/7/messages"
        ):
            await c.post("/v1/ask", json={"question": "q", "owner_id": 7})


asyncio.run(main())
spans = sorted(mem.get_finished_spans(), key=lambda s: s.start_time)
t0 = spans[0].start_time
labels = {
    "POST /api/v1/conversations/7/messages": "Django view",
    "POST": "httpx client",
    "POST /v1/ask": "FastAPI /v1/ask",
    "retrieve": "retrieve",
    "chat gpt-5.4-mini": "chat gpt-5.4-mini",
}
fig, ax = plt.subplots(figsize=(7.5, 2.8))
colors = {"atlas-web": "C0", "atlas-ai": "C1"}
for i, s in enumerate(spans):
    svc = s.resource.attributes["service.name"]
    start = (s.start_time - t0) / 1e6
    dur = (s.end_time - s.start_time) / 1e6
    ax.barh(i, dur, left=start, height=0.6, color=colors[svc], label=svc)
    ax.text(start + dur + 8, i, f"{dur:.0f} ms", va="center", fontsize=8)
ax.set_yticks(range(len(spans)), [labels.get(s.name, s.name) for s in spans])
ax.invert_yaxis()
ax.set_xlabel("milliseconds since the request arrived")
ax.set_xlim(0, ((spans[0].end_time - t0) / 1e6) * 1.2)
h, l = ax.get_legend_handles_labels()
d = dict(zip(l, h))
ax.legend(
    d.values(),
    d.keys(),
    loc="lower center",
    bbox_to_anchor=(0.5, 1.0),
    ncol=2,
    frameon=False,
)
ax.grid(axis="y", visible=False)
ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig("/home/claude/pybook/figures/c36-trace-waterfall.png", dpi=200)
