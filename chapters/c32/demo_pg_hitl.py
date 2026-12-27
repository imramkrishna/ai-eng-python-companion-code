"""Pause in one process, resume in another: the checkpoint lives in Postgres."""

import sys

from langchain_core.messages import AIMessage
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command

from agents.analyst import AnalystContext, build_agent
from agents.fakes import ScriptedChatModel, call

DB = "postgresql://postgres:postgres@localhost:5432/c32"
config = {"configurable": {"thread_id": "report-u42-002"}}
ctx = AnalystContext(user_id="u-42", role="analyst")

with PostgresSaver.from_conn_string(DB) as saver:
    saver.setup()  # creates the checkpoint tables once; safe to repeat
    if sys.argv[1] == "start":
        model = ScriptedChatModel(
            messages=iter(
                [call("save_report", "c1", title="Pokhara weekly", markdown="Clean.")]
            )
        )
        agent = build_agent(model, checkpointer=saver)
        ask = {"messages": [{"role": "user", "content": "Save Pokhara weekly"}]}
        out = agent.invoke(ask, config, context=ctx, version="v2")
        print(
            "waiting for approval:",
            [i.value["action_requests"][0]["name"] for i in out.interrupts],
        )
    else:
        model = ScriptedChatModel(messages=iter([AIMessage(content="Report saved.")]))
        agent = build_agent(model, checkpointer=saver)
        resume = Command(resume={"decisions": [{"type": "approve"}]})
        out = agent.invoke(resume, config, context=ctx, version="v2")
        print(out.value["messages"][-2].content)
        print(out.value["messages"][-1].content)
