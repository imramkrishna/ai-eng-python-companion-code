import asyncio
from pprint import pprint

from fastmcp import Client

from pulse.mcp_server import mcp


async def main() -> None:
    async with Client(mcp) as client:  # in-process: no subprocess, no network
        tools = await client.list_tools()
        print("tools:", [t.name for t in tools])
        pprint(tools[0].input_schema, width=86)

        result = await client.call_tool(
            "get_daily_stats", {"city": "Kathmandu", "day": "2025-01-15"}
        )
        pprint(result.structured_content, width=86)
        print(type(result.data).__name__, result.data.date, result.data.pm25_mean)

        label = await client.call_tool("aqi_category", {"pm25": 42.0})
        print("aqi:", label.data)

        contents = await client.read_resource("pulse://cities")
        print("cities:", contents[0].text)
        summary = await client.read_resource("pulse://cities/pokhara/summary")
        print(summary[0].text)

        prompt = await client.get_prompt(
            "air_quality_briefing", {"city": "Dharan", "day": "2025-01-15"}
        )
        print("prompt:", prompt.messages[0].role, prompt.messages[0].content.text[:70])


asyncio.run(main())
