"""Tracing and structured logging for the Atlas AI service."""

import logging
import sys
from typing import TextIO

import structlog
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
    SpanExporter,
)

SHOWN = ("atlas.", "gen_ai.usage.", "http.status_code")


def span_line(span: ReadableSpan) -> str:
    """One compact line per span with the attributes we care about most."""
    service = span.resource.attributes["service.name"]
    trace_id = f"{span.context.trace_id:032x}"[:8]  # short prefixes for reading
    span_id = f"{span.context.span_id:016x}"[:6]
    parent = f"{span.parent.span_id:016x}"[:6] if span.parent else "------"
    ms = (span.end_time - span.start_time) / 1e6
    attrs = " ".join(
        f"{k.split('.')[-1]}={v}"
        for k, v in span.attributes.items()
        if k.startswith(SHOWN)
    )
    return f"{service} {trace_id} {span_id}/{parent} {span.name} {ms:.0f}ms {attrs}\n"


def configure_tracing(
    service_name: str,
    exporter: SpanExporter | None = None,
    *,
    batch: bool = True,
    set_global: bool = True,
) -> TracerProvider:
    """Create a TracerProvider for one service and (optionally) make it global."""
    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    exporter = exporter or ConsoleSpanExporter(formatter=span_line)
    processor = BatchSpanProcessor(exporter) if batch else SimpleSpanProcessor(exporter)
    provider.add_span_processor(processor)
    if set_global:
        trace.set_tracer_provider(provider)
    return provider


def add_trace_ids(logger, method_name, event_dict):
    """structlog processor: stamp the active OTel trace/span ids on each event."""
    ctx = trace.get_current_span().get_span_context()
    if ctx.is_valid:
        event_dict["trace_id"] = f"{ctx.trace_id:032x}"
        event_dict["span_id"] = f"{ctx.span_id:016x}"
    return event_dict


def configure_logging(
    service: str, level: str = "INFO", json: bool = True, stream: TextIO = sys.stdout
) -> None:
    """JSON logs that carry request ids (contextvars) and trace ids."""
    renderer = (
        structlog.processors.JSONRenderer()
        if json
        else structlog.dev.ConsoleRenderer(colors=False)
    )

    def add_service(logger, method_name, event_dict):
        event_dict["service"] = service
        return event_dict

    structlog.configure(
        processors=[
            add_service,
            structlog.contextvars.merge_contextvars,  # request_id, user_id, ...
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            add_trace_ids,
            structlog.processors.dict_tracebacks,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelNamesMapping()[level]
        ),
        logger_factory=structlog.PrintLoggerFactory(file=stream),
        cache_logger_on_first_use=True,
    )
