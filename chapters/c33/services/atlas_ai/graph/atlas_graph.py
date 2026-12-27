"""Atlas v3: a LangGraph workflow that routes between document RAG and SQL."""

import operator
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Annotated, Literal, NotRequired, Protocol, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Checkpointer, Command, Overwrite, RetryPolicy

MAX_RETRIEVALS = 2  # first search + one rewritten search
MAX_GENERATIONS = 2  # first draft + one corrected draft
ABSTAIN = "I don't know: the Pulse Labs documents do not cover this."


class ChunkLike(Protocol):
    """What the graph needs from a retrieved chunk (Chapter 30's RetrievedChunk)."""

    document_id: int
    chunk_index: int
    content: str

    @property
    def source(self) -> str: ...


Retriever = Callable[[str, int], Sequence[ChunkLike]]  # (query, owner_id)
Analyst = Callable[[str, int], str]  # (question, owner_id) -> answer with figures


@dataclass(frozen=True)
class AtlasContext:
    """Per-run dependencies: never checkpointed, never chosen by the model."""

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
    query: NotRequired[str]  # the search query, possibly rewritten
    sources: NotRequired[list[Source]]
    retrievals: NotRequired[int]
    draft: NotRequired[str]
    generations: NotRequired[int]
    problems: NotRequired[list[str]]
    docs_answer: NotRequired[str]
    data_answer: NotRequired[str]
    answer: NotRequired[str]
    citations: NotRequired[list[Source]]
    trace: Annotated[list[str], operator.add]  # one line per node, appended


def _ask(model: BaseChatModel, system: str, user: str) -> str:
    reply = model.invoke([("system", system), ("user", user)])
    return str(reply.content).strip()


# --- routing -------------------------------------------------------------------

CLASSIFY_PROMPT = """Classify the question for Pulse Labs' assistant.
Reply with exactly one word:
docs - policies, procedures, definitions (answered from internal documents)
data - numbers about weather or air quality (answered with SQL)
both - needs a number and a policy or definition"""


def classify(
    state: AtlasState, runtime: Runtime[AtlasContext]
) -> Command[Literal["retrieve", "analyze"]]:
    label = _ask(runtime.context.model, CLASSIFY_PROMPT, state["question"]).lower()
    route = label if label in {"docs", "data", "both"} else "docs"  # safe default
    goto = {"docs": ["retrieve"], "data": ["analyze"], "both": ["retrieve", "analyze"]}
    # A thread keeps its state between turns: reset everything per-turn.
    fresh = {
        "route": route,
        "query": state["question"],
        "sources": [],
        "retrievals": 0,
        "generations": 0,
        "problems": [],
        "docs_answer": "",
        "data_answer": "",
        "trace": Overwrite([f"route={route}"]),  # replace, bypassing the reducer
    }
    return Command(update=fresh, goto=goto[route])


# --- documents branch ---------------------------------------------------------


