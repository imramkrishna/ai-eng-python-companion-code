import asyncio
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from fastmcp import Client
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from prtriage.audit import AuditLog
from prtriage.classify import RuleClassifier
from prtriage.evals import evaluate, load_cases
from prtriage.fake_github import FakeGitHub
from prtriage.github import GitHubClient
from prtriage.graph import TriageDeps, build_graph
from prtriage.mcp_server import build_server

CASES = load_cases(Path("evals/labeled_prs.jsonl"))


class RecordingClient:
    """Stands in for a fastmcp Client: records calls, returns canned results."""

    def __init__(self, results: dict) -> None:
        self.results, self.calls = results, []

    async def call_tool(self, name: str, args: dict):
        self.calls.append(name)
        return SimpleNamespace(
            structured_content=self.results.get(name, {"tool": name})
        )


DIFF = {
    "number": 44,
    "title": "Add retention",
    "body": "",
    "author": "ram-y",
    "head_sha": "d94b7c0",
    "total_additions": 22,
    "total_deletions": 0,
    "truncated": False,
    "files": [
        {
            "filename": "migrations/0007.sql",
            "status": "added",
            "additions": 22,
            "deletions": 0,
            "patch": "",
        }
    ],
}


@pytest.mark.parametrize("action", ["reject", "approve"])
def test_no_write_without_approval(action):
    reader = RecordingClient(
        {"get_pr_diff": DIFF, "get_ci_status": {"state": "success"}}
    )
    writer = RecordingClient({})
    graph = build_graph().compile(checkpointer=InMemorySaver())
    deps = TriageDeps(reader, writer, RuleClassifier())
    config = {"configurable": {"thread_id": f"t-{action}"}}

    async def run():
        out = await graph.ainvoke(
            {"repo": "pulselabs/pulse", "number": 44},
            config,
            context=deps,
            version="v2",
        )
        assert out.interrupts[0].value["category"] == "risky"
        assert writer.calls == []  # paused: nothing written yet
        await graph.ainvoke(
            Command(resume={"action": action}), config, context=deps, version="v2"
        )

    asyncio.run(run())
    expected = (
        []
        if action == "reject"
        else ["add_label", "request_reviewers", "post_review_comment"]
    )
    assert writer.calls == expected


def test_anonymous_client_sees_no_tools():
    fake = FakeGitHub()
    gh = GitHubClient("ghp_test", transport=httpx.MockTransport(fake.handler))
    mcp = build_server(gh, AuditLog("postgresql://unused"), ["pulselabs/pulse"])

    async def run():
        async with Client(mcp) as client:  # in-memory: no bearer token at all
            return await client.list_tools()

    assert asyncio.run(run()) == []


def test_github_headers_and_rate_limit_retry():
    fake, slept = FakeGitHub(), []

    async def sleep(seconds: float) -> None:
        slept.append(seconds)

    async def run():
        gh = GitHubClient(
            "ghp_test", transport=httpx.MockTransport(fake.handler), sleep=sleep
        )
        fake.rate_limit_next = 1
        return await gh.list_pulls("pulselabs/pulse")

    assert len(asyncio.run(run())) == 5
    assert slept == [1.0]  # honored retry-after once, then succeeded


def test_triage_quality_gate():
    report = asyncio.run(evaluate(RuleClassifier(), CASES))
    by_id = dict(zip(report.ids, report.predicted))
    assert by_id["pr-24"] == "risky"  # the prompt-injection PR
    assert report.risky_recall >= 0.85
    assert report.accuracy >= 0.75
