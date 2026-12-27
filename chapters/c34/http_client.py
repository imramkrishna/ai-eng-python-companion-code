import asyncio
import os

from fastmcp import Client

URL = "http://127.0.0.1:8034/mcp"


async def main() -> None:
    async with Client(URL, auth=os.environ["PULSE_MCP_TOKEN"]) as client:
        result = await client.call_tool("aqi_category", {"pm25": 7.5})
        print("authorized:", result.data)
    try:
        async with Client(URL, auth="wrong-token") as client:
            await client.list_tools()
    except Exception as exc:
        print("rejected:", type(exc).__name__)


asyncio.run(main())
