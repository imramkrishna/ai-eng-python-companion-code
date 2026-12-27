import asyncio
import time

import httpx
from fastapi import FastAPI

app = FastAPI()


@app.get("/sync")
def sync_endpoint() -> dict[str, str]:
    time.sleep(0.5)  # blocking, but FastAPI runs def endpoints in a thread pool
    return {"kind": "def + blocking call"}


@app.get("/async")
async def async_endpoint() -> dict[str, str]:
    await asyncio.sleep(0.5)  # yields to the event loop while waiting
    return {"kind": "async def + await"}


@app.get("/broken")
async def broken_endpoint() -> dict[str, str]:
    time.sleep(0.5)  # blocks the event loop: every other request waits
    return {"kind": "async def + blocking call"}


async def hammer(path: str, n: int = 10) -> float:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        start = time.perf_counter()
        await asyncio.gather(*(client.get(path) for _ in range(n)))
        return time.perf_counter() - start


async def main() -> None:
    for path in ("/sync", "/async", "/broken"):
        print(f"{path:8} 10 concurrent requests: {await hammer(path):.2f} s")


asyncio.run(main())
