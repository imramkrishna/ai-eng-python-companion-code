import asyncio, uvicorn, threading, time
from fastmcp import FastMCP, Client
from fastmcp.server.auth import require_scopes
from fastmcp.server.auth.providers.jwt import StaticTokenVerifier

m = FastMCP(
    "t",
    auth=StaticTokenVerifier(
        tokens={
            "r": {"client_id": "a", "scopes": ["pulse:read"]},
            "w": {"client_id": "b", "scopes": ["pulse:read", "pulse:admin"]},
        }
    ),
)


@m.tool
def read() -> str:
    return "ok"


@m.tool(auth=require_scopes("pulse:admin"))
def rerun(day: str) -> str:
    return f"rerun {day}"


app = m.http_app()
threading.Thread(
    target=lambda: uvicorn.run(app, port=8035, log_level="error"), daemon=True
).start()
time.sleep(2)


async def main():
    for tok in "rw":
        async with Client("http://127.0.0.1:8035/mcp", auth=tok) as c:
            print(tok, [t.name for t in await c.list_tools()])
            r = await c.call_tool("rerun", {"day": "x"}, raise_on_error=False)
            print(" ", r.is_error, r.content[0].text[:60])


asyncio.run(main())
