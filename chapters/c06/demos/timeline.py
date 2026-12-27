import asyncio
import time

T0 = time.perf_counter()


def log(message: str) -> None:
    print(f"{time.perf_counter() - T0:4.1f}s  {message}")


async def call_model(task: str, latency: float) -> str:
    log(f"{task}: request sent")
    await asyncio.sleep(latency)  # suspend here; the loop runs other tasks
    log(f"{task}: response received")
    return f"{task} result"


async def main() -> None:
    log("-- awaiting one coroutine after another --")
    await call_model("summarize", 1.0)
    await call_model("classify", 0.5)

    log("-- wrapping both in tasks first --")
    summarize = asyncio.create_task(call_model("summarize", 1.0))
    classify = asyncio.create_task(call_model("classify", 0.5))
    log("both tasks created; nothing has run yet")
    results = [await summarize, await classify]
    log(f"done: {results}")


asyncio.run(main())
