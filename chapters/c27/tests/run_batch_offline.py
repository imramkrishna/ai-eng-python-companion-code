"""Exercise summarize_all against a fake that answers based on the request."""

import asyncio
import json
from pathlib import Path

import httpx2
from openai import AsyncOpenAI

from batch_summaries import UsageTracker, summarize_all
from fake_llm import openai_text


async def handle(request: httpx2.Request) -> httpx2.Response:
    note = json.loads(request.content)["input"]
    await asyncio.sleep(0.1)  # pretend latency
    if "forest fire" in note:  # simulate one throttled request
        return httpx2.Response(429, json={"error": {"message": "Rate limit reached"}})
    return httpx2.Response(
        200, json=openai_text(f"Summary of {note[:22]!r}", len(note) // 4, 15)
    )


async def main() -> None:
    notes = Path("data/raw/field_notes.txt").read_text().splitlines()
    http = httpx2.AsyncClient(transport=httpx2.MockTransport(handle))
    tracker = UsageTracker()
    async with AsyncOpenAI(api_key="test", http_client=http, max_retries=0) as client:
        results = await summarize_all(
            client, notes, "gpt-5.4-mini", tracker, max_in_flight=3
        )
    for result in results:
        print("ERROR" if isinstance(result, BaseException) else "OK   ", result)
    print(
        f"{tracker.calls} calls, {tracker.input_tokens} in, "
        f"{tracker.output_tokens} out, ${tracker.cost_usd:.6f}"
    )


asyncio.run(main())
