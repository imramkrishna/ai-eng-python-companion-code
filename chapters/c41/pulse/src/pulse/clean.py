"""Reusable, reportable cleaning for Pulse hourly readings."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from typing import Literal

import numpy as np
import pandas as pd
import pandera.pandas as pa

logger = logging.getLogger(__name__)

KEYS = ("city", "time")
MEASUREMENTS = (
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "pm2_5",
    "pm10",
)
# Physically plausible ranges for Nepal; anything outside is a sensor error.
PHYSICAL_BOUNDS: dict[str, tuple[float, float]] = {
    "temperature_2m": (-40.0, 50.0),
    "relative_humidity_2m": (0.0, 100.0),
    "precipitation": (0.0, 300.0),
    "wind_speed_10m": (0.0, 200.0),
    "pm2_5": (0.0, 1000.0),
    "pm10": (0.0, 2000.0),
}
SENTINELS = (-999, -9999, "ERR", "NA", "N/A", "")
CITIES = ("Kathmandu", "Pokhara", "Biratnagar", "Bharatpur", "Dharan")


class CleaningError(RuntimeError):
    """A pipeline step failed; the message names the step."""


@dataclass(frozen=True)
class Step:
    """A named DataFrame -> DataFrame transformation."""

    name: str
    func: Callable[[pd.DataFrame], pd.DataFrame]

    def __call__(self, df: pd.DataFrame) -> pd.DataFrame:
        return self.func(df)


@dataclass(frozen=True)
class StepReport:
    step: str
    rows_in: int
    rows_out: int
    cells_changed: int
    nulls_after: int
    seconds: float


def _present(df: pd.DataFrame, cols: Sequence[str]) -> list[str]:
    return [c for c in cols if c in df.columns]


def _cells_changed(before: pd.DataFrame, after: pd.DataFrame) -> int:
    """Count cells whose value or missingness differs, on surviving rows."""
    before = before.reindex(after.index)
    changed = 0
    for col in after.columns.intersection(before.columns):
        old, new = before[col], after[col]
        if old.dtype != new.dtype:  # e.g. "5.2 km/h" -> 5.2
            old, new = old.astype(object), new.astype(object)
        same = (old == new) | (old.isna() & new.isna())
        changed += int((~same).sum())
    return changed


class CleaningPipeline:
    """Run steps in order and record what each one did."""

    def __init__(
        self, steps: list[Step], schema: pa.DataFrameSchema | None = None
    ) -> None:
        self.steps = list(steps)
        self.schema = schema
        self.report: list[StepReport] = []

    def run(self, df: pd.DataFrame) -> pd.DataFrame:
        self.report = []
        current = df
        for step in self.steps:
            start = time.perf_counter()
            try:
                result = step(current)
            except Exception as exc:
                raise CleaningError(f"step {step.name!r} failed: {exc}") from exc
            if not isinstance(result, pd.DataFrame):
                raise CleaningError(f"step {step.name!r} returned {type(result)}")
            entry = StepReport(
                step=step.name,
                rows_in=len(current),
                rows_out=len(result),
                cells_changed=_cells_changed(current, result),
                nulls_after=int(result.isna().sum().sum()),
                seconds=round(time.perf_counter() - start, 4),
            )
            self.report.append(entry)
            logger.info("cleaning step done", extra=asdict(entry))
            current = result
        if self.schema is not None:
            current = self.schema.validate(current, lazy=True)
        return current

    def report_frame(self) -> pd.DataFrame:
        return pd.DataFrame([asdict(r) for r in self.report]).set_index("step")


def drop_duplicates(subset: Sequence[str] | None = KEYS) -> Step:
    """Keep the last row per key (a later export corrects an earlier one)."""

    def run(df: pd.DataFrame) -> pd.DataFrame:
        cols = _present(df, subset) if subset else None
        return df.drop_duplicates(subset=cols or None, keep="last")

    return Step("drop_duplicates", run)


def replace_sentinels(sentinels: Sequence[object] = SENTINELS) -> Step:
    """Turn placeholder codes such as -999 and 'ERR' into real missing values."""

    def run(df: pd.DataFrame) -> pd.DataFrame:
        cols = [c for c in df.columns if c not in KEYS]
        return df.assign(**{c: df[c].replace(list(sentinels), np.nan) for c in cols})

    return Step("replace_sentinels", run)


def coerce_numeric(columns: Sequence[str] = MEASUREMENTS) -> Step:
    """Parse '5.2 km/h'-style strings to float; unparseable text becomes NaN."""
    number = r"^\s*([-+]?\d+(?:\.\d+)?)"

    def to_float(s: pd.Series) -> pd.Series:
        if pd.api.types.is_numeric_dtype(s):
            return s.astype("float64")
        text = s.astype("str").str.extract(number, expand=False)
        return pd.to_numeric(text, errors="coerce").astype("float64")

    def run(df: pd.DataFrame) -> pd.DataFrame:
        return df.assign(**{c: to_float(df[c]) for c in _present(df, columns)})

    return Step("coerce_numeric", run)


def clip_outliers(
    bounds: dict[str, tuple[float, float]] | None = None,
    mode: Literal["clip", "null"] = "clip",
) -> Step:
    """Enforce physical bounds: clip drift to the limit, or null the value."""
    limits = bounds or PHYSICAL_BOUNDS

    def run(df: pd.DataFrame) -> pd.DataFrame:
        fixed = {}
        for col, (low, high) in limits.items():
            if col not in df.columns:
                continue
            s = df[col]
            if mode == "clip":
                fixed[col] = s.clip(lower=low, upper=high)
            else:
                fixed[col] = s.where(s.between(low, high) | s.isna())
        return df.assign(**fixed)

    return Step("clip_outliers", run)


def _fill_short(group: pd.DataFrame, cols: list[str], max_hours: int) -> pd.DataFrame:
    g = group.sort_values("time")
    t = g["time"]
    hour = pd.Timedelta(hours=1)
    filled = {}
    for col in cols:
        s = g[col]
        if not s.isna().any():
            continue
        # Gap length measured in time, not rows, so missing rows count too.
        valid_t = t.where(s.notna())
        gap_hours = (valid_t.bfill() - valid_t.ffill()) / hour - 1  # type: ignore[operator]
        guess = s.set_axis(t).interpolate(method="time", limit_area="inside")
        fill_here = s.isna() & (gap_hours <= max_hours)
        filled[col] = s.mask(fill_here, guess.to_numpy())
    return g.assign(**filled)


def interpolate_short_gaps(
    max_hours: int = 3, columns: Sequence[str] = MEASUREMENTS
) -> Step:
    """Time-interpolate gaps of at most `max_hours`; leave longer gaps missing."""

    def run(df: pd.DataFrame) -> pd.DataFrame:
        if not pd.api.types.is_datetime64_any_dtype(df["time"]):
            raise TypeError("column 'time' must be datetime64; parse it first")
        cols = _present(df, columns)
        if "city" not in df.columns:
            return _fill_short(df, cols, max_hours).reindex(df.index)
        parts = [
            _fill_short(g, cols, max_hours) for _, g in df.groupby("city", sort=False)
        ]
        return pd.concat(parts).reindex(df.index)

    return Step("interpolate_short_gaps", run)


def _bounded(col: str) -> pa.Column:
    low, high = PHYSICAL_BOUNDS[col]
    return pa.Column(float, pa.Check.in_range(low, high), nullable=True, required=False)


READINGS_SCHEMA = pa.DataFrameSchema(
    {
        "time": pa.Column(pa.DateTime),
        "city": pa.Column(str, pa.Check.isin(CITIES)),
        **{col: _bounded(col) for col in MEASUREMENTS},
    },
    unique=list(KEYS),
)


def default_pipeline() -> CleaningPipeline:
    """The standard Pulse cleaning sequence, validated against the schema."""
    return CleaningPipeline(
        [
            drop_duplicates(),
            replace_sentinels(),
            coerce_numeric(),
            clip_outliers(),
            interpolate_short_gaps(max_hours=3),
        ],
        schema=READINGS_SCHEMA,
    )
