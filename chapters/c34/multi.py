import asyncio
import os
import sys
import warnings

from langchain_core._api import LangChainBetaWarning

warnings.filterwarnings("ignore", category=LangChainBetaWarning)
from langchain.mcp import MCPAdapter  # noqa: E402

config = {
    "mcpServers": {
        "pulse": {
            "command": sys.executable,
            "args": ["-m", "pulse.mcp_server"],
            "env": {"PYTHONPATH": "src", "PATH": os.environ["PATH"]},
        },
        "pulse_copy": {
            "command": sys.executable,
            "args": ["-m", "pulse.mcp_server"],
            "env": {"PYTHONPATH": "src", "PATH": os.environ["PATH"]},
        },
    }
}


async def main() -> None:
    async with MCPAdapter(config) as adapter:
        tools = await adapter.list_tools()
    for t in tools:
        print(t.name)


asyncio.run(main())
