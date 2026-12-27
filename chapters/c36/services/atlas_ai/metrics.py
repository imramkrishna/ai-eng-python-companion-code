"""Prometheus metrics for the Atlas AI service."""

from prometheus_client import CollectorRegistry, Counter, Histogram

REGISTRY = CollectorRegistry()  # our own registry: explicit and test-friendly

LLM_REQUESTS = Counter(
    "atlas_llm_requests",
    "Model calls by outcome.",
    ["model", "feature", "outcome"],
    registry=REGISTRY,
)
LLM_LATENCY = Histogram(
    "atlas_llm_duration_seconds",
    "Wall time of one model call.",
    ["model", "feature"],
    buckets=(0.25, 0.5, 1, 2, 4, 8, 16, 32),
    registry=REGISTRY,
)
LLM_TOKENS = Counter(
    "atlas_llm_tokens",
    "Tokens billed, by direction.",
    ["model", "feature", "direction"],
    registry=REGISTRY,
)
LLM_COST = Counter(
    "atlas_llm_cost_usd",
    "Estimated spend in US dollars.",
    ["model", "feature"],
    registry=REGISTRY,
)
CACHE_LOOKUPS = Counter(
    "atlas_cache_lookups",
    "Answer-cache lookups by result.",
    ["result"],
    registry=REGISTRY,
)
