import asyncio

from fastmcp import Client
from fastmcp.exceptions import ToolError

from pulse.mcp_server import mcp


async def main() -> None:
    async with Client(mcp) as client:
        bad = await client.call_tool(
            "get_daily_stats",
            {"city": "Lalitpur", "day": "2025-01-15"},
            raise_on_error=False,
        )
        print("is_error:", bad.is_error)
        print(bad.content[0].text)
        try:
            await client.call_tool("aqi_category", {"pm25": -5})
        except ToolError as exc:
            print("ToolError:", str(exc)[:80])
        templates = await client.list_resource_templates()
        print("templates:", [t.uri_template for t in templates])


asyncio.run(main())
