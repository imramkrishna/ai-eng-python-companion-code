import asyncio

from pydantic_ai import (
    Agent,
    AgentRunResultEvent,
    FunctionToolCallEvent,
    FunctionToolResultEvent,
)
from pydantic_ai.models.test import TestModel

agent = Agent(TestModel(custom_output_text="Done."))


@agent.tool_plain
def list_tables() -> str:
    """List the warehouse tables."""
    return "cities\ndaily_city_stats\nreadings"


async def main() -> None:
    async with agent.run_stream_events("What tables exist?") as events:
        async for event in events:
            if isinstance(event, FunctionToolCallEvent):
                print("calling", event.part.tool_name, event.part.args)
            elif isinstance(event, FunctionToolResultEvent):
                print("result ", event.part.content.replace("\n", ", "))
            elif isinstance(event, AgentRunResultEvent):
                print("output ", event.result.output)


asyncio.run(main())