def retrieve(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    chunks = runtime.context.retriever(state["query"], runtime.context.owner_id)
    sources: list[Source] = [
        Source(
            n=i,
            document_id=c.document_id,
            chunk_index=c.chunk_index,
            source=c.source,
            content=c.content,
        )
        for i, c in enumerate(chunks, start=1)
    ]
    get_stream_writer()({"stage": "retrieve", "sources": len(sources)})
    n = state.get("retrievals", 0) + 1
    return {"sources": sources, "retrievals": n, "trace": [f"retrieve#{n}"]}


GRADE_PROMPT = """You grade search results. Reply with the numbers of the sources that
help answer the question, comma-separated (for example: 1,3), or NONE."""


def _numbered(sources: Sequence[Source]) -> str:
    return "\n\n".join(f"[{s['n']}] ({s['source']})\n{s['content']}" for s in sources)


def grade(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    sources = state.get("sources", [])
    if not sources:
        return {"sources": [], "trace": ["grade: 0 kept"]}
    user = f"Question: {state['question']}\n\nSources:\n{_numbered(sources)}"
    reply = _ask(runtime.context.model, GRADE_PROMPT, user)
    keep = {int(n) for n in re.findall(r"\d+", reply)}
    kept = [s for s in sources if s["n"] in keep]
    return {"sources": kept, "trace": [f"grade: {len(kept)}/{len(sources)} kept"]}


REWRITE_PROMPT = """Rewrite the question as a short keyword search query for Pulse Labs'
internal documents. Reply with the query only."""


def rewrite(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    query = _ask(runtime.context.model, REWRITE_PROMPT, state["question"])
    return {"query": query, "trace": [f"rewrite: {query!r}"]}


def after_grade(state: AtlasState) -> Literal["generate", "rewrite"]:
    if state["sources"] or state["retrievals"] >= MAX_RETRIEVALS:
        return "generate"  # generate abstains when there are no sources
    return "rewrite"


GENERATE_PROMPT = """Answer the question using only the numbered sources.
Cite every claim with its source number in square brackets, like [2].
If the sources do not answer the question, reply exactly: {abstain}"""


def generate(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    n = state.get("generations", 0) + 1
    sources = state.get("sources", [])
    if not sources:  # nothing relevant: do not let the model improvise
        return {"draft": ABSTAIN, "generations": n, "trace": ["generate: abstain"]}
    user = f"Question: {state['question']}\n\nSources:\n{_numbered(sources)}"
    if problems := state.get("problems"):
        user += "\n\nYour previous answer was rejected: " + "; ".join(problems)
    draft = _ask(runtime.context.model, GENERATE_PROMPT.format(abstain=ABSTAIN), user)
    return {"draft": draft, "generations": n, "trace": [f"generate#{n}"]}


def validate(state: AtlasState) -> dict:
    draft, sources = state["draft"], state.get("sources", [])
    if draft == ABSTAIN:
        return {"problems": [], "trace": ["validate: abstained"]}
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", draft)}
    known = {s["n"] for s in sources}
    problems = []
    if not cited:
        problems.append("it cites no sources")
    if unknown := sorted(cited - known):
        problems.append(f"it cites sources that do not exist: {unknown}")
    return {"problems": problems, "trace": [f"validate: {len(problems)} problem(s)"]}


def after_validate(state: AtlasState) -> Literal["accept", "generate"]:
    if state["problems"] and state["generations"] < MAX_GENERATIONS:
        return "generate"
    return "accept"


def accept(state: AtlasState) -> dict:
    """Publish the docs answer; a draft that still fails validation is replaced."""
    text = ABSTAIN if state["problems"] else state["draft"]
    return {"docs_answer": text, "trace": ["accept"]}


def analyze(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    get_stream_writer()({"stage": "analyze"})
    text = runtime.context.analyst(state["question"], runtime.context.owner_id)
    return {"data_answer": text, "trace": ["analyze"]}


def finalize(state: AtlasState) -> dict:
    parts = [p for p in (state.get("data_answer"), state.get("docs_answer")) if p]
    answer = "\n\n".join(parts)
    used = {int(n) for n in re.findall(r"\[(\d+)\]", state.get("docs_answer", ""))}
    citations = [s for s in state.get("sources", []) if s["n"] in used]
    return {"answer": answer, "citations": citations, "trace": ["finalize"]}


def build_atlas_graph(checkpointer: Checkpointer = None):
    """Compile the Atlas graph; pass a checkpointer for threads and durability."""
    builder = StateGraph(AtlasState, context_schema=AtlasContext)
    builder.add_node("classify", classify)
    builder.add_node("retrieve", retrieve)
    builder.add_node("grade", grade)
    builder.add_node("rewrite", rewrite)
    builder.add_node("generate", generate)
    builder.add_node("validate", validate)
    builder.add_node("accept", accept)
    builder.add_node(
        "analyze",
        analyze,
        retry_policy=RetryPolicy(
            max_attempts=3, retry_on=(ConnectionError, TimeoutError)
        ),
    )
    builder.add_node("finalize", finalize, defer=True)  # wait for every branch

    builder.add_edge(START, "classify")
    builder.add_edge("retrieve", "grade")
    builder.add_conditional_edges("grade", after_grade, ["generate", "rewrite"])
    builder.add_edge("rewrite", "retrieve")
    builder.add_edge("generate", "validate")
    builder.add_conditional_edges("validate", after_validate, ["generate", "accept"])
    builder.add_edge("accept", "finalize")
    builder.add_edge("analyze", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile(checkpointer=checkpointer, name="atlas")
