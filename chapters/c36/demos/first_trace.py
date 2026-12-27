"""A first trace: two nested spans printed to the console."""

import time

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

provider = TracerProvider(resource=Resource.create({"service.name": "atlas-ai"}))
provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(provider)

tracer = trace.get_tracer("atlas.demo")

with tracer.start_as_current_span("answer_question") as root:
    root.set_attribute("atlas.owner_id", 7)
    with tracer.start_as_current_span("retrieve") as span:
        time.sleep(0.03)
        span.set_attribute("atlas.chunks", 6)
