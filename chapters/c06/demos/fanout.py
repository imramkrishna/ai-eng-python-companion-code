import asyncio
import time

from fake_llm import RateLimitError, complete

PROMPTS = [f"Summarize Pulse report #{i}" for i in range(50)]
Results = list[str | BaseException]


async def sequential() -> Results:
    return [await complete(prompt) for prompt in PROMPTS]


async def unbounded() -> Results:
    coros = [complete(prompt) for prompt in PROMPTS]
    return await asyncio.gather(*coros, return_exceptions=True)


async def limited(limit: int = 10) -> Results:
    semaphore = asyncio.Semaphore(limit)

    async def one(prompt: str) -> str:
        async with semaphore:  # at most `limit` coroutines get past this line
            return await complete(prompt)

    return await asyncio.gather(*(one(p) for p in PROMPTS), return_exceptions=True)


async def main() -> None:
    for name, strategy in [
        ("sequential", sequential),
        ("gather, unbounded", unbounded),
        ("gather + Semaphore(10)", limited),
    ]:
        start = time.perf_counter()
        results = await strategy()
        elapsed = time.perf_counter() - start
        limited_out = sum(isinstance(r, RateLimitError) for r in results)
        ok = len(results) - limited_out
        print(f"{name:<24}{elapsed:6.2f} s   ok={ok:>2}  rate-limited={limited_out}")


if __name__ == "__main__":
    asyncio.run(main())
