"""A small async GitHub REST client with the headers, pagination and rate-limit
handling the triage server needs. Nothing here knows about MCP or LLMs."""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

import httpx

log = logging.getLogger(__name__)


class GitHubError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(f"GitHub API {status}: {message}")
        self.status = status


class RateLimited(GitHubError):
    """Raised when waiting out a rate limit would take longer than we allow."""


class GitHubClient:
    def __init__(
        self,
        token: str,
        *,
        base_url: str = "https://api.github.com",
        api_version: str = "2026-03-10",
        transport: httpx.AsyncBaseTransport | None = None,
        max_retries: int = 3,
        max_wait: float = 60.0,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._http = httpx.AsyncClient(
            base_url=base_url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": api_version,
                "User-Agent": "pulselabs-pr-triage",
            },
            transport=transport,
            timeout=httpx.Timeout(10.0),
        )
        self._max_retries = max_retries
        self._max_wait = max_wait
        self._sleep = sleep
        self.remaining: int | None = None  # last x-ratelimit-remaining seen

    async def aclose(self) -> None:
        await self._http.aclose()

    # -- transport-level behavior -------------------------------------------
    async def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        for attempt in range(self._max_retries + 1):
            resp = await self._http.request(method, url, **kwargs)
            if "x-ratelimit-remaining" in resp.headers:
                self.remaining = int(resp.headers["x-ratelimit-remaining"])
            if resp.status_code in (403, 429) and _is_rate_limited(resp):
                wait = _wait_seconds(resp, attempt)
                if wait > self._max_wait or attempt == self._max_retries:
                    raise RateLimited(resp.status_code, f"retry in {wait:.0f}s")
                log.warning("rate limited on %s %s; sleeping %.1fs", method, url, wait)
                await self._sleep(wait)
                continue
            if resp.status_code >= 500 and attempt < self._max_retries:
                await self._sleep(2**attempt)
                continue
            if resp.is_error:
                message = resp.json().get("message", resp.text) if resp.content else ""
                raise GitHubError(resp.status_code, message)
            return resp
        raise GitHubError(599, "retries exhausted")  # unreachable in practice

    async def paginate(self, url: str, params: dict[str, Any] | None = None) -> list:
        """Follow rel="next" Link headers and concatenate the JSON arrays."""
        items: list = []
        params = {"per_page": 100, **(params or {})}
        next_url: str | None = url
        while next_url:
            resp = await self.request("GET", next_url, params=params)
            items.extend(resp.json())
            next_url = resp.links.get("next", {}).get("url")
            params = None  # the next URL already carries the query string
        return items

    # -- endpoints ------------------------------------------------------------
    async def list_pulls(self, repo: str, state: str = "open") -> list[dict]:
        return await self.paginate(f"/repos/{repo}/pulls", {"state": state})

    async def get_pull(self, repo: str, number: int) -> dict:
        return (await self.request("GET", f"/repos/{repo}/pulls/{number}")).json()

    async def pull_files(self, repo: str, number: int) -> list[dict]:
        return await self.paginate(f"/repos/{repo}/pulls/{number}/files")

    async def check_runs(self, repo: str, ref: str) -> list[dict]:
        url = f"/repos/{repo}/commits/{ref}/check-runs"
        resp = await self.request("GET", url, params={"per_page": 100})
        return resp.json()["check_runs"]

    async def combined_status(self, repo: str, ref: str) -> dict:
        return (await self.request("GET", f"/repos/{repo}/commits/{ref}/status")).json()

    async def add_labels(self, repo: str, number: int, labels: list[str]) -> list[dict]:
        # Pull requests are issues for labels, assignees and conversation comments.
        url = f"/repos/{repo}/issues/{number}/labels"
        return (await self.request("POST", url, json={"labels": labels})).json()

    async def list_reviews(self, repo: str, number: int) -> list[dict]:
        return await self.paginate(f"/repos/{repo}/pulls/{number}/reviews")

    async def create_review(self, repo: str, number: int, body: str) -> dict:
        url = f"/repos/{repo}/pulls/{number}/reviews"
        payload = {"body": body, "event": "COMMENT"}
        return (await self.request("POST", url, json=payload)).json()

    async def request_reviewers(
        self, repo: str, number: int, reviewers: list[str]
    ) -> dict:
        url = f"/repos/{repo}/pulls/{number}/requested_reviewers"
        resp = await self.request("POST", url, json={"reviewers": reviewers})
        return resp.json()


def _is_rate_limited(resp: httpx.Response) -> bool:
    if (
        "retry-after" in resp.headers
        or resp.headers.get("x-ratelimit-remaining") == "0"
    ):
        return True
    return "rate limit" in resp.text.lower()  # secondary limits without headers


def _wait_seconds(resp: httpx.Response, attempt: int) -> float:
    if "retry-after" in resp.headers:
        return float(resp.headers["retry-after"])
    if resp.headers.get("x-ratelimit-remaining") == "0":
        reset = int(resp.headers.get("x-ratelimit-reset", "0"))
        return max(reset - time.time(), 0.0) + 1.0
    return 60.0 * 2**attempt  # GitHub: wait at least a minute, then back off
