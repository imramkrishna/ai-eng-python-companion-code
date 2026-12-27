"""Pulse ETL: extract -> validate -> transform -> load, recorded in a run ledger."""

from __future__ import annotations

import argparse
import logging
import time
import uuid
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pandas as pd
import pandera.pandas as pa
from sqlalchemy import Engine, func, insert, select, update

from pulse.aqi import pm25_category
from pulse.clean import default_pipeline
from pulse.config import get_settings
from pulse.db import (
    daily_city_stats,
    make_engine,
    metadata,
    pipeline_runs,
    readings,
    upsert_df,
    upsert_readings,
)
from pulse.features import daily_summary
from pulse.lake import write_partition
from pulse.logging_config import configure_logging
from pulse.sources import DataSource, OpenMeteoFileSource

log = logging.getLogger(__name__)

PIPELINE = "pulse_daily"
CONTEXT = timedelta(days=1)  # neighbors needed so gap filling is deterministic


# --- Extract ---------------------------------------------------------------------
def extract(
    source: DataSource, cities: Iterable[str], start: date, end: date
) -> pd.DataFrame:
    """Fetch every city for [start, end] and stack them in the tidy schema."""
    frames = [source.fetch(city, start, end) for city in cities]
    frames = [f for f in frames if not f.empty]
    if not frames:
        raise ValueError(f"source returned no rows for {start}..{end}")
    return pd.concat(frames, ignore_index=True)


# --- Validate: the data contract --------------------------------------------------
def build_contract(cities: Sequence[str], unique: bool = False) -> pa.DataFrameSchema:
    def measure(lo: float, hi: float) -> pa.Column:
        return pa.Column(float, pa.Check.in_range(lo, hi), nullable=True, coerce=True)

    return pa.DataFrameSchema(
        {
            "time": pa.Column("datetime64[ns]", nullable=False, coerce=True),
            "city": pa.Column(str, pa.Check.isin(list(cities))),
            "temperature_2m": measure(-40, 50),
            "relative_humidity_2m": measure(0, 100),
            "precipitation": measure(0, 300),
            "wind_speed_10m": measure(0, 200),
            "pm2_5": measure(0, 1000),
            "pm10": measure(0, 2000),
        },
        strict="filter",  # drop columns the contract does not know about
        unique=["city", "time"] if unique else None,
    )


