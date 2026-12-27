"""Render every DRF error as RFC 9457 problem details."""

from http import HTTPStatus

from django.core.exceptions import PermissionDenied
from django.http import Http404
from rest_framework import exceptions
from rest_framework.views import exception_handler

PROBLEM_BASE = "https://atlas.pulselabs.example/problems/"


def problem_exception_handler(exc, context):
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, PermissionDenied):
        exc = exceptions.PermissionDenied()

    response = exception_handler(exc, context)
    if response is None:  # not an API error: let Django return a 500
        return None

    request = context["request"]
    status = response.status_code
    problem = {
        "type": PROBLEM_BASE + _code(exc),
        "title": HTTPStatus(status).phrase,
        "status": status,
        "detail": str(exc.detail),
        "instance": request.path,
    }
    if isinstance(exc, exceptions.ValidationError):
        problem["detail"] = "The request failed validation."
        problem["errors"] = response.data  # field -> list of messages

    response.data = problem
    renderer = getattr(request, "accepted_renderer", None)
    if renderer is None or renderer.format == "json":
        response.content_type = "application/problem+json"
    return response


def _code(exc: exceptions.APIException) -> str:
    codes = exc.get_codes()
    return codes if isinstance(codes, str) else exc.default_code
