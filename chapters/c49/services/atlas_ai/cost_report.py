"""Cost per 1,000 queries, computed from the token counts recorded on LLM spans."""

from dataclasses import dataclass
from decimal import Decimal

import pandas as pd

M = Decimal(1_000_000)


@dataclass(frozen=True)
class Price:
    """USD per million tokens. HYPOTHETICAL: load real prices from settings."""

    input: Decimal
    output: Decimal
    cached_input: Decimal  # providers bill cache reads at a steep discount


PRICES = {
    "gpt-5.4": Price(Decimal("1.25"), Decimal("10.00"), Decimal("0.125")),
    "gpt-5.4-mini": Price(Decimal("0.25"), Decimal("2.00"), Decimal("0.025")),
}

PROMPT = "attributes.llm.token_count.prompt"
COMPLETION = "attributes.llm.token_count.completion"
CACHED = "attributes.llm.token_count.prompt_details.cache_read"


def span_cost(model: str, prompt: int, completion: int, cached: int) -> Decimal:
    p = PRICES[model]
    uncached = prompt - cached
    return (uncached * p.input + cached * p.cached_input + completion * p.output) / M


def cost_per_1k(llm_spans: pd.DataFrame, by: str) -> pd.DataFrame:
    """Aggregate LLM spans (one row each) into cost per 1,000 requests per group."""
    df = llm_spans.copy()
    df[CACHED] = df.get(CACHED, 0).fillna(0)
    df["cost"] = [
        span_cost(m, int(p), int(c), int(k))
        for m, p, c, k in zip(
            df["attributes.llm.model_name"], df[PROMPT], df[COMPLETION], df[CACHED]
        )
    ]
    g = df.groupby(by, sort=False)
    out = pd.DataFrame(
        {
            "requests": g.size(),
            "prompt_tok": g[PROMPT].mean().round(0),
            "cached_tok": g[CACHED].mean().round(0),
            "output_tok": g[COMPLETION].mean().round(0),
            "usd_per_1k": g["cost"].apply(lambda s: float(sum(s) / len(s) * 1000)),
        }
    )
    return out.round({"usd_per_1k": 3})
