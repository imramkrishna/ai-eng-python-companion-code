"""Send a few traced Atlas questions to the local Phoenix server."""

import asyncio
from pathlib import Path

from services.atlas_ai.rag.corpus import Index, load_chunks
from services.atlas_ai.rag.traced_pipeline import AtlasRAG, PipelineConfig
from services.atlas_ai.tracing_phoenix import configure_tracing

provider = configure_tracing(project="atlas-dev")
tracer = provider.get_tracer("atlas.rag")

index = Index(load_chunks(Path("data/docs")))
rag = AtlasRAG(index, PipelineConfig(), tracer)

QUESTIONS = [
    "How much is the on-call stipend per week?",
    "What should I do when PulseNullRateHigh fires?",
    "My email is sita.k@example.com and phone 9841234567. How often must "
    "API keys be rotated?",
]


async def main() -> None:
    for q in QUESTIONS:
        result = await rag.answer(q)
        print(f"{result.total_s:.2f}s {result.model:<9} {result.answer[:60]}")


asyncio.run(main())
provider.force_flush()
print(f"{len(index.chunks)} chunks indexed; traces sent to project 'atlas-dev'")
