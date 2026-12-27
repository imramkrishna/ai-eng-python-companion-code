"""Time five ways of loading 43,800 readings into an empty table."""

import time

import pandas as pd
import psycopg

from pulse.bulk import copy_readings, copy_upsert_readings
from pulse.db import make_engine, upsert_readings

PG = "postgres:postgres@localhost:5432/c08"
engine = make_engine(f"postgresql+psycopg://{PG}")
hourly = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])


def to_sql_default(df: pd.DataFrame) -> int:
    return df.to_sql("readings", engine, if_exists="append", index=False)


def to_sql_multi(df: pd.DataFrame) -> int:
    return df.to_sql(
        "readings",
        engine,
        if_exists="append",
        index=False,
        method="multi",
        chunksize=1_000,
    )


def with_psycopg(loader):
    def run(df: pd.DataFrame) -> int:
        with psycopg.connect(f"postgresql://{PG}") as conn:  # commits on exit
            return loader(conn, df)

    return run


methods = {
    "upsert_readings (Core)": lambda df: upsert_readings(engine, df),
    "to_sql default": to_sql_default,
    "to_sql method='multi'": to_sql_multi,
    "COPY": with_psycopg(copy_readings),
    "COPY + staging upsert": with_psycopg(copy_upsert_readings),
}
for name, load in methods.items():
    best = float("inf")
    for _ in range(3):
        with psycopg.connect(f"postgresql://{PG}") as conn:
            conn.execute("TRUNCATE readings")
        start = time.perf_counter()
        n = load(hourly)
        best = min(best, time.perf_counter() - start)
    rate = len(hourly) / best
    print(f"{name:<24} returned {n!s:>6}  {best:5.2f}s  {rate:>9,.0f} rows/s")
