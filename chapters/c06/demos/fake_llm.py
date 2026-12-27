"""A stand-in for an LLM API: realistic latency and a concurrency limit, no network."""

import asyncio
import random

MAX_IN_FLIGHT = 10  # the provider rejects an 11th simultaneous request
_in_flight = 0


class RateLimitError(Exception):
    """Raised like an HTTP 429 when too many requests are in flight."""


async def complete(prompt: str) -> str:
    global _in_flight
    if _in_flight >= MAX_IN_FLIGHT:
        await asyncio.sleep(0.05)  # the rejection still costs a round trip
        raise RateLimitError(f"429 Too Many Requests: {prompt!r}")
    _in_flight += 1
    try:
        latency = random.Random(prompt).uniform(0.2, 0.8)  # same prompt, same delay
        await asyncio.sleep(latency)  # waiting on the network
        return f"summary of {prompt!r}"
    finally:
        _in_flight -= 1
