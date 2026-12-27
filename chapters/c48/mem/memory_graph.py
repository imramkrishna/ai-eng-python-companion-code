"""A chat graph with long-term memory: recall, respond, remember, summarize."""

import json
import re
import uuid
from dataclasses import dataclass
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AnyMessage, RemoveMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore
from langgraph.types import Checkpointer

MAX_MEMORIES = 50  # per user; the least recently updated are evicted first
SAME_MEMORY_SCORE = 0.6  # above this, a new memory replaces the old one
KEEP_LAST = 4  # messages kept verbatim after a summary
SUMMARIZE_AFTER = 8  # messages in state before we summarize

SENSITIVE = [
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),  # email addresses
    re.compile(r"\+?\d[\d -]{7,}\d"),  # phone and card-like numbers
    re.compile(r"\b(password|passcode|otp|pin|diagnos\w*|salary)\b", re.I),
]

EXTRACT_PROMPT = """EXTRACT. From the user's latest message, list durable facts or
preferences worth remembering in future conversations (role, cities, units, format).
Ignore one-off questions. Reply with JSON only: a list of {"text": "..."}, or []."""

SUMMARY_PROMPT = """SUMMARIZE. Merge the existing summary and the messages below into
one short summary of what was discussed and decided. Keep numbers and names."""


@dataclass(frozen=True)
class MemoryContext:
    user_id: str
    model: BaseChatModel
    memory_enabled: bool = True  # the user's consent switch


class ChatState(MessagesState):
    summary: str
    recalled: list[str]


def namespace(user_id: str) -> tuple[str, ...]:
    return ("memories", user_id)


def is_sensitive(text: str) -> bool:
    return any(p.search(text) for p in SENSITIVE)


def recall(state: ChatState, runtime: Runtime[MemoryContext]) -> dict[str, Any]:
    """Semantic search over this user's memories, using the latest message."""
    if not runtime.context.memory_enabled:
        return {"recalled": []}
    query = str(state["messages"][-1].content)
    hits = runtime.store.search(
        namespace(runtime.context.user_id), query=query, limit=3
    )
    return {"recalled": [h.value["text"] for h in hits if (h.score or 0) > 0.1]}


def respond(state: ChatState, runtime: Runtime[MemoryContext]) -> dict[str, Any]:
    system = "You are Atlas, the Pulse Labs assistant."
    if state.get("summary"):
        system += f"\nConversation so far: {state['summary']}"
    if state.get("recalled"):
        system += "\nWhat you know about this user:\n- " + "\n- ".join(
            state["recalled"]
        )
    reply = runtime.context.model.invoke([SystemMessage(system), *state["messages"]])
    return {"messages": [reply]}


def save_memory(store: BaseStore, user_id: str, text: str) -> str:
    """Insert or consolidate one memory; returns 'new', 'updated' or 'rejected'."""
    if is_sensitive(text):
        return "rejected"
    ns = namespace(user_id)
    similar = store.search(ns, query=text, limit=1)
    if similar and (similar[0].score or 0) >= SAME_MEMORY_SCORE:
        store.put(ns, similar[0].key, {"text": text})  # newer wording wins
        return "updated"
    store.put(ns, uuid.uuid4().hex[:8], {"text": text})
    existing = store.search(ns, limit=MAX_MEMORIES + 10)
    for old in sorted(existing, key=lambda i: i.updated_at)[:-MAX_MEMORIES]:
        store.delete(ns, old.key)  # forget the stalest beyond the cap
    return "new"


def remember(state: ChatState, runtime: Runtime[MemoryContext]) -> dict[str, Any]:
    """Extract durable memories from the latest user message and store them."""
    ctx = runtime.context
    if not ctx.memory_enabled:
        return {}
    user_msg = next(m for m in reversed(state["messages"]) if m.type == "human")
    raw = ctx.model.invoke([SystemMessage(EXTRACT_PROMPT), user_msg]).content
    try:
        candidates = [str(c["text"]) for c in json.loads(str(raw))]
    except (json.JSONDecodeError, TypeError, KeyError):
        return {}  # a bad extraction must never break the conversation
    for text in candidates:
        outcome = save_memory(runtime.store, ctx.user_id, text)
        print(f"  [memory {outcome}] {text}")
    return {}


def should_summarize(state: ChatState) -> str:
    return "summarize" if len(state["messages"]) > SUMMARIZE_AFTER else END


def summarize(state: ChatState, runtime: Runtime[MemoryContext]) -> dict[str, Any]:
    old: list[AnyMessage] = state["messages"][:-KEEP_LAST]
    transcript = "\n".join(f"{m.type}: {m.content}" for m in old)
    prompt = f"Existing summary: {state.get('summary') or '(none)'}\n\n{transcript}"
    summary = runtime.context.model.invoke([SystemMessage(SUMMARY_PROMPT), prompt])
    removals = [RemoveMessage(id=m.id) for m in old]
    return {"summary": str(summary.content), "messages": removals}


def build_graph(checkpointer: Checkpointer = None, store: BaseStore | None = None):
    builder = StateGraph(ChatState, context_schema=MemoryContext)
    builder.add_node(recall)
    builder.add_node(respond)
    builder.add_node(remember)
    builder.add_node(summarize)
    builder.add_edge(START, "recall")
    builder.add_edge("recall", "respond")
    builder.add_edge("respond", "remember")
    builder.add_conditional_edges("remember", should_summarize, ["summarize", END])
    builder.add_edge("summarize", END)
    return builder.compile(checkpointer=checkpointer, store=store)


def forget_user(store: BaseStore, user_id: str) -> int:
    """Right to erasure: delete every memory stored for one user."""
    items = store.search(namespace(user_id), limit=10_000)
    for item in items:
        store.delete(item.namespace, item.key)
    return len(items)
