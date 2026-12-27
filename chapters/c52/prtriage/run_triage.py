"""Triage every open PR, pause for approval, then apply the decisions."""

import asyncio

from fastmcp import Client
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.types import Command

from prtriage.classify import RuleClassifier
from prtriage.graph import TriageDeps, build_graph, thread_id
from prtriage.settings import get_settings

REPO = "pulselabs/pulse"
DECISIONS = {  # what the maintainer clicked in the review queue
    41: {"action": "approve", "approver": "ram-y"},
    42: {
        "action": "edit",
        "approver": "ram-y",
        "reviewers": ["anjali-dev", "maya-platform"],
    },
    43: {"action": "approve", "approver": "ram-y"},
    44: {"action": "approve", "approver": "maya-platform"},
    45: {"action": "reject", "approver": "maya-platform", "reason": "suspicious"},
}


async def main() -> None:
    s = get_settings()
    reader = Client(s.mcp_url, auth=s.mcp_read_token.get_secret_value())
    writer = Client(s.mcp_url, auth=s.mcp_write_token.get_secret_value())
    async with (
        reader,
        writer,
        AsyncPostgresSaver.from_conn_string(s.database_url) as saver,
    ):
        await saver.setup()
        graph = build_graph().compile(checkpointer=saver)
        deps = TriageDeps(reader=reader, writer=writer, classifier=RuleClassifier())
        prs = (await reader.call_tool("list_open_prs", {"repo": REPO})).data

        configs = {}
        for pr in prs:  # phase 1: run each PR until it pauses for approval
            tid = thread_id(REPO, pr.number, pr.head_sha)
            configs[pr.number] = {"configurable": {"thread_id": tid}}
            out = await graph.ainvoke(
                {"repo": REPO, "number": pr.number},
                configs[pr.number],
                context=deps,
                version="v2",
            )
            ask = out.interrupts[0].value
            p = ask["proposal"]
            print(
                f"#{pr.number} {ask['category']:<7} {','.join(p['labels'])}"
                f" -> {','.join(p['reviewers'])}"
            )

        print()
        for number, decision in DECISIONS.items():  # phase 2: resume each thread
            out = await graph.ainvoke(
                Command(resume=decision),
                configs[number],
                context=deps,
                version="v2",
            )
            tools = [a["tool"] for a in out.value.get("applied", [])]
            print(f"#{number} {out.value['status']:<8} {' '.join(tools)}")


asyncio.run(main())
