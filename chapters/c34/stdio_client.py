import asyncio
import os
import sys

from fastmcp import Client
from fastmcp.client.transports import StdioTransport

transport = StdioTransport(
    command=sys.executable,
    args=["-m", "pulse.mcp_server"],
    env={"PYTHONPATH": "src", "PATH": os.environ["PATH"]},
)


async def main() -> None:
    async with Client(transport) as client:
        result = await client.call_tool("aqi_category", {"pm25": 130})
        print("over stdio:", result.data)


asyncio.run(main())
