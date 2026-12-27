import asyncio

from fastmcp import Client

URL = "http://127.0.0.1:8052/mcp"
REPO = "pulselabs/pulse"


async def main() -> None:
    async with Client(URL, auth="dev-read-token") as reader:
        read_tools = {t.name for t in await reader.list_tools()}
        print("reader sees:", sorted(read_tools))
        prs = (await reader.call_tool("list_open_prs", {"repo": REPO})).data
        for pr in prs:
            print(f"#{pr.number} {pr.title[:44]:<44} {pr.author}")
        ci = (
            await reader.call_tool("get_ci_status", {"repo": REPO, "number": 44})
        ).data
        print("CI #44:", ci.state, {c.name: c.conclusion for c in ci.checks})

    async with Client(URL, auth="dev-write-token") as writer:
        all_tools = {t.name for t in await writer.list_tools()}
        print("writer also sees:", sorted(all_tools - read_tools))


asyncio.run(main())
