import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Self


class ModelSession:
    """Owns a (pretend) network connection to a model provider."""

    async def __aenter__(self) -> Self:
        await asyncio.sleep(0.05)  # TLS handshake, auth...
        print("[session opened]")
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await asyncio.sleep(0.01)  # flush and close the connection
        print("[session closed]")

    async def stream(self, prompt: str) -> AsyncIterator[str]:
        """An async generator: yields tokens as they arrive."""
        answer = "PM2.5 in Kathmandu peaks in winter mornings."
        for token in answer.split(" "):
            await asyncio.sleep(0.08)  # time-to-next-token
            yield token + " "


@asynccontextmanager
async def timed(label: str) -> AsyncIterator[None]:
    loop = asyncio.get_running_loop()
    start = loop.time()
    try:
        yield
    finally:
        print(f"\n[{label}: {loop.time() - start:.2f} s]")


async def main() -> None:
    async with ModelSession() as session, timed("stream"):
        async for token in session.stream("When is PM2.5 worst?"):
            print(token, end="", flush=True)  # show tokens as they arrive


asyncio.run(main())
