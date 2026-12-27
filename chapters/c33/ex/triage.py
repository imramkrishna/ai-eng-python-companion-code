import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class TriageState(TypedDict):
    question: str
    route: str
    log: Annotated[list[str], operator.add]  # reducer: append, don't replace


def classify(state: TriageState) -> dict:
    q = state["question"].lower()
    route = "data" if any(w in q for w in ("average", "pm2.5", "how many")) else "docs"
    return {"route": route, "log": [f"classify -> {route}"]}


def answer_docs(state: TriageState) -> dict:
    return {"log": ["answer_docs"]}


def answer_data(state: TriageState) -> dict:
    return {"log": ["answer_data"]}


def pick_branch(state: TriageState) -> Literal["answer_docs", "answer_data"]:
    return "answer_data" if state["route"] == "data" else "answer_docs"


builder = StateGraph(TriageState)
builder.add_node("classify", classify)
builder.add_node("answer_docs", answer_docs)
builder.add_node("answer_data", answer_data)
builder.add_edge(START, "classify")
builder.add_conditional_edges("classify", pick_branch)
builder.add_edge("answer_docs", END)
builder.add_edge("answer_data", END)
graph = builder.compile()

if __name__ == "__main__":
    for q in ("What was the average PM2.5 in Dharan?", "Who approves leave?"):
        print(graph.invoke({"question": q}))
