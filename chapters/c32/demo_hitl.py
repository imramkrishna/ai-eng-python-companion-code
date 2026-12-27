import os

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from agents.analyst import AnalystContext, build_agent
from agents.fakes import ScriptedChatModel, call

script = [
    call(
        "save_report",
        "c1",
        title="Kathmandu March 2025",
        markdown="Average PM2.5 was 50.0 µg/m³ (Unhealthy).",
    ),
    AIMessage(content="Saved the report to your folder."),
]
agent = build_agent(
    ScriptedChatModel(messages=iter(script)), checkpointer=InMemorySaver()
)
config = {"configurable": {"thread_id": "report-u42-001"}}
ctx = AnalystContext(user_id="u-42", role="analyst")
ask = {"messages": [{"role": "user", "content": "Save a March report for Kathmandu"}]}

result = agent.invoke(ask, config, context=ctx, version="v2")
for interrupt in result.interrupts:
    request = interrupt.value["action_requests"][0]
    print("PAUSED:", request["name"], request["args"]["title"])
    print(request["description"].splitlines()[0])

edited = {
    "name": "save_report",
    "args": {
        "title": "Kathmandu air quality, March 2025",
        "markdown": "Average PM2.5 was 50.0 µg/m³, in the Unhealthy band.",
    },
}
decision = {"decisions": [{"type": "edit", "edited_action": edited}]}
result = agent.invoke(Command(resume=decision), config, context=ctx, version="v2")
print(result.value["messages"][-2].content)
print(result.value["messages"][-1].content)
print(sorted(os.listdir("reports/u-42")))
