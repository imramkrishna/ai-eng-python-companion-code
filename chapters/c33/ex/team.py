from typing import Annotated, Literal, TypedDict

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Command

supervisor_llm = GenericFakeChatModel(
    messages=iter([AIMessage("analyst"), AIMessage("writer"), AIMessage("FINISH")])
)


class TeamState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


WORKERS = ("analyst", "writer")


def supervisor(state: TeamState) -> Command[Literal["analyst", "writer", "__end__"]]:
    choice = str(supervisor_llm.invoke(state["messages"]).content).strip()
    return Command(goto=END if choice not in WORKERS else choice)


def make_worker(name: str, reply: str):
    inner = StateGraph(TeamState)
    inner.add_node("work", lambda s: {"messages": [AIMessage(reply, name=name)]})
    inner.add_edge(START, "work")
    return inner.compile(name=name)  # in real life: create_agent(...)


builder = StateGraph(TeamState)
builder.add_node("supervisor", supervisor)
builder.add_node("analyst", make_worker("analyst", "Dharan March mean: 41.7 µg/m³."))
builder.add_node(
    "writer", make_worker("writer", "Dharan's air was Unhealthy for Sensitive Groups.")
)
builder.add_edge(START, "supervisor")
for worker in WORKERS:
    builder.add_edge(worker, "supervisor")  # workers always report back
team = builder.compile()

result = team.invoke({"messages": [HumanMessage("Brief me on Dharan in March.")]})
for m in result["messages"]:
    print(f"{m.name or m.type:>8}: {m.content}")
