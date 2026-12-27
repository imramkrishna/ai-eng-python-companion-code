"""Turn raw benchmark records into a comparison table."""

from pathlib import Path

import pandas as pd


def p95(s: pd.Series) -> float:
    return s.quantile(0.95)


def summarize(path: Path) -> pd.DataFrame:
    df = pd.read_json(path, lines=True)
    df["ok"] = df["error"].isna()
    ok = df[df["ok"]]
    table = ok.groupby(["provider", "model"]).agg(
        n=("case_id", "size"),
        ttft50=("ttft_s", "median"),
        ttft95=("ttft_s", p95),
        total50=("total_s", "median"),
        total95=("total_s", p95),
        tok_s=("decode_tps", "median"),
        quality=("quality", "mean"),
        usd_1k=("cost_usd", lambda s: 1000 * s.mean()),
    )
    errors = df.groupby(["provider", "model"])["ok"].apply(lambda s: (~s).sum())
    return table.join(errors.rename("err")).sort_values("quality", ascending=False)
