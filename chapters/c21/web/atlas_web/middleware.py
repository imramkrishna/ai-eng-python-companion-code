import logging
import time
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

logger = logging.getLogger("atlas.timing")


class TimingMiddleware:
    """Measure how long the rest of the stack takes for each request."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response  # runs once, at server start

    def __call__(self, request: HttpRequest) -> HttpResponse:
        start = time.perf_counter()
        response = self.get_response(request)  # inner middleware + view
        elapsed_ms = (time.perf_counter() - start) * 1000
        response["Server-Timing"] = f"app;dur={elapsed_ms:.1f}"
        logger.info(
            "%s %s -> %s in %.1f ms",
            request.method,
            request.path,
            response.status_code,
            elapsed_ms,
        )
        return response
