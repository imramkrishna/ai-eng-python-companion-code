"""Retry a flaky node, then fall back to a cheaper path when retries run out."""

from typing import TypedDict

from langgraph.errors import NodeError
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, RetryPolicy


class State(TypedDict, total=False):
    question: str
    answer: str
    route: str


class FlakyModel:
    """Fails the first `failures` calls with a transient error."""

    def __init__(self, failures: int) -> None:
        self.failures, self.calls = failures, 0

    def __call__(self, prompt: str) -> str:
        self.calls += 1
        if self.calls <= self.failures:
            raise ConnectionError(f"upstream reset (call {self.calls})")
        return f"answer from primary model after {self.calls} calls"


def build(primary: FlakyModel):
    def generate(state: State) -> State:
        return {"answer": primary(state["question"]), "route": "primary"}

    def fallback(state: State, error: NodeError) -> Command:
        note = f"{error.node} failed: {type(error.error).__name__}: {error.error}"
        print("  fallback:", note)
        answer = "Atlas is busy; here is the cached summary for Dharan."
        return Command(update={"answer": answer, "route": "fallback"}, goto=END)

    retry = RetryPolicy(
        max_attempts=3,
        initial_interval=0.1,
        backoff_factor=2.0,
        jitter=False,
        retry_on=(ConnectionError, TimeoutError),
    )
    builder = StateGraph(State)
    builder.add_node("generate", generate, retry_policy=retry, error_handler=fallback)
    builder.add_edge(START, "generate")
    builder.add_edge("generate", END)
    return builder.compile()


for failures in (2, 5):
    model = FlakyModel(failures)
    result = build(model).invoke({"question": "PM2.5 in Dharan?"})
    print(f"failures={failures}: calls={model.calls} route={result['route']}")
    print(f"  {result['answer']}")
