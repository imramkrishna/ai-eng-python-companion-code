import asyncio
import random
import time

T0 = time.perf_counter()


class TransientError(Exception):
    """A failure worth retrying: HTTP 429/503, a dropped connection."""


async def model_api(prompt: str, attempt: int) -> str:
    """Fake provider: 'slow' hangs once, 'busy' is overloaded twice."""
    if prompt == "slow" and attempt == 1:
        await asyncio.sleep(10)  # a request that never comes back
    if prompt == "busy" and attempt <= 2:
        raise TransientError("503 Service Unavailable")
    await asyncio.sleep(0.3)
    return f"answer to {prompt!r}"


async def call_with_retry(
    prompt: str,
    semaphore: asyncio.Semaphore,
    *,
    timeout: float = 1.0,
    attempts: int = 3,
    base_delay: float = 0.2,
) -> str:
    for attempt in range(1, attempts + 1):
        try:
            async with semaphore, asyncio.timeout(timeout):
                return await model_api(prompt, attempt)
        except (TimeoutError, TransientError) as exc:
            if attempt == attempts:
                raise
            # exponential backoff with jitter; the semaphore is free meanwhile
            delay = base_delay * 2 ** (attempt - 1) * random.uniform(0.5, 1.5)
            print(f"{time.perf_counter() - T0:4.1f}s  {prompt}: {exc!r}, retry")
            await asyncio.sleep(delay)
    raise RuntimeError("unreachable")


async def main() -> None:
    random.seed(1)
    semaphore = asyncio.Semaphore(5)
    prompts = ["fast", "slow", "busy", "also fast"]
    async with asyncio.timeout(5):  # a deadline for the whole batch
        async with asyncio.TaskGroup() as tg:
            tasks = [tg.create_task(call_with_retry(p, semaphore)) for p in prompts]
    for task in tasks:
        print(f"{time.perf_counter() - T0:4.1f}s  {task.result()}")


asyncio.run(main())
