"""Stand-in for the proxied FastAPI stream from Chapter 39 (no LLM needed)."""

import json
import time
from collections.abc import Iterator

ANSWER = (
    "PM2.5 above 55.4 µg/m³ is classed as Unhealthy. The runbook says to flag "
    "the reading, check the sensor heartbeat, and notify the on-call analyst "
    "before publishing the daily report."
)
CITATIONS = [
    {"n": 1, "title": "aqi-guide.md", "section": "Categories"},
    {"n": 2, "title": "pipeline-runbook.md", "section": "Alerts"},
]


def sse(data: str, event: str | None = None) -> str:
    head = f"event: {event}\n" if event else ""
    return f"{head}data: {data}\n\n"


def fake_answer_stream(question: str, delay: float = 0.08) -> Iterator[str]:
    for word in ANSWER.split(" "):
        time.sleep(delay)
        yield sse(json.dumps(word + " "))
    yield sse(json.dumps(CITATIONS), event="citations")
    yield sse("{}", event="done")
