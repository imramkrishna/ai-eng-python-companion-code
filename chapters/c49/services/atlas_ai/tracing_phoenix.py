"""OpenTelemetry tracing for Atlas, exported to Arize Phoenix, with PII redaction."""

import os
import re
from collections.abc import Mapping
from typing import Any

from openinference.instrumentation import TracerProvider
from openinference.semconv.resource import ResourceAttributes
from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import Event, ReadableSpan, Span, SpanProcessor
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Nepali mobiles (98XXXXXXXX / 97XXXXXXXX, optional +977) and generic intl numbers
PHONE = re.compile(r"(?<!\d)(?:\+977[-\s]?)?9[78]\d{8}(?!\d)|\+\d{1,3}[-\s]?\d{6,12}")


def mask_pii(text: str) -> str:
    """Replace emails and phone numbers with stable placeholders."""
    return PHONE.sub("[PHONE]", EMAIL.sub("[EMAIL]", text))


def _mask_value(value: Any) -> Any:
    if isinstance(value, str):
        return mask_pii(value)
    if isinstance(value, (list, tuple)):
        return type(value)(_mask_value(v) for v in value)
    return value  # numbers and booleans carry no PII


def _mask_attributes(attrs: Mapping[str, Any] | None) -> dict[str, Any]:
    return {key: _mask_value(value) for key, value in (attrs or {}).items()}


class RedactingSpanProcessor(SpanProcessor):
    """Masks PII in a finished span, then hands the copy to the next processor."""

    def __init__(self, inner: SpanProcessor) -> None:
        self.inner = inner

    def on_start(self, span: Span, parent_context: Context | None = None) -> None:
        self.inner.on_start(span, parent_context=parent_context)

    def on_end(self, span: ReadableSpan) -> None:
        events = [
            Event(e.name, _mask_attributes(e.attributes), timestamp=e.timestamp)
            for e in span.events
        ]
        redacted = ReadableSpan(
            name=span.name,
            context=span.context,
            parent=span.parent,
            resource=span.resource,
            attributes=_mask_attributes(span.attributes),
            events=events,
            links=span.links,
            kind=span.kind,
            status=span.status,
            start_time=span.start_time,
            end_time=span.end_time,
            instrumentation_scope=span.instrumentation_scope,
        )
        self.inner.on_end(redacted)

    def shutdown(self) -> None:
        self.inner.shutdown()

    def force_flush(self, timeout_millis: int = 30_000) -> bool:
        return self.inner.force_flush(timeout_millis)


def configure_tracing(
    project: str = "atlas",
    endpoint: str | None = None,
    *,
    redact: bool = True,
    batch: bool = True,
) -> TracerProvider:
    """Create the tracer provider that every Atlas span goes through."""
    endpoint = endpoint or os.getenv(
        "PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:8490/v1/traces"
    )
    resource = Resource.create(
        {
            "service.name": "atlas-ai",
            ResourceAttributes.PROJECT_NAME: project,  # Phoenix groups by this
        }
    )
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=endpoint)
    processor: SpanProcessor = (
        BatchSpanProcessor(exporter) if batch else SimpleSpanProcessor(exporter)
    )
    if redact:
        processor = RedactingSpanProcessor(processor)
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)
    return provider
