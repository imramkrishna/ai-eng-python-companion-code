"""Reusable decorators: timing and retrying with exponential backoff."""

import logging
import time
from collections.abc import Callable
from functools import wraps

logger = logging.getLogger(__name__)


def timed[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    """Log how long each call to `func` takes."""

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        started = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:  # log even when func raises
            elapsed = time.perf_counter() - started
            logger.info("%s took %.3f s", func.__qualname__, elapsed)

    return wrapper


def retry[**P, R](
    times: int = 3,
    *,
    backoff: float = 0.5,
    exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Retry a call up to `times` attempts, sleeping backoff * 2**n in between."""
    if times < 1:
        raise ValueError("times must be at least 1")

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            for attempt in range(1, times):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    delay = backoff * 2 ** (attempt - 1)
                    logger.warning(
                        "%s failed: %s (retry in %.1fs)", func.__name__, exc, delay
                    )
                    time.sleep(delay)
            return func(*args, **kwargs)  # last attempt: errors reach the caller

        return wrapper

    return decorator
