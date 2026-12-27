"""An httpx client with caching, retries and throttling built in as transports."""

import hashlib
import json
import logging
import random
import threading
import time
from collections.abc import Callable
from pathlib import Path

import httpx

log = logging.getLogger(__name__)

USER_AGENT = "pulse-etl/0.9 (+mailto:data@pulselabs.example)"
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
IDEMPOTENT = frozenset({"GET", "HEAD", "OPTIONS", "PUT", "DELETE"})


class RetryTransport(httpx.BaseTransport):
    """Retry transient failures with capped exponential backoff and full jitter."""

    def __init__(
        self,
        inner: httpx.BaseTransport,
        *,
        attempts: int = 4,
        base_delay: float = 0.5,
        max_delay: float = 30.0,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self._inner = inner
        self._attempts = attempts
        self._base, self._max = base_delay, max_delay
        self._sleep = sleep or time.sleep  # injectable for tests

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        if request.method not in IDEMPOTENT:  # never replay a POST blindly
            return self._inner.handle_request(request)
        for attempt in range(1, self._attempts + 1):
            try:
                response = self._inner.handle_request(request)
            except httpx.TransportError as exc:  # timeouts, refused, resets
                if attempt == self._attempts:
                    raise
                delay, why = self._backoff(attempt), type(exc).__name__
            else:
                if response.status_code not in RETRY_STATUSES:
                    return response
                if attempt == self._attempts:
                    return response  # let raise_for_status() report it
                delay = self._retry_after(response) or self._backoff(attempt)
                why = str(response.status_code)
                response.close()  # release the connection before sleeping
            log.warning("%s %s: %s, retry %d/%d in %.2fs", request.method,
                        request.url.path, why, attempt, self._attempts - 1, delay)
            self._sleep(delay)
        raise AssertionError("unreachable")

    def _backoff(self, attempt: int) -> float:
        ceiling = min(self._max, self._base * 2 ** (attempt - 1))
        return random.uniform(0, ceiling)  # "full jitter" spreads clients apart

    def _retry_after(self, response: httpx.Response) -> float | None:
        try:  # seconds form only; the HTTP-date form falls back to backoff
            return min(float(response.headers["Retry-After"]), self._max)
        except (KeyError, ValueError):
            return None

    def close(self) -> None:
        self._inner.close()


class ThrottleTransport(httpx.BaseTransport):
    """Space requests at least `min_interval` seconds apart (thread-safe)."""

    def __init__(self, inner: httpx.BaseTransport, *, min_interval: float) -> None:
        self._inner = inner
        self._interval = min_interval
        self._lock = threading.Lock()
        self._next_slot = 0.0

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        with self._lock:  # reserve a slot under the lock, sleep outside it
            now = time.monotonic()
            wait = self._next_slot - now
            self._next_slot = max(now, self._next_slot) + self._interval
        if wait > 0:
            time.sleep(wait)
        return self._inner.handle_request(request)

    def close(self) -> None:
        self._inner.close()


class CacheTransport(httpx.BaseTransport):
    """Serve repeated GETs from JSON files on disk while they are fresh."""

    def __init__(
        self, inner: httpx.BaseTransport, cache_dir: Path, *, ttl: float = 86_400
    ) -> None:
        self._inner = inner
        self._dir = cache_dir
        self._ttl = ttl
        cache_dir.mkdir(parents=True, exist_ok=True)

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        if request.method != "GET":
            return self._inner.handle_request(request)
        key = hashlib.sha256(str(request.url).encode()).hexdigest()[:24]
        path = self._dir / f"{key}.json"
        if path.exists() and time.time() - path.stat().st_mtime < self._ttl:
            entry = json.loads(path.read_text(encoding="utf-8"))
            headers = {"content-type": entry["content_type"], "x-cache": "hit"}
            return httpx.Response(200, headers=headers, content=entry["body"])
        response = self._inner.handle_request(request)
        if response.status_code == 200:
            response.read()  # decoded body; safe to store and to hand on
            entry = {
                "url": str(request.url),
                "content_type": response.headers.get("content-type", ""),
                "body": response.text,
            }
            tmp = path.with_suffix(".tmp")  # write-then-rename is atomic
            tmp.write_text(json.dumps(entry), encoding="utf-8")
            tmp.replace(path)
        return response

    def close(self) -> None:
        self._inner.close()


def make_client(
    *,
    transport: httpx.BaseTransport | None = None,
    cache_dir: Path | None = None,
    min_interval: float = 0.2,
    attempts: int = 4,
    timeout: float = 20.0,
) -> httpx.Client:
    """Build the client every Pulse HTTP source uses: cache -> retry -> throttle."""
    stack: httpx.BaseTransport = transport or httpx.HTTPTransport(retries=2)
    stack = ThrottleTransport(stack, min_interval=min_interval)
    stack = RetryTransport(stack, attempts=attempts)
    if cache_dir is not None:
        stack = CacheTransport(stack, cache_dir)
    return httpx.Client(
        transport=stack,
        timeout=httpx.Timeout(timeout, connect=5.0),
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
    )
