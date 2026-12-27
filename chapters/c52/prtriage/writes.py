import asyncio

from fastmcp import Client
from fastmcp.exceptions import ToolError

URL = "http://127.0.0.1:8052/mcp"
ARGS = {"repo": "pulselabs/pulse", "number": 41}


async def main() -> None:
    async with Client(URL, auth="dev-read-token") as reader:
        try:
            await reader.call_tool(
                "add_label",
                {**ARGS, "labels": ["type:bug"], "idempotency_key": "demo-0001"},
            )
        except ToolError as exc:
            print("reader:", exc)

    async with Client(URL, auth="dev-write-token") as writer:
        args = {**ARGS, "labels": ["type:bug"], "idempotency_key": "demo-0001"}
        for attempt in (1, 2):  # the second call simulates a retry after a timeout
            r = await writer.call_tool("add_label", args)
            print(f"attempt {attempt}:", r.data.replayed, r.data.detail)
        try:
            bad = {**ARGS, "labels": ["approved"], "idempotency_key": "demo-0002"}
            await writer.call_tool("add_label", bad)
        except ToolError as exc:
            print("writer:", exc)


asyncio.run(main())
