import asyncio


async def call_tool(name: str, delay: float, fail: bool = False) -> str:
    try:
        await asyncio.sleep(delay)
        if fail:
            raise ValueError(f"{name}: malformed JSON from model")
        print(f"  {name} finished")
        return f"{name} ok"
    except asyncio.CancelledError:
        print(f"  {name} cancelled, cleaning up")
        raise  # always re-raise: cancellation must propagate


async def main() -> None:
    print("TaskGroup, one fails:")
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(call_tool("search", 1.0))
            tg.create_task(call_tool("weather", 0.1, fail=True))
            tg.create_task(call_tool("sql", 1.0))
    except* ValueError as group:
        for exc in group.exceptions:
            print(f"  handled: {exc!r}")

    print("gather(return_exceptions=True), one fails:")
    results = await asyncio.gather(
        call_tool("search", 0.2),
        call_tool("weather", 0.1, fail=True),
        return_exceptions=True,
    )
    print(f"  results: {results}")


asyncio.run(main())
