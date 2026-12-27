from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

Step = Callable[[pd.DataFrame], pd.DataFrame]
NUMERIC = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "pm2_5",
    "pm10",
]
LIMITS = {
    "temperature_2m": (-40, 50),
    "relative_humidity_2m": (0, 100),
    "precipitation": (0, 300),
    "wind_speed_10m": (0, 200),
    "pm2_5": (0, 1000),
    "pm10": (0, 2000),
}


def drop_duplicates(df):
    return df.drop_duplicates(subset=["city", "time"], keep="last")


def replace_sentinels(df):
    cols = [c for c in NUMERIC if c in df]
    return df.assign(**{c: df[c].replace([-999, "ERR"], np.nan) for c in cols})


def coerce_numeric(df):
    cols = [c for c in NUMERIC if c in df]
    return df.assign(**{c: pd.to_numeric(df[c], errors="coerce") for c in cols})


def clip_outliers(df):
    out = df.copy()
    for c, (lo, hi) in LIMITS.items():
        if c in out:
            out[c] = out[c].where(out[c].between(lo, hi))
    return out


def _short_gap_mask(s: pd.Series, max_hours: int) -> pd.Series:
    na = s.isna()
    run_id = (na != na.shift()).cumsum()
    run_len = na.groupby(run_id).transform("size")
    return na & (run_len <= max_hours)


def interpolate_short_gaps(max_hours: int = 3) -> Step:
    def step(df):
        def fill(g):
            g = g.set_index("time").sort_index()
            cols = [c for c in NUMERIC if c in g and c != "precipitation"]
            for c in cols:
                short = _short_gap_mask(g[c], max_hours)
                filled = g[c].interpolate(method="time", limit_area="inside")
                g[c] = g[c].where(~short, filled)
            return g.reset_index()

        parts = [fill(g) for _, g in df.groupby("city", sort=False)]
        return pd.concat(parts, ignore_index=True) if parts else df

    step.__name__ = "interpolate_short_gaps"
    return step


@dataclass
class CleaningPipeline:
    steps: list[Step]
    report: list[dict] = field(default_factory=list)

    def run(self, df: pd.DataFrame) -> pd.DataFrame:
        self.report = []
        for step in self.steps:
            before_na = int(df.isna().sum().sum())
            rows_in = len(df)
            df = step(df)
            self.report.append(
                {
                    "step": step.__name__,
                    "rows_in": rows_in,
                    "rows_out": len(df),
                    "nulls_delta": int(df.isna().sum().sum()) - before_na,
                }
            )
        return df


def default_pipeline() -> CleaningPipeline:
    return CleaningPipeline(
        [
            drop_duplicates,
            replace_sentinels,
            coerce_numeric,
            clip_outliers,
            interpolate_short_gaps(max_hours=3),
        ]
    )
