"""Perceived latency: parallel retrieval and streaming, measured."""

import asyncio
import time
from collections.abc import AsyncIterator


async def vector_search(q: str) -> list[str]:
    await asyncio.sleep(0.12)  # embed the query + HNSW lookup
    return ["runbook#3", "incident#1"]


async def keyword_search(q: str) -> list[str]:
    await asyncio.sleep(0.09)  # Postgres full-text query
    return ["runbook#3", "aqi-guide#2"]


async def generate(prompt: str) -> AsyncIterator[str]:
    await asyncio.sleep(0.45)  # queueing + prefill: time to first token
    for word in "Restart the ingest worker, then run the backfill job.".split():
        await asyncio.sleep(0.06)  # decode: one chunk at a time
        yield word + " "


async def answer(q: str, parallel: bool) -> None:
    t0 = time.perf_counter()
    if parallel:
        hits = await asyncio.gather(vector_search(q), keyword_search(q))
    else:
        hits = [await vector_search(q), await keyword_search(q)]
    t_retrieved = time.perf_counter() - t0
    first = None
    async for _chunk in generate(f"{q} {hits}"):
        first = first or time.perf_counter() - t0  # what the user feels
    total = time.perf_counter() - t0
    label = "parallel  " if parallel else "sequential"
    print(
        f"{label} retrieval {t_retrieved * 1000:4.0f} ms | "
        f"first token {first * 1000:4.0f} ms | complete {total * 1000:4.0f} ms"
    )


asyncio.run(answer("sensor outage?", parallel=False))
asyncio.run(answer("sensor outage?", parallel=True))
