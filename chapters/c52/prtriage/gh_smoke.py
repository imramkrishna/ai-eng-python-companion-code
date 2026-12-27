"""Exercise GitHubClient against the fake: pagination and a rate-limit retry."""

import asyncio

import httpx

from prtriage.fake_github import FakeGitHub
from prtriage.github import GitHubClient


async def main() -> None:
    fake = FakeGitHub(per_page_cap=2)  # force pagination: two PRs per page
    naps: list[float] = []

    async def fake_sleep(seconds: float) -> None:  # record instead of waiting
        naps.append(seconds)

    gh = GitHubClient(
        "ghp_test", transport=httpx.MockTransport(fake.handler), sleep=fake_sleep
    )
    pulls = await gh.list_pulls("pulselabs/pulse")
    print("PRs:", [p["number"] for p in pulls], "requests:", len(fake.requests))

    fake.rate_limit_next = 2  # the next two responses are 429s
    runs = await gh.check_runs("pulselabs/pulse", "d94b7c0")
    print("checks:", [(r["name"], r["conclusion"]) for r in runs])
    print("slept:", naps, "| remaining:", gh.remaining)
    await gh.aclose()


asyncio.run(main())
