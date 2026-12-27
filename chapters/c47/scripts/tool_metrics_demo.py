"""Tool-call accuracy for both Atlas versions, plus the Ragas equivalents."""

import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd
from ragas.messages import AIMessage, HumanMessage, ToolCall
from ragas.metrics.collections import ToolCallAccuracy, ToolCallF1

from services.atlas_ai.evals.golden_v2 import load_golden_v2
from services.atlas_ai.evals.tool_metrics import score_tools

pd.set_option("display.width", 88)
cases = load_golden_v2(Path("data/eval/atlas_golden_v2.jsonl"))
summary = {}
for version in ("naive", "guarded"):
    runs = json.loads(Path(f"runs_{version}.json").read_text("utf-8"))
    scores = pd.DataFrame(
        [asdict(score_tools(c.expected_tools, runs[c.id]["tool_calls"])) for c in cases]
    )
    summary[version] = scores.mean().round(3)
print(pd.DataFrame(summary).to_string())

# The same idea in Ragas: names AND arguments must match exactly.
f1, acc = ToolCallF1(), ToolCallAccuracy()
convo = [
    HumanMessage(content="Which city had the highest mean PM2.5 in January 2025?"),
    AIMessage(content="", tool_calls=[ToolCall(name="run_sql", args={"query": "..."})]),
]
for ref_args in ({"query": "..."}, {"query": "SELECT city ..."}):
    ref = [ToolCall(name="run_sql", args=ref_args)]
    print(
        f"ragas ref args {ref_args}: "
        f"f1={f1.score(user_input=convo, reference_tool_calls=ref).value:.1f} "
        f"accuracy={acc.score(user_input=convo, reference_tool_calls=ref).value:.1f}"
    )
