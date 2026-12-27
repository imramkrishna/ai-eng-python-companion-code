"""Measure p50/p95 latency and quality for each optimization, cumulatively."""

import asyncio
import json
import random
import statistics
import sys
from dataclasses import replace
from pathlib import Path

from services.atlas_ai.rag.corpus import Index, load_chunks
from services.atlas_ai.rag.traced_pipeline import AtlasRAG, PipelineConfig
from services.atlas_ai.tracing_phoenix import configure_tracing

N_REQUESTS = int(sys.argv[1]) if len(sys.argv) > 1 else 300
CONCURRENCY = 50
PREFIXES = ["", "", "Hi Atlas, ", "Quick question: ", "Please check: "]

golden = [json.loads(line) for line in open("data/eval/atlas_golden.jsonl")]
few_shot = "\n\n" + Path("prompts/few_shot.md").read_text()


def workload(n: int, seed: int = 7) -> list[dict]:
    """Zipf-like popularity: a few questions are asked far more than others."""
    rng = random.Random(seed)
    weights = [1 / (rank + 1) ** 1.1 for rank in range(len(golden))]
    picks = rng.choices(golden, weights=weights, k=n)
    return [{**g, "question": rng.choice(PREFIXES) + g["question"]} for g in picks]


base = PipelineConfig(few_shot=few_shot)
STEPS = [
    base,
    replace(base, name="+ parallel retrieval", parallel_retrieval=True),
    replace(base, name="+ embedding cache", parallel_retrieval=True, embed_cache=True),
]
STEPS.append(
    replace(STEPS[-1], name="+ rerank 20 -> 6", candidates=20, context_chunks=6)
)
STEPS.append(replace(STEPS[-1], name="+ prompt caching", prompt_cache=True))
STEPS.append(replace(STEPS[-1], name="+ model routing", routing=True))


def pct(values: list[float], q: int) -> float:
    return statistics.quantiles(values, n=100, method="inclusive")[q - 1]


async def run(config: PipelineConfig, tracer) -> dict:
    rag = AtlasRAG(index, config, tracer, seed=42)
    sem = asyncio.Semaphore(CONCURRENCY)

    async def one(item: dict):
        async with sem:
            return item, await rag.answer(item["question"])

    results = await asyncio.gather(*(one(i) for i in workload(N_REQUESTS)))
    totals = [r.total_s for _, r in results]
    ttfts = [r.ttft_s for _, r in results]
    answerable = [(g, r) for g, r in results if g["must_include"]]
    recall = statistics.mean(
        sum(s.lower() in r.answer.lower() for s in g["must_include"])
        / len(g["must_include"])
        for g, r in answerable
    )
    return {
        "step": config.name,
        "p50": pct(totals, 50),
        "p95": pct(totals, 95),
        "ttft50": pct(ttfts, 50),
        "recall": recall,
        "mini": sum(r.model.endswith("mini") for _, r in results) / len(results),
    }


provider = configure_tracing(project="atlas-latency")
tracer = provider.get_tracer("atlas.latency")
index = Index(load_chunks(Path("data/docs")))

rows = []
for step in STEPS:
    rows.append(asyncio.run(run(step, tracer)))
    provider.force_flush()

print(f"{'step':<22}{'p50 s':>7}{'p95 s':>7}{'TTFT p50':>10}{'recall':>8}{'mini':>6}")
for r in rows:
    print(
        f"{r['step']:<22}{r['p50']:>7.2f}{r['p95']:>7.2f}{r['ttft50']:>10.2f}"
        f"{r['recall']:>8.2f}{r['mini']:>6.0%}"
    )
Path("latency_results.json").write_text(json.dumps(rows, indent=2))
