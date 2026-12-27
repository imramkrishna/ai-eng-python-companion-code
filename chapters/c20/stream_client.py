"""Consume the streaming endpoint, once and then 50 times concurrently."""

import asyncio
import time

import httpx

URL = "http://127.0.0.1:8205/stream"


async def read_stream(client: httpx.AsyncClient, verbose: bool = False) -> str:
    started = time.perf_counter()
    text = ""
    async with client.stream("GET", URL) as response:
        async for line in response.aiter_lines():
            if line.startswith("data: "):
                text += line.removeprefix("data: ")
                if verbose:
                    print(f"{time.perf_counter() - started:5.2f}s {line!r}")
    return text


async def main() -> None:
    async with httpx.AsyncClient() as client:
        print("answer:", await read_stream(client, verbose=True))
        started = time.perf_counter()
        answers = await asyncio.gather(*(read_stream(client) for _ in range(50)))
        elapsed = time.perf_counter() - started
        print(f"{len(answers)} concurrent streams in {elapsed:.2f}s on one process")


asyncio.run(main())
