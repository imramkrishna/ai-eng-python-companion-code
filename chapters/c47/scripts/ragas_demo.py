"""Score recorded Atlas runs with Ragas metrics and the scripted components."""

import json
from pathlib import Path

import pandas as pd
from ragas.metrics.collections import (
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    Faithfulness,
)

from services.atlas_ai.evals.golden_v2 import load_golden_v2
from services.atlas_ai.evals.ragas_judge import HashingEmbeddings, ScriptedRagasLLM

pd.set_option("display.width", 88)
llm, embeddings = ScriptedRagasLLM(), HashingEmbeddings()
cases = load_golden_v2(Path("data/eval/atlas_golden_v2.jsonl"))
runs = json.loads(Path("runs_guarded.json").read_text("utf-8"))
scored = [
    c
    for c in cases  # RAG metrics need an answer and retrieved text
    if c.expected_behavior in ("answer", "clarify") and runs[c.id]["contexts"]
]

samples = [
    {
        "user_input": c.question,
        "response": runs[c.id]["answer"],
        "retrieved_contexts": runs[c.id]["contexts"],
        "reference": c.reference_answer,
    }
    for c in scored
]
jobs = {  # metric -> the sample fields its ascore() takes
    "faith": (Faithfulness(llm=llm), ("user_input", "response", "retrieved_contexts")),
    "relevancy": (
        AnswerRelevancy(llm=llm, embeddings=embeddings, strictness=1),
        ("user_input", "response"),
    ),
    "ctx_prec": (
        ContextPrecision(llm=llm),
        ("user_input", "reference", "retrieved_contexts"),
    ),
    "ctx_recall": (
        ContextRecall(llm=llm),
        ("user_input", "reference", "retrieved_contexts"),
    ),
}
scores = {}
for name, (metric, fields) in jobs.items():
    inputs = [{f: sample[f] for f in fields} for sample in samples]
    scores[name] = [result.value for result in metric.batch_score(inputs)]
df = pd.DataFrame(scores, index=[c.id for c in scored])
df["category"] = [c.category for c in scored]

print(f"{len(df)} cases scored, {llm.calls} judge calls")
print(df.groupby("category").mean().round(2).to_string())
print("\nlowest context recall:")
print(df.nsmallest(3, "ctx_recall").round(2).to_string())
df.to_csv("ragas_guarded.csv")
