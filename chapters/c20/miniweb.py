"""miniweb: routing, middleware and templating on bare WSGI (for learning only)."""

import logging
import re
import time
from collections.abc import Callable, Iterable

log = logging.getLogger("miniweb")
WSGIApp = Callable[[dict, Callable], Iterable[bytes]]
Handler = Callable[..., tuple[str, str, bytes]]  # -> (status, content type, body)


class Router:
    """Map (method, path pattern) to a handler; '{name}' captures a path segment."""

    def __init__(self) -> None:
        self.routes: list[tuple[str, re.Pattern[str], Handler]] = []

    def route(self, method: str, pattern: str) -> Callable[[Handler], Handler]:
        regex = re.compile("^" + re.sub(r"{(\w+)}", r"(?P<\1>[^/]+)", pattern) + "$")

        def register(handler: Handler) -> Handler:
            self.routes.append((method, regex, handler))
            return handler

        return register

    def __call__(self, environ: dict, start_response: Callable) -> list[bytes]:
        method, path = environ["REQUEST_METHOD"], environ["PATH_INFO"]
        allowed = []
        for route_method, regex, handler in self.routes:
            if match := regex.match(path):
                if route_method == method:
                    status, ctype, body = handler(environ, **match.groupdict())
                    break
                allowed.append(route_method)
        else:  # no route handled the request
            if allowed:
                status, ctype, body = "405 Method Not Allowed", "text/plain", b"405\n"
            else:
                status, ctype, body = "404 Not Found", "text/plain", b"404\n"
        start_response(
            status, [("Content-Type", ctype), ("Content-Length", str(len(body)))]
        )
        return [body]


def logging_middleware(app: WSGIApp) -> WSGIApp:
    """Wrap any WSGI app: time the request and log one line per response."""

    def wrapped(environ: dict, start_response: Callable) -> Iterable[bytes]:
        started = time.perf_counter()
        seen: dict[str, str] = {}

        def capture(status: str, headers: list, exc_info=None):
            seen["status"] = status
            headers.append(
                ("X-Response-Time-ms", f"{(time.perf_counter() - started) * 1000:.2f}")
            )
            return start_response(status, headers, exc_info)

        result = app(environ, capture)
        log.info(
            "%s %s -> %s",
            environ["REQUEST_METHOD"],
            environ["PATH_INFO"],
            seen["status"],
        )
        return result

    return wrapped


def error_middleware(app: WSGIApp) -> WSGIApp:
    """Turn unhandled exceptions into a 500 instead of a dropped connection."""

    def wrapped(environ: dict, start_response: Callable) -> Iterable[bytes]:
        try:
            return app(environ, start_response)
        except Exception:
            log.exception("unhandled error")
            body = b'{"error": "internal server error"}'
            start_response(
                "500 Internal Server Error", [("Content-Type", "application/json")]
            )
            return [body]

    return wrapped
