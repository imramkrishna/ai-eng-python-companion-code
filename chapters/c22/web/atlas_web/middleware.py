import json
import logging
import time
import uuid
from collections.abc import Callable

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse

logger = logging.getLogger("atlas.request")


class RequestIDMiddleware:
    """Tag every request with an ID and log one structured line per request."""

    header = "X-Request-ID"

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        incoming = request.headers.get(self.header, "")
        request.request_id = incoming[:64] or uuid.uuid4().hex
        start = time.perf_counter()
        response = self.get_response(request)
        duration_ms = (time.perf_counter() - start) * 1000
        response[self.header] = request.request_id
        user = getattr(request, "user", None)
        record = {
            "event": "request",
            "request_id": request.request_id,
            "method": request.method,
            "path": request.path,
            "status": response.status_code,
            "duration_ms": round(duration_ms, 1),
            "user_id": user.pk if user and user.is_authenticated else None,
        }
        logger.info(json.dumps(record))
        return response


class APIExceptionMiddleware:
    """Return JSON errors (never HTML debug pages) for paths under /api/."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        return self.get_response(request)

    def process_exception(
        self, request: HttpRequest, exception: Exception
    ) -> HttpResponse | None:
        if not request.path.startswith("/api/"):
            return None  # let Django's normal 404/403/500 handling run
        request_id = getattr(request, "request_id", None)
        if isinstance(exception, Http404):
            status, message = 404, "Not found."
        elif isinstance(exception, PermissionDenied):
            status, message = 403, "You do not have permission to do that."
        else:
            status, message = 500, "Internal server error."
            logger.exception(
                "unhandled_exception", extra={"request_id": request_id}
            )
        body = {"error": message, "status": status, "request_id": request_id}
        if settings.DEBUG and status == 500:
            body["detail"] = repr(exception)
        return JsonResponse(body, status=status)
