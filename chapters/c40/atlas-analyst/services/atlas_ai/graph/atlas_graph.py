"""Atlas Analyst walking skeleton: route -> (docs | data | both) -> finalize.

Same state, context and builder names as Chapter 33's graph, minus the grading,
rewriting and validation loops, which arrive in Milestone 4.
"""

import operator
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Annotated, Literal, NotRequired, Protocol, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command

ABSTAIN = "I don't know: the Pulse Labs documents do not cover this."


class ChunkLike(Protocol):
    document_id: int
    chunk_index: int
    content: str
    source: str


Retriever = Callable[[str, int], Sequence[ChunkLike]]  # (query, owner_id)
Analyst = Callable[[str, int], str]  # (question, owner_id) -> answer


@dataclass(frozen=True)
class AtlasContext:
    owner_id: int
    model: BaseChatModel
    retriever: Retriever
    analyst: Analyst


class Source(TypedDict):
    n: int
    document_id: int
    chunk_index: int
    source: str
    content: str


class AtlasState(TypedDict):
    question: str
    route: NotRequired[Literal["docs", "data", "both"]]
    sources: NotRequired[list[Source]]
    docs_answer: NotRequired[str]
    data_answer: NotRequired[str]
    answer: NotRequired[str]
    citations: NotRequired[list[Source]]
    trace: Annotated[list[str], operator.add]


def _ask(model: BaseChatModel, system: str, user: str) -> str:
    return str(model.invoke([("system", system), ("user", user)]).content).strip()


CLASSIFY_PROMPT = """Classify the question for Pulse Labs' assistant.
Reply with exactly one word: docs, data or both."""

GENERATE_PROMPT = """Answer the question using only the numbered sources.
Cite every claim with its source number in square brackets, like [2].
If the sources do not answer the question, reply exactly: {abstain}"""


def classify(
    state: AtlasState, runtime: Runtime[AtlasContext]
) -> Command[Literal["retrieve", "analyze"]]:
    label = _ask(runtime.context.model, CLASSIFY_PROMPT, state["question"]).lower()
    route = label if label in {"docs", "data", "both"} else "docs"
    goto = {"docs": ["retrieve"], "data": ["analyze"], "both": ["retrieve", "analyze"]}
    return Command(
        update={"route": route, "trace": [f"route={route}"]}, goto=goto[route]
    )


def retrieve(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    chunks = runtime.context.retriever(state["question"], runtime.context.owner_id)
    sources = [
        Source(
            n=i,
            document_id=c.document_id,
            chunk_index=c.chunk_index,
            source=c.source,
            content=c.content,
        )
        for i, c in enumerate(chunks[:4], start=1)
    ]
    return {"sources": sources, "trace": [f"retrieve: {len(sources)} chunks"]}


def generate(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    sources = state.get("sources", [])
    if not sources:
        return {"docs_answer": ABSTAIN, "trace": ["generate: abstain"]}
    numbered = "\n\n".join(
        f"[{s['n']}] ({s['source']})\n{s['content']}" for s in sources
    )
    user = f"Question: {state['question']}\n\nSources:\n{numbered}"
    prompt = GENERATE_PROMPT.format(abstain=ABSTAIN)
    text = _ask(runtime.context.model, prompt, user)
    return {"docs_answer": text, "trace": ["generate"]}


def analyze(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    text = runtime.context.analyst(state["question"], runtime.context.owner_id)
    return {"data_answer": text, "trace": ["analyze"]}


def finalize(state: AtlasState) -> dict:
    parts = [p for p in (state.get("data_answer"), state.get("docs_answer")) if p]
    used = {int(n) for n in re.findall(r"\[(\d+)\]", state.get("docs_answer", ""))}
    citations = [s for s in state.get("sources", []) if s["n"] in used]
    return {"answer": "\n\n".join(parts), "citations": citations, "trace": ["finalize"]}


def build_atlas_graph(checkpointer=None):
    builder = StateGraph(AtlasState, context_schema=AtlasContext)
    builder.add_node("classify", classify)
    builder.add_node("retrieve", retrieve)
    builder.add_node("generate", generate)
    builder.add_node("analyze", analyze)
    builder.add_node("finalize", finalize, defer=True)  # wait for both branches
    builder.add_edge(START, "classify")
    builder.add_edge("retrieve", "generate")
    builder.add_edge("generate", "finalize")
    builder.add_edge("analyze", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile(checkpointer=checkpointer, name="atlas")
