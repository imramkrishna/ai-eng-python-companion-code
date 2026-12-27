"""Provider-agnostic benchmark: latency, speed, cost and quality per call."""

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from services.atlas_ai.bench.providers import Delta, Provider, Usage
from services.atlas_ai.evals.generation import fact_coverage, is_abstention
from services.atlas_ai.evals.golden import GoldenExample

SYSTEM = (
    "Answer the question using only the context. Be brief and exact. "
    "If the context does not contain the answer, say: I don't know."
)

# USD per 1M tokens (input, output). HYPOTHETICAL: load real prices from settings.
PRICES: dict[str, tuple[float, float]] = {
    "fake-mini": (0.25, 2.00),
    "fake-sonnet": (3.00, 15.00),
    "fake-flash": (0.30, 2.50),
}


@dataclass
class CallResult:
    provider: str
    model: str
    case_id: str
    repeat: int
    ttft_s: float | None
    total_s: float
    input_tokens: int
    output_tokens: int
    decode_tps: float | None
    cost_usd: float
    quality: float
    error: str | None = None


def grade(case: GoldenExample, answer: str) -> float:
    """1.0 for a perfect answer: all facts present, or a correct abstention."""
    if case.type == "unanswerable":
        return 1.0 if is_abstention(answer) else 0.0
    if is_abstention(answer):
        return 0.0
    score, _missing = fact_coverage(answer, case.must_include)
    return score


def build_prompt(case: GoldenExample, docs_dir: Path) -> str:
    """Give every model the same context, so we compare generation, not retrieval."""
    names = sorted(case.relevant_docs) or ["security-policy.md"]  # a decoy doc
    context = "\n\n".join((docs_dir / n).read_text("utf-8") for n in names)
    return f"Context:\n{context}\n\nQuestion: {case.question}"


def run_call(
    provider: Provider,
    model: str,
    case: GoldenExample,
    prompt: str,
    repeat: int = 0,
    max_tokens: int = 300,
) -> CallResult:
    text, usage, ttft, error = "", Usage(), None, None
    start = time.perf_counter()
    try:
        for event in provider.stream(model, SYSTEM, prompt, max_tokens):
            if isinstance(event, Delta):
                if ttft is None and event.text.strip():
                    ttft = time.perf_counter() - start  # first visible token
                text += event.text
            else:
                usage = event
    except Exception as exc:  # record failures; never let one call end the run
        error = f"{type(exc).__name__}: {exc}"
    total = time.perf_counter() - start
    decode = None
    if ttft is not None and usage.output_tokens > 1 and total > ttft:
        decode = (usage.output_tokens - 1) / (total - ttft)
    price_in, price_out = PRICES.get(model, (0.0, 0.0))  # local: no per-token fee
    cost = (usage.input_tokens * price_in + usage.output_tokens * price_out) / 1e6
    return CallResult(
        provider=provider.name,
        model=model,
        case_id=case.id,
        repeat=repeat,
        ttft_s=ttft,
        total_s=total,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        decode_tps=decode,
        cost_usd=cost,
        quality=0.0 if error else grade(case, text),
        error=error,
    )


def run_benchmark(
    targets: list[tuple[Provider, str]],
    cases: list[GoldenExample],
    docs_dir: Path,
    out: Path,
    repeats: int = 1,
    warmup: int = 1,
) -> list[CallResult]:
    """Run every case on every target and append one JSON line per call."""
    results: list[CallResult] = []
    prompts = {c.id: build_prompt(c, docs_dir) for c in cases}
    with out.open("a", encoding="utf-8") as f:
        for provider, model in targets:
            for case in cases[:warmup]:  # load weights, open connections; discard
                run_call(provider, model, case, prompts[case.id], repeat=-1)
            for r in range(repeats):
                for case in cases:
                    result = run_call(provider, model, case, prompts[case.id], r)
                    results.append(result)
                    f.write(json.dumps(asdict(result)) + "\n")
    return results
