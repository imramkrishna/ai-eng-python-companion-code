import asyncio
import time


async def heartbeat(stop: asyncio.Event) -> float:
    """Ticks every 100 ms; returns the longest gap it observed."""
    loop = asyncio.get_running_loop()
    last, worst = loop.time(), 0.0
    while not stop.is_set():
        await asyncio.sleep(0.1)
        now = loop.time()
        worst, last = max(worst, now - last), now
    return worst


def parse_pdf(path: str) -> int:
    """A blocking call from a sync library (pypdf, requests, a DB driver...)."""
    time.sleep(0.5)
    return 12  # pages


async def run(label: str, offload: bool) -> None:
    stop = asyncio.Event()
    beat = asyncio.create_task(heartbeat(stop))
    await asyncio.sleep(0)  # let the heartbeat start
    if offload:
        pages = await asyncio.to_thread(parse_pdf, "aqi-guide.pdf")
    else:
        pages = parse_pdf("aqi-guide.pdf")  # blocks the whole event loop
    stop.set()
    print(f"{label:<22} pages={pages}  worst heartbeat gap {await beat:.2f} s")


async def main() -> None:
    await run("blocking call", offload=False)
    await run("asyncio.to_thread", offload=True)


asyncio.run(main())
