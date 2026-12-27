"""The PR triage workflow: gather -> assess -> propose -> approve -> apply."""

import asyncio
from dataclasses import dataclass
from typing import Literal, TypedDict

from fastmcp import Client
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, interrupt

from prtriage.classify import Classifier, enforce_policy
from prtriage.policy import compute_signals, propose


class TriageState(TypedDict, total=False):
    repo: str
    number: int
    diff: dict
    ci: dict
    signals: dict
    classification: dict
    proposal: dict
    decision: dict
    applied: list[dict]
    status: str


@dataclass
class TriageDeps:
    reader: Client  # token with github:read only
    writer: Client  # token with github:read + github:write; used only by apply
    classifier: Classifier


async def gather(state: TriageState, runtime: Runtime[TriageDeps]) -> dict:
    args = {"repo": state["repo"], "number": state["number"]}
    reader = runtime.context.reader
    diff, ci = await asyncio.gather(
        reader.call_tool("get_pr_diff", args), reader.call_tool("get_ci_status", args)
    )
    return {"diff": diff.structured_content, "ci": ci.structured_content}


async def assess(state: TriageState, runtime: Runtime[TriageDeps]) -> dict:
    signals = compute_signals(state["diff"], state["ci"])
    result = await runtime.context.classifier.classify(state["diff"], signals)
    result = enforce_policy(result, signals)
    return {"signals": signals, "classification": result.model_dump()}


def propose_node(state: TriageState) -> dict:
    proposal = propose(state["diff"], state["signals"], state["classification"])
    return {"proposal": proposal, "status": "awaiting_approval"}


def approve(state: TriageState) -> Command[Literal["apply", "__end__"]]:
    # Nothing above this line has side effects: the node re-runs on resume.
    decision = interrupt(
        {
            "pr": f"{state['repo']}#{state['number']}",
            "title": state["diff"]["title"],
            "author": state["diff"]["author"],
            "category": state["classification"]["category"],
            "rationale": state["classification"]["rationale"],
            "proposal": state["proposal"],
        }
    )
    action = decision.get("action")
    if action == "reject":
        return Command(goto=END, update={"decision": decision, "status": "rejected"})
    if action not in ("approve", "edit"):
        raise ValueError(f"unknown decision action: {action!r}")
    edits = {
        k: decision[k] for k in ("labels", "reviewers", "comment") if k in decision
    }
    final = {**state["proposal"], **edits}
    return Command(goto="apply", update={"decision": decision, "proposal": final})


async def apply(state: TriageState, runtime: Runtime[TriageDeps]) -> dict:
    p, writer = state["proposal"], runtime.context.writer
    base = {"repo": state["repo"], "number": state["number"]}
    # Same PR + same head commit + same tool -> same key, however often we retry.
    key = f"{state['repo']}#{state['number']}@{state['diff']['head_sha']}"
    calls = [("add_label", {"labels": p["labels"]})]
    if p["reviewers"]:
        calls.append(("request_reviewers", {"reviewers": p["reviewers"]}))
    calls.append(("post_review_comment", {"body": p["comment"]}))
    applied = []
    for tool, args in calls:
        args = {**base, **args, "idempotency_key": f"{key}:{tool}"}
        result = await writer.call_tool(tool, args)
        applied.append(result.structured_content)
    return {"applied": applied, "status": "applied"}


def build_graph():
    builder = StateGraph(TriageState, context_schema=TriageDeps)
    builder.add_node("gather", gather)
    builder.add_node("assess", assess)
    builder.add_node("propose", propose_node)
    builder.add_node("approve", approve)
    builder.add_node("apply", apply)
    builder.add_edge(START, "gather")
    builder.add_edge("gather", "assess")
    builder.add_edge("assess", "propose")
    builder.add_edge("propose", "approve")
    builder.add_edge("apply", END)
    return builder


def thread_id(repo: str, number: int, head_sha: str) -> str:
    return f"{repo}#{number}@{head_sha[:7]}"
