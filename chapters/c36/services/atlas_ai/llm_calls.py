"""One instrumented doorway for chat-model calls: span + metrics + log."""

import time
from collections.abc import Sequence

import structlog
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from opentelemetry import trace
from opentelemetry.trace import SpanKind

from .metrics import LLM_COST, LLM_LATENCY, LLM_REQUESTS, LLM_TOKENS
from .pricing import cost_usd

tracer = trace.get_tracer("atlas.llm")
log = structlog.get_logger()


def tracked_invoke(
    model: BaseChatModel,
    messages: Sequence[BaseMessage],
    *,
    model_name: str,
    provider: str = "openai",
    feature: str = "ask",
) -> AIMessage:
    """Invoke a chat model and record what it cost, in time and money."""
    with tracer.start_as_current_span(
        f"chat {model_name}", kind=SpanKind.CLIENT
    ) as span:
        # GenAI semantic conventions (still "Development" status upstream)
        span.set_attribute("gen_ai.operation.name", "chat")
        span.set_attribute("gen_ai.provider.name", provider)
        span.set_attribute("gen_ai.request.model", model_name)
        start = time.perf_counter()
        try:
            reply = model.invoke(list(messages))
        except Exception as exc:
            LLM_REQUESTS.labels(model_name, feature, "error").inc()
            log.warning("llm_call_failed", model=model_name, error=type(exc).__name__)
            raise  # the span records the exception and sets status ERROR
        finally:
            LLM_LATENCY.labels(model_name, feature).observe(time.perf_counter() - start)

        usage = reply.usage_metadata or {}
        tokens_in = usage.get("input_tokens", 0)
        tokens_out = usage.get("output_tokens", 0)
        cost = cost_usd(model_name, tokens_in, tokens_out)

        span.set_attribute("gen_ai.usage.input_tokens", tokens_in)
        span.set_attribute("gen_ai.usage.output_tokens", tokens_out)
        span.set_attribute("atlas.cost_usd", float(cost))  # our own namespace
        LLM_REQUESTS.labels(model_name, feature, "ok").inc()
        LLM_TOKENS.labels(model_name, feature, "input").inc(tokens_in)
        LLM_TOKENS.labels(model_name, feature, "output").inc(tokens_out)
        LLM_COST.labels(model_name, feature).inc(float(cost))
        log.info(
            "llm_call",
            model=model_name,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_usd=f"{cost:.6f}",
        )
        return reply
