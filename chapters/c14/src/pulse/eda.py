"""Automated EDA reports: python -m pulse.eda data.csv --out reports/eda"""

from __future__ import annotations

import argparse
import calendar
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from jinja2 import Environment, PackageLoader, select_autoescape
from markupsafe import Markup
from matplotlib.figure import Figure


@dataclass(frozen=True, order=True)
class Finding:
    score: float  # 0..1: how much a reader should care
    text: str
    columns: tuple[str, ...] = ()


def gap_runs(s: pd.Series) -> pd.Series:
    """Lengths of consecutive runs of missing values in an ordered series."""
    isna = s.isna()
    lengths = isna.groupby(isna.ne(isna.shift()).cumsum()).sum()
    return lengths[lengths > 0]


@dataclass
class EDAReport:
    df: pd.DataFrame
    title: str = "EDA report"
    time_col: str | None = None
    group_col: str | None = None
    top_n: int = 6
    overview: dict[str, object] = field(default_factory=dict, init=False)
    tables: dict[str, pd.DataFrame] = field(default_factory=dict, init=False)
    findings: list[Finding] = field(default_factory=list, init=False)
    figures: dict[str, Path] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        if self.df.empty:
            raise ValueError("cannot profile an empty DataFrame")
        if self.time_col is None:  # first datetime column, if any
            dt = self.df.select_dtypes("datetime").columns
            self.time_col = dt[0] if len(dt) else None
        if self.time_col:
            keys = [c for c in (self.group_col, self.time_col) if c]
            self.df = self.df.sort_values(keys, ignore_index=True)
        self.numeric = self.df.select_dtypes("number").columns.tolist()

    # ---------------------------------------------------------------- build
    def build(self) -> EDAReport:
        self.overview = self._overview()
        self.tables = {
            "missing": self._missing(),
            "numeric": self._numeric_stats(),
            "correlations": self._top_correlations(),
        }
        if self.time_col:
            self.tables["monthly"] = self._monthly_profile()
        self.findings = sorted(self._find(), reverse=True)[: self.top_n]
        return self

    def _overview(self) -> dict[str, object]:
        df = self.df
        info: dict[str, object] = {
            "rows": len(df),
            "columns": df.shape[1],
            "memory_mb": round(df.memory_usage(deep=True).sum() / 1e6, 1),
            "duplicate_rows": int(df.duplicated().sum()),
        }
        if self.time_col:
            t = df[self.time_col]
            info["time_range"] = f"{t.min()} to {t.max()}"
        if self.group_col:
            info["groups"] = int(df[self.group_col].nunique())
        return info

    def _missing(self) -> pd.DataFrame:
        cols = [c for c in self.df.columns if self.df[c].isna().any()]
        rows = []
        for col in cols:
            s = self.df[col]
            runs = (
                s.groupby(self.df[self.group_col]).apply(gap_runs)
                if self.group_col  # gaps must not run across groups
                else gap_runs(s)
            )
            rows.append(
                {
                    "column": col,
                    "missing": int(s.isna().sum()),
                    "pct": 100 * s.isna().mean(),
                    "longest_gap": int(runs.max()),
                }
            )
        return pd.DataFrame(rows, columns=["column", "missing", "pct", "longest_gap"])

    def _numeric_stats(self) -> pd.DataFrame:
        x = self.df[self.numeric]
        stats = x.describe().T.drop(columns=["count"])
        q1, q3 = x.quantile(0.25), x.quantile(0.75)
        fence_lo, fence_hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        stats["skew"] = x.skew()
        stats["zeros_pct"] = 100 * (x == 0).mean()
        stats["outliers_pct"] = 100 * (x.lt(fence_lo) | x.gt(fence_hi)).mean()
        return stats

    def _top_correlations(self, k: int = 10) -> pd.DataFrame:
        corr = self.df[self.numeric].corr(method="spearman")
        upper = corr.where(np.triu(np.ones(corr.shape, dtype=bool), k=1))
        pairs = upper.stack().rename("rho").reset_index()
        pairs.columns = ["a", "b", "rho"]
        return pairs.reindex(pairs["rho"].abs().sort_values(ascending=False).index)[:k]

    def _monthly_profile(self) -> pd.DataFrame:
        month = self.df[self.time_col].dt.month.rename("month")
        return self.df[self.numeric].groupby(month).mean()

    # ------------------------------------------------------------- findings
    def _find(self) -> list[Finding]:
        out: list[Finding] = []
        for r in self.tables["missing"].itertuples():
            text = (
                f"{r.column} is missing {r.pct:.1f}% of values; "
                f"the longest gap is {r.longest_gap} consecutive rows."
            )
            score = min(1.0, r.pct / 5 + r.longest_gap / 100)
            out.append(Finding(score, text, (r.column,)))
        redundant: set[str] = set()
        for r in self.tables["correlations"].itertuples():
            rho = f"(Spearman rho = {r.rho:.2f})"
            if abs(r.rho) >= 0.95:
                redundant.add(r.b)  # report on a, stay quiet about its twin b
                text = f"{r.a} and {r.b} are nearly redundant {rho}."
                out.append(Finding(0.7, text, (r.a,)))
            elif abs(r.rho) >= 0.5:
                text = f"{r.a} and {r.b} are strongly related {rho}."
                out.append(Finding(0.8 * abs(r.rho), text, (r.a, r.b)))
        for col, r in self.tables["numeric"].iterrows():
            if r["zeros_pct"] >= 50:
                text = f"{col} is zero in {r['zeros_pct']:.0f}% of rows (event-like)."
                out.append(Finding(0.5, text, (col,)))
            elif r["skew"] > 1:
                text = (
                    f"{col} is right-skewed (skew {r['skew']:.1f}; "
                    f"median {r['50%']:.1f} vs mean {r['mean']:.1f})."
                )
                out.append(Finding(min(0.9, r["skew"] / 3), text, (col,)))
        if "monthly" in self.tables:
            m = self.tables["monthly"]
            ratio = m.max() / m.min().where(m.min() > 0)  # NaN where min <= 0
            for col in ratio[ratio >= 3].index:
                hi, lo = m[col].idxmax(), m[col].idxmin()
                text = (
                    f"{col} is seasonal: its monthly mean peaks in "
                    f"{calendar.month_name[hi]} at {ratio[col]:.1f}x the "
                    f"{calendar.month_name[lo]} low."
                )
                out.append(Finding(min(1.0, ratio[col] / 10), text, (col,)))
        return [f for f in out if not redundant.intersection(f.columns)]

    # -------------------------------------------------------------- figures
    def save_figures(self, out_dir: Path) -> dict[str, Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        n = len(self.numeric)
        fig = Figure(figsize=(7, 1.8 * ((n + 2) // 3)), layout="constrained")
        axes = fig.subplots((n + 2) // 3, 3, squeeze=False).flat
        for ax, col in zip(axes, self.numeric, strict=False):
            ax.hist(self.df[col].dropna(), bins=50)
            ax.set_title(col, fontsize=9)
        self.figures["distributions"] = out_dir / "distributions.png"
        fig.savefig(self.figures["distributions"])
        return self.figures

    # ------------------------------------------------------------ rendering
    def to_markdown(self) -> str:
        if not self.overview:
            raise RuntimeError("call build() before rendering")
        lines = [f"# {self.title}", ""]
        lines += [f"- **{k.replace('_', ' ')}**: {v}" for k, v in self.overview.items()]
        lines += ["", "## Top findings", ""]
        lines += [f"{i}. {f.text}" for i, f in enumerate(self.findings, 1)]
        for name, table in self.tables.items():
            lines += ["", f"## {name.capitalize()}", ""]
            if table.empty:
                lines.append("_none_")
            else:
                index = name not in ("missing", "correlations")
                lines.append(table.to_markdown(index=index, floatfmt=".2f"))
        for name, path in self.figures.items():
            lines += ["", f"![{name}]({path.name})"]
        return "\n".join(lines) + "\n"

    def to_html(self) -> str:
        if not self.overview:
            raise RuntimeError("call build() before rendering")
        env = Environment(
            loader=PackageLoader("pulse", "templates"),
            autoescape=select_autoescape(["html", "html.j2"]),  # see Warning
        )
        tables = {
            name: Markup(t.to_html(float_format="{:.2f}".format, border=0))
            for name, t in self.tables.items()
        }  # pandas escapes cell text itself, so the HTML is safe to embed
        return env.get_template("eda_report.html.j2").render(
            title=self.title,
            overview=self.overview,
            findings=self.findings,
            tables=tables,
            figures={k: p.name for k, p in self.figures.items()},
        )

    def save(self, out_dir: Path) -> dict[str, Path]:
        if not self.overview:
            self.build()
        paths = dict(self.save_figures(out_dir))
        paths["markdown"] = out_dir / "report.md"
        paths["html"] = out_dir / "report.html"
        paths["markdown"].write_text(self.to_markdown(), encoding="utf-8")
        paths["html"].write_text(self.to_html(), encoding="utf-8")
        return paths


# -------------------------------------------------------------------- CLI
def load_table(path: Path, time_col: str | None) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    header = pd.read_csv(path, nrows=0).columns
    return pd.read_csv(path, parse_dates=[time_col] if time_col in header else None)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pulse-eda", description=__doc__)
    parser.add_argument("path", type=Path, help="CSV or Parquet file")
    parser.add_argument("--out", type=Path, default=Path("reports/eda"))
    parser.add_argument("--title", default=None)
    parser.add_argument("--time-col", default="time")
    parser.add_argument("--group-col", default=None)
    parser.add_argument("--top", type=int, default=6)
    args = parser.parse_args(argv)

    df = load_table(args.path, args.time_col)
    time_col = args.time_col if args.time_col in df.columns else None
    report = EDAReport(
        df,
        title=args.title or f"EDA: {args.path.name}",
        time_col=time_col,
        group_col=args.group_col,
        top_n=args.top,
    ).build()
    for kind, path in report.save(args.out).items():
        print(f"wrote {kind:<14} {path}")
    print("\nTop findings:")
    for i, finding in enumerate(report.findings, 1):
        print(f"{i}. {finding.text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
