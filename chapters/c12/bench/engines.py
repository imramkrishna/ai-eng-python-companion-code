from pathlib import Path

import duckdb
import pandas as pd
import polars as pl

from pulse.perf import bench

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
pdf = pd.read_csv(CSV, parse_dates=["time"], engine="pyarrow")
pldf = pl.read_csv(CSV, try_parse_dates=True)


def with_pandas() -> pd.DataFrame:
    month = pdf["time"].dt.month.rename("month")
    return (
        pdf.groupby(["city", month])["pm2_5"]
        .agg(mean="mean", p95=lambda s: s.quantile(0.95))
        .reset_index()
    )


def with_polars() -> pl.DataFrame:
    return pldf.group_by("city", pl.col("time").dt.month().alias("month")).agg(
        mean=pl.col("pm2_5").mean(), p95=pl.col("pm2_5").quantile(0.95)
    )


def with_duckdb() -> pd.DataFrame:
    # DuckDB finds the local pandas DataFrame `pdf` by its variable name
    return duckdb.sql("""
        SELECT city, month(time) AS month,
               avg(pm2_5) AS mean, quantile_cont(pm2_5, 0.95) AS p95
        FROM pdf GROUP BY ALL
    """).df()


for fn in (with_pandas, with_polars, with_duckdb):
    print(bench(fn, label=fn.__name__, repeat=7))
