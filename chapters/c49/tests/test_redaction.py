"""The redacting processor must mask PII before any exporter sees a span."""

from openinference.instrumentation import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
    InMemorySpanExporter,
)

from services.atlas_ai.tracing_phoenix import RedactingSpanProcessor, mask_pii


def test_mask_pii_handles_common_formats() -> None:
    text = "Mail ram.k@pulselabs.example or call +977-9841234567 / 9761234567."
    assert mask_pii(text) == "Mail [EMAIL] or call [PHONE] / [PHONE]."


def test_mask_pii_leaves_ordinary_numbers_alone() -> None:
    assert mask_pii("PM2.5 was 35.4 at 2025-03-27 09:00") == (
        "PM2.5 was 35.4 at 2025-03-27 09:00"
    )


def test_processor_masks_attributes_and_events() -> None:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(RedactingSpanProcessor(SimpleSpanProcessor(exporter)))
    tracer = provider.get_tracer("test")

    with tracer.start_as_current_span("ask", openinference_span_kind="chain") as span:
        span.set_input("I am sita@example.com, reach me at 9851098765")
        span.add_event("note", {"detail": "cc hari@example.org"})
        span.set_attribute("llm.token_count.prompt", 42)

    (exported,) = exporter.get_finished_spans()
    assert exported.attributes["input.value"] == "I am [EMAIL], reach me at [PHONE]"
    assert exported.events[0].attributes["detail"] == "cc [EMAIL]"
    assert exported.attributes["llm.token_count.prompt"] == 42
