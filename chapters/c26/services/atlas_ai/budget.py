"""Token, latency and cost estimates for model calls (before you make them)."""

from dataclasses import dataclass

CHARS_PER_TOKEN = 4.0  # rough rule for English text and CSV; measure for your data


@dataclass(frozen=True)
class ModelSpec:
    name: str
    input_per_mtok: float  # USD per 1M input tokens
    output_per_mtok: float  # USD per 1M output tokens
    ttft_s: float  # typical time to first token, seconds
    tokens_per_s: float  # typical output speed once streaming
    context_window: int


@dataclass(frozen=True)
class CallEstimate:
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_s: float


def estimate_tokens(text: str) -> int:
    return max(1, round(len(text) / CHARS_PER_TOKEN))


def estimate_call(
    model: ModelSpec, input_tokens: int, output_tokens: int, thinking_tokens: int = 0
) -> CallEstimate:
    if input_tokens + output_tokens + thinking_tokens > model.context_window:
        raise ValueError(f"{model.name}: request exceeds the context window")
    billed_out = output_tokens + thinking_tokens  # thinking is billed as output
    cost = (
        input_tokens * model.input_per_mtok + billed_out * model.output_per_mtok
    ) / 1_000_000
    latency = model.ttft_s + billed_out / model.tokens_per_s
    return CallEstimate(input_tokens, billed_out, cost, latency)
