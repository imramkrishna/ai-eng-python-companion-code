"""Health endpoints for load balancers, deploy scripts and uptime monitors.

Served by a middleware placed first in MIDDLEWARE, so probes that arrive with
an IP address as Host (load balancers do this) skip the ALLOWED_HOSTS check,
the HTTPS redirect and sessions.
"""

import os
from collections.abc import Callable

from django.db import DatabaseError, connection
from django.db.migrations.executor import MigrationExecutor
from django.http import HttpRequest, HttpResponse, JsonResponse

RELEASE = os.environ.get("ATLAS_RELEASE", "dev")


def liveness() -> JsonResponse:
    """The process is up and can answer. Touches nothing else."""
    return JsonResponse({"status": "ok", "release": RELEASE})


def readiness() -> JsonResponse:
    """The database answers and every migration in the code has been applied."""
    try:
        executor = MigrationExecutor(connection)  # connects and reads the table
        pending = len(executor.migration_plan(executor.loader.graph.leaf_nodes()))
    except DatabaseError as exc:  # down, wrong password, missing table...
        body = {
            "status": "unavailable",
            "release": RELEASE,
            "error": type(exc).__name__,
        }
        return JsonResponse(body, status=503)
    ready = pending == 0
    return JsonResponse(
        {
            "status": "ok" if ready else "migrating",
            "release": RELEASE,
            "pending_migrations": pending,
        },
        status=200 if ready else 503,
    )


class HealthCheckMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.path == "/healthz":
            return liveness()
        if request.path == "/readyz":
            return readiness()
        return self.get_response(request)
