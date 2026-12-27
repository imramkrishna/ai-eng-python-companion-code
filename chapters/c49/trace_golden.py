"""Answer every golden question once, traced into the 'atlas-eval' project."""

import asyncio
import json
from pathlib import Path

from services.atlas_ai.rag.corpus import Index, load_chunks
from services.atlas_ai.rag.traced_pipeline import AtlasRAG, PipelineConfig
from services.atlas_ai.tracing_phoenix import configure_tracing

provider = configure_tracing(project="atlas-eval")
rag = AtlasRAG(
    Index(load_chunks(Path("data/docs"))),
    PipelineConfig(name="v2", parallel_retrieval=True, candidates=20, context_chunks=6),
    provider.get_tracer("atlas.rag"),
)
golden = [json.loads(line) for line in open("data/eval/atlas_golden.jsonl")]


async def main() -> None:
    await asyncio.gather(
        *(rag.answer(g["question"], metadata={"golden_id": g["id"]}) for g in golden)
    )


asyncio.run(main())
provider.force_flush()
print(f"traced {len(golden)} questions")