def validate(
    df: pd.DataFrame, cities: Sequence[str]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split rows into (valid, rejected); rejected rows carry a `reason`."""
    contract = build_contract(cities)
    try:
        return contract.validate(df, lazy=True), df.iloc[0:0].assign(reason="")
    except pa.errors.SchemaErrors as exc:
        cases = exc.failure_cases
        if cases["index"].isna().any():  # a column is missing or the wrong type
            raise
        cases = cases.assign(reason=cases["column"] + ": " + cases["check"].astype(str))
        reasons = cases.groupby("index")["reason"].agg("; ".join)
        bad = df.index.isin(reasons.index)
        rejected = df[bad].assign(reason=reasons)
        return contract.validate(df[~bad]), rejected


# --- Transform -----------------------------------------------------------------
def transform(df: pd.DataFrame) -> pd.DataFrame:
    """Clean hourly readings with the Chapter 11 pipeline; enforce the contract."""
    pipeline = default_pipeline()
    clean = pipeline.run(df)
    for step in pipeline.report:
        log.debug("clean step %s", step)
    cities = sorted(clean["city"].unique())
    clean = build_contract(cities, unique=True).validate(clean)  # bug => fail
    return clean.sort_values(["city", "time"], ignore_index=True)


def build_daily_stats(hourly: pd.DataFrame) -> pd.DataFrame:
    """One row per city and day, in the daily_city_stats shape."""
    daily = daily_summary(hourly).round(2)
    return daily.assign(aqi_category=daily["pm25_mean"].map(pm25_category))


# --- Load --------------------------------------------------------------------------
@dataclass
class LoadResult:
    readings: int
    daily: int


def load(df: pd.DataFrame, engine: Engine) -> LoadResult:
    """Upsert hourly rows, then rebuild the daily stats of every day touched."""
    n_readings = upsert_readings(engine, df)
    if df.empty:
        return LoadResult(0, 0)
    first = df["time"].min().normalize()
    last = df["time"].max().normalize() + pd.Timedelta(days=1)
    query = select(readings).where(
        readings.c.city.in_(df["city"].unique().tolist()),
        readings.c.time >= first,
        readings.c.time < last,
    )
    with engine.connect() as conn:  # aggregate what the warehouse holds,
        hourly = pd.read_sql(query, conn)  # not just this batch
    daily = build_daily_stats(hourly)
    n_daily = upsert_df(engine, daily_city_stats, daily, keys=["city", "date"])
    return LoadResult(n_readings, n_daily)


# --- Orchestration and the run ledger ----------------------------------------------
@dataclass
class RunStats:
    run_id: str
    pipeline: str
    run_date: date
    status: str = "running"
    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_s: float | None = None
    rows_extracted: int = 0
    rows_rejected: int = 0
    rows_loaded: int = 0
    daily_rows: int = 0
    error: str | None = None


def run_pipeline(
    run_date: date,
    *,
    engine: Engine | None = None,
    source: DataSource | None = None,
    lake_dir: Path | None = None,
) -> RunStats:
    """Process one logical day end to end. Safe to rerun for the same date."""
    settings = get_settings()
    engine = engine or make_engine(settings.database_url)
    source = source or OpenMeteoFileSource(settings.data_dir / "raw" / "openmeteo")
    lake_dir = lake_dir or settings.data_dir / "lake"
    stats = RunStats(uuid.uuid4().hex[:12], PIPELINE, run_date)
    stats.started_at = datetime.now(UTC)
    t0 = time.perf_counter()
    with engine.begin() as conn:
        conn.execute(insert(pipeline_runs).values(**asdict(stats)))
    try:
        raw = extract(source, settings.cities, run_date - CONTEXT, run_date + CONTEXT)
        valid, rejected = validate(raw, settings.cities)
        clean = transform(valid)
        day = clean[clean["time"].dt.date == run_date]  # trim the context away
        rejected = rejected[rejected["time"].dt.date == run_date]
        if not rejected.empty:
            write_partition(rejected, lake_dir / "quarantine", date=run_date)
        write_partition(day, lake_dir / "staged" / "readings", date=run_date)
        result = load(day, engine)
        stats.rows_extracted = int((raw["time"].dt.date == run_date).sum())
        stats.rows_rejected = len(rejected)
        stats.rows_loaded, stats.daily_rows = result.readings, result.daily
        stats.status = "success"
    except Exception as exc:
        stats.status, stats.error = "failed", f"{type(exc).__name__}: {exc}"[:2000]
        log.exception("run %s for %s failed", stats.run_id, run_date)
        raise
    finally:
        stats.finished_at = datetime.now(UTC)
        stats.duration_s = round(time.perf_counter() - t0, 3)
        with engine.begin() as conn:
            conn.execute(
                update(pipeline_runs)
                .where(pipeline_runs.c.run_id == stats.run_id)
                .values(**asdict(stats))
            )
        log.info(
            "run=%s date=%s status=%s loaded=%d rejected=%d %.2fs",
            stats.run_id, run_date, stats.status, stats.rows_loaded,
            stats.rows_rejected, stats.duration_s,
        )  # fmt: skip
    return stats


def watermark(engine: Engine) -> date | None:
    """The latest logical date that finished successfully."""
    query = select(func.max(pipeline_runs.c.run_date)).where(
        pipeline_runs.c.pipeline == PIPELINE, pipeline_runs.c.status == "success"
    )
    with engine.connect() as conn:
        return conn.execute(query).scalar_one()


def backfill(start: date, end: date, *, engine: Engine | None = None) -> list[RunStats]:
    """Run each day in [start, end] in order; stop at the first failure."""
    settings = get_settings()
    engine = engine or make_engine(settings.database_url)
    source = OpenMeteoFileSource(settings.data_dir / "raw" / "openmeteo")  # shared
    days = pd.date_range(start, end, freq="D").date
    return [run_pipeline(day, engine=engine, source=source) for day in days]


# --- Command-line interface ---------------------------------------------------------
def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pulse-etl", description=__doc__)
    parser.add_argument("--log-level", default="INFO")
    sub = parser.add_subparsers(dest="command", required=True)
    run_p = sub.add_parser("run", help="process one logical date")
    run_p.add_argument("--date", type=date.fromisoformat, required=True)
    fill_p = sub.add_parser("backfill", help="process every date in a range")
    fill_p.add_argument("--start", type=date.fromisoformat, required=True)
    fill_p.add_argument("--end", type=date.fromisoformat, required=True)
    catch_p = sub.add_parser("catchup", help="process dates after the watermark")
    catch_p.add_argument("--until", type=date.fromisoformat, required=True)
    sub.add_parser("init-db", help="create the warehouse tables")
    args = parser.parse_args(argv)

    configure_logging(args.log_level)
    engine = make_engine(get_settings().database_url)
    if args.command == "init-db":
        metadata.create_all(engine)
    elif args.command == "run":
        run_pipeline(args.date, engine=engine)
    elif args.command == "backfill":
        runs = backfill(args.start, args.end, engine=engine)
        total = sum(r.rows_loaded for r in runs)
        print(f"backfilled {len(runs)} days, {total:,} hourly rows")
    elif args.command == "catchup":
        mark = watermark(engine)
        if mark is None:
            parser.error("no successful run yet: use backfill first")
        if mark >= args.until:
            print(f"up to date (watermark {mark})")
        else:
            backfill(mark + timedelta(days=1), args.until, engine=engine)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
