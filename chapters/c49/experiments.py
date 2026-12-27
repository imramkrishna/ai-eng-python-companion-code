"""Upload the golden set as a Phoenix dataset and compare two pipeline versions."""

import asyncio
import json
from pathlib import Path

from openinference.instrumentation import TracerProvider
from phoenix.client import Client

from services.atlas_ai.rag.corpus import Index, load_chunks
from services.atlas_ai.rag.traced_pipeline import AtlasRAG, PipelineConfig

client = Client(base_url="http://localhost:8490")
golden = [json.loads(line) for line in open("data/eval/atlas_golden.jsonl")]

dataset = client.datasets.create_dataset(
    name="atlas-golden-v1",
    dataset_description="30 Pulse Labs questions with reference answers",
    inputs=[{"question": g["question"]} for g in golden],
    outputs=[
        {"reference": g["reference_answer"], "must_include": g["must_include"]}
        for g in golden
    ],
    metadata=[{"type": g["type"], "expected_doc": g["expected_doc"]} for g in golden],
)
print(f"dataset {dataset.name}: {len(dataset)} examples, version {dataset.version_id}")

index = Index(load_chunks(Path("data/docs")))
silent = TracerProvider().get_tracer("experiments")  # no exporter: spans dropped


def make_task(config: PipelineConfig):
    rag = AtlasRAG(index, config, silent)

    def task(input: dict) -> dict:
        result = asyncio.run(rag.answer(input["question"]))
        return {"answer": result.answer, "docs": result.docs}

    return task


def fact_recall(output: dict, expected: dict) -> float:
    facts = expected["must_include"]
    if not facts:  # unanswerable: the right answer is a refusal
        return float("could not find" in output["answer"])
    hits = sum(f.lower() in output["answer"].lower() for f in facts)
    return hits / len(facts)


def doc_hit(output: dict, metadata: dict) -> bool:
    expected = metadata["expected_doc"]
    if expected is None:
        return True
    wanted = expected if isinstance(expected, list) else [expected]
    return all(doc in output["docs"] for doc in wanted)


for config in [
    PipelineConfig(name="k8-rerank50"),
    PipelineConfig(name="k6-rerank20", candidates=20, context_chunks=6),
    PipelineConfig(name="k3-rerank20", candidates=20, context_chunks=3),
]:
    client.experiments.run_experiment(
        dataset=dataset,
        task=make_task(config),
        evaluators=[fact_recall, doc_hit],
        experiment_name=config.name,
        experiment_metadata={
            "candidates": config.candidates,
            "k": config.context_chunks,
        },
        print_summary=False,
        timeout=120,
    )
