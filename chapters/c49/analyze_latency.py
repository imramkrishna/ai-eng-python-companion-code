"""Pull the case-study spans from Phoenix: cost per 1K queries and a waterfall."""

import matplotlib.pyplot as plt
import pandas as pd
from phoenix.client import Client

from services.atlas_ai.cost_report import cost_per_1k

pd.set_option("display.width", 88)

client = Client(base_url="http://localhost:8490")
spans = client.spans.get_spans_dataframe(
    project_identifier="atlas-latency", limit=20_000, timeout=60
)
roots = spans[spans["parent_id"].isna()].copy()
roots["config"] = roots["attributes.metadata"].map(lambda m: m["config"])
spans["config"] = spans["context.trace_id"].map(
    roots.set_index("context.trace_id")["config"]
)
order = roots.sort_values("start_time")["config"].unique()

llm = spans[spans["span_kind"] == "LLM"]
print(cost_per_1k(llm, by="config").loc[order].to_string())


def median_trace(config: str) -> pd.DataFrame:
    """The spans of the request whose duration is closest to that step's p50."""
    r = roots[roots["config"] == config]
    ms = (r["end_time"] - r["start_time"]).dt.total_seconds()
    trace_id = r.loc[(ms - ms.median()).abs().idxmin(), "context.trace_id"]
    t = spans[spans["context.trace_id"] == trace_id].copy()
    t0 = t["start_time"].min()
    t["start"] = (t["start_time"] - t0).dt.total_seconds()
    t["dur"] = (t["end_time"] - t["start_time"]).dt.total_seconds()
    first = t.loc[t["span_kind"] == "LLM", "events"].iloc[0][0]["timestamp"]
    t.attrs["ttft"] = (pd.Timestamp(first) - t0).total_seconds()
    return t.sort_values("start")


fig, axes = plt.subplots(2, 1, figsize=(7, 4.2), sharex=True)
for ax, config in zip(axes, [order[0], order[-1]]):
    t = median_trace(config)
    labels = list(t["name"])
    for y, (_, s) in enumerate(t.iterrows()):
        color = "C1" if s["span_kind"] == "LLM" else "C0"
        color = "C5" if s["span_kind"] == "CHAIN" else color
        ax.barh(y, s["dur"], left=s["start"], color=color, height=0.6)
        ax.text(
            s["start"] + s["dur"] + 0.03,
            y,
            f"{s['dur'] * 1000:.0f} ms",
            va="center",
            fontsize=8,
        )
    ax.axvline(t.attrs["ttft"], color="C3", linestyle="--", linewidth=1)
    ax.text(
        t.attrs["ttft"] + 0.03, 1, "first token", color="C3", fontsize=8, va="center"
    )
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_title(f"{config}: one median request", loc="left")
axes[-1].set_xlabel("seconds since request start")
axes[-1].set_xlim(0, 3.8)
fig.tight_layout()
fig.savefig("/home/claude/pybook/figures/c49-waterfall.png")
