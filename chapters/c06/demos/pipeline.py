import asyncio
import random
import time
from collections import Counter

DOCS = {
    "employee-handbook.md": 9,  # document -> number of chunks
    "pipeline-runbook.md": 7,
    "aqi-guide.md": 5,
    "security-policy.md": 6,
    "data-dictionary.md": 3,
}


async def embed(chunk: str) -> list[float]:
    """Stand-in for an embeddings API call."""
    await asyncio.sleep(random.uniform(0.1, 0.3))
    return [random.random() for _ in range(4)]  # real vectors have 1536 dims


async def producer(queue: asyncio.Queue[str]) -> None:
    for doc, n_chunks in DOCS.items():
        for i in range(n_chunks):
            await queue.put(f"{doc}#{i}")  # waits while the queue is full
    queue.shutdown()  # no more items; workers finish what is queued


async def worker(name: str, queue: asyncio.Queue[str], done: Counter[str]) -> None:
    while True:
        try:
            chunk = await queue.get()
        except asyncio.QueueShutDown:  # shut down *and* empty
            return
        await embed(chunk)
        done[name] += 1


async def main() -> None:
    random.seed(7)
    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=4)  # bounded = backpressure
    done: Counter[str] = Counter()
    start = time.perf_counter()
    async with asyncio.TaskGroup() as tg:
        tg.create_task(producer(queue))
        for n in range(3):
            tg.create_task(worker(f"worker-{n}", queue, done))
    total = sum(done.values())
    print(f"embedded {total} chunks in {time.perf_counter() - start:.2f} s")
    print(dict(sorted(done.items())))


asyncio.run(main())
