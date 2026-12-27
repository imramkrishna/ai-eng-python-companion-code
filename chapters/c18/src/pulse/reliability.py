"""Retries, a circuit breaker and per-city failure isolation."""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Protocol

import httpx
import pandas as pd
import structlog
from tenacity import (
    RetryCallState,
    Retrying,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

log = structlog.get_logger()


class Source(Protocol):  # the DataSource interface from Chapter 4
    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame: ...


def is_transient(exc: BaseException) -> bool:
    """Network trouble, 429 and 5xx are worth retrying; everything else is not."""
    if isinstance(exc, httpx.TransportError):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code == 429 or exc.response.status_code >= 500
    return False


def _log_retry(state: RetryCallState) -> None:
    log.warning(
        "fetch.retry",
        city=state.args[0],  # args of source.fetch(city, start, end)
        attempt=state.attempt_number,
        sleep=round(state.next_action.sleep, 2),
        error=type(state.outcome.exception()).__name__,
    )


def fetch_with_retry(
    source: Source,
    city: str,
    start: date,
    end: date,
    *,
    attempts: int = 4,
    base_delay: float = 2.0,
) -> pd.DataFrame:
    retrying = Retrying(
        retry=retry_if_exception(is_transient),
        stop=stop_after_attempt(attempts),
        wait=wait_exponential_jitter(initial=base_delay, max=60, jitter=base_delay),
        before_sleep=_log_retry,
        reraise=True,  # surface the real exception, not tenacity's RetryError
    )
    return retrying(source.fetch, city, start, end)


class CircuitOpenError(RuntimeError):
    """Raised instead of calling a dependency that is known to be down."""


class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 3,
        reset_after_s: float = 300.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.failure_threshold, self.reset_after_s = failure_threshold, reset_after_s
        self._clock = clock
        self._failures = 0
        self._opened_at: float | None = None

    @property
    def state(self) -> str:
        if self._opened_at is None:
            return "closed"
        if self._clock() - self._opened_at >= self.reset_after_s:
            return "half-open"  # let one trial call through
        return "open"

    def call[T](self, fn: Callable[..., T], *args: object, **kwargs: object) -> T:
        if self.state == "open":
            raise CircuitOpenError(f"circuit open after {self._failures} failures")
        try:
            result = fn(*args, **kwargs)
        except Exception:
            self._failures += 1
            if self.state == "half-open" or self._failures >= self.failure_threshold:
                self._opened_at = self._clock()
                log.error("circuit.opened", failures=self._failures)
            raise
        self._failures, self._opened_at = 0, None
        return result


@dataclass
class FetchResult:
    frames: dict[str, pd.DataFrame] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)


def fetch_cities(
    source: Source,
    cities: list[str],
    start: date,
    end: date,
    breaker: CircuitBreaker | None = None,
    **retry_options: float,
) -> FetchResult:
    """Fetch every city; one city's failure never sinks the others."""
    breaker = breaker or CircuitBreaker()
    result = FetchResult()
    for city in cities:
        try:
            df = breaker.call(
                fetch_with_retry, source, city, start, end, **retry_options
            )
        except CircuitOpenError as exc:
            result.failed[city] = str(exc)
        except Exception as exc:  # a bulkhead: record, log and move on
            result.failed[city] = repr(exc)
            log.error("fetch.failed", city=city, error=result.failed[city])
        else:
            result.frames[city] = df
            log.info("fetch.ok", city=city, rows=len(df))
    return result
