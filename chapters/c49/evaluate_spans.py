"""Evaluate traced answers and attach the results to the spans in Phoenix."""

import json

import pandas as pd
from phoenix.client import Client
from phoenix.evals import LLM, create_classifier, create_evaluator, evaluate_dataframe
from phoenix.evals.utils import to_annotation_dataframe

pd.set_option("display.width", 88)

client = Client(base_url="http://localhost:8490")
golden = {g["id"]: g for g in map(json.loads, open("data/eval/atlas_golden.jsonl"))}

# 1. Pull the root spans (one per question) and join them to the golden set.
spans = client.spans.get_spans_dataframe(project_identifier="atlas-eval")
roots = spans[spans["parent_id"].isna()].set_index("context.span_id")
df = pd.DataFrame(
    {
        "input": roots["attributes.input.value"],
        "output": roots["attributes.output.value"],
        "golden_id": roots["attributes.metadata"].map(lambda m: m["golden_id"]),
    }
)
df["must_include"] = df["golden_id"].map(lambda i: golden[i]["must_include"])
df["reference"] = df["golden_id"].map(lambda i: golden[i]["reference_answer"])
df["qtype"] = df["golden_id"].map(lambda i: golden[i]["type"])

REFUSAL = "could not find"


# 2. Code evaluators: cheap, deterministic, run on every trace.
@create_evaluator(name="fact_recall")
def fact_recall(output: str, must_include: list[str]) -> float:
    if not must_include:
        return 1.0 if REFUSAL in output else 0.0
    return sum(f.lower() in output.lower() for f in must_include) / len(must_include)


@create_evaluator(name="cites_sources")
def cites_sources(output: str) -> bool:
    return REFUSAL in output or "[1]" in output or "[2]" in output


# 3. An LLM judge. The base_url points at a local fake; drop it to use the API.
judge_llm = LLM(
    provider="openai",
    model="gpt-5.4-mini",
    base_url="http://localhost:8492/v1",
    api_key="test-key",
)
correctness = create_classifier(
    name="correctness",
    prompt_template=(
        "You grade answers from an internal assistant.\n"
        "QUESTION: {input}\nANSWER: {output}\nREFERENCE: {reference}\n"
        "Is the ANSWER consistent with the REFERENCE and free of invented facts?"
    ),
    llm=judge_llm,
    choices={"correct": 1.0, "incorrect": 0.0},
)

results = evaluate_dataframe(
    dataframe=df,
    evaluators=[fact_recall, cites_sources, correctness],
    hide_tqdm_bar=True,
)

# 4. Send the scores back to Phoenix as span annotations.
annotations = to_annotation_dataframe(dataframe=results)
client.spans.log_span_annotations_dataframe(dataframe=annotations, sync=True)


annotations["qtype"] = annotations["context.span_id"].map(df["qtype"])
summary = annotations.pivot_table(
    index="qtype", columns="annotation_name", values="score", aggfunc="mean"
)
print(summary.round(2).to_string())
print(f"\nlogged {len(annotations)} annotations on {len(df)} spans")
