"""Carry the request id from Django into Celery task logs."""

import structlog
from celery.signals import before_task_publish, task_postrun, task_prerun

log = structlog.get_logger()


@before_task_publish.connect
def add_request_id(headers: dict, **kwargs) -> None:
    """Producer side: copy the current request id into the task message."""
    rid = structlog.contextvars.get_contextvars().get("request_id")
    if rid and "request_id" not in headers:
        headers["request_id"] = rid


@task_prerun.connect
def bind_task_context(task_id: str, task, **kwargs) -> None:
    """Worker side: every log line inside the task carries both ids."""
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id=task.request.get("request_id") or "-",
        task_id=task_id,
        task=task.name,
    )


@task_postrun.connect
def unbind_task_context(**kwargs) -> None:
    structlog.contextvars.clear_contextvars()  # worker processes are reused
