"""Re-run the apply step of a finished thread, as a crash-and-retry would."""

import asyncio

from fastmcp import Client
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from prtriage.classify import RuleClassifier
from prtriage.graph import TriageDeps, build_graph
from prtriage.settings import get_settings

THREAD = {"configurable": {"thread_id": "pulselabs/pulse#44@d94b7c0"}}


async def main() -> None:
    s = get_settings()
    reader = Client(s.mcp_url, auth=s.mcp_read_token.get_secret_value())
    writer = Client(s.mcp_url, auth=s.mcp_write_token.get_secret_value())
    async with (
        reader,
        writer,
        AsyncPostgresSaver.from_conn_string(s.database_url) as saver,
    ):
        graph = build_graph().compile(checkpointer=saver)
        deps = TriageDeps(reader=reader, writer=writer, classifier=RuleClassifier())
        history = [snap async for snap in graph.aget_state_history(THREAD)]
        print("steps:", " <- ".join(str(snap.next) for snap in history[:4]))
        before_apply = next(snap for snap in history if snap.next == ("apply",))
        out = await graph.ainvoke(None, before_apply.config, context=deps, version="v2")
        for result in out.value["applied"]:
            print(f"{result['tool']:<20} replayed={result['replayed']}")


asyncio.run(main())
