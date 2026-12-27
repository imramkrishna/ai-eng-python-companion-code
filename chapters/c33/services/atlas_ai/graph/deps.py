"""Production wiring: real model, Chapter 30 retriever, Chapter 32 SQL analyst."""

from functools import cache

from ..agents.analyst import AnalystContext, build_agent
from ..llm import get_chat_model
from ..rag.retrieve import retrieve
from .atlas_graph import AtlasContext


@cache
def _analyst_agent():
    return build_agent()  # compiled once; create_agent returns a LangGraph graph


def run_analyst(question: str, owner_id: int) -> str:
    result = _analyst_agent().invoke(
        {"messages": [("user", question)]},
        context=AnalystContext(user_id=str(owner_id)),
    )
    return str(result["messages"][-1].content)


def make_context(owner_id: int) -> AtlasContext:
    return AtlasContext(
        owner_id=owner_id,
        model=get_chat_model(),
        retriever=lambda query, owner: retrieve(query, owner, k=6),
        analyst=run_analyst,
    )
