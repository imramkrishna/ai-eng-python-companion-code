import asyncio

from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel

agent = Agent(TestModel(custom_output_text="PM2.5 in Dharan averaged 73.8 µg/m³."))


async def main() -> None:
    async with agent.run_stream("January PM2.5 in Dharan?") as run:
        async for delta in run.stream_text(delta=True, debounce_by=None):
            print(repr(delta))
    print("usage:", run.usage)


asyncio.run(main())
