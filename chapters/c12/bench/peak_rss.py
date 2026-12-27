"""Usage: python bench/peak_rss.py {pandas,chunked,polars,duckdb}"""

import resource
import sys
import time
from pathlib import Path

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")


def pandas_full():
    import pandas as pd

    df = pd.read_csv(CSV, parse_dates=["time"])
    year = df["time"].dt.year.rename("year")
    return df.groupby(["city", year])["pm2_5"].mean()


def pandas_chunked():
    import pandas as pd

    partials = []
    for chunk in pd.read_csv(CSV, usecols=["time", "city", "pm2_5"],
                             parse_dates=["time"], chunksize=50_000):
        year = chunk["time"].dt.year.rename("year")
        # sums and counts combine across chunks; means do not
        partials.append(chunk.groupby(["city", year])["pm2_5"].agg(["sum", "count"]))
    totals = pd.concat(partials).groupby(level=["city", "year"]).sum()
    return totals["sum"] / totals["count"]


def polars_lazy():
    import polars as pl

    return (
        pl.scan_csv(CSV, try_parse_dates=True)
        .group_by("city", pl.col("time").dt.year().alias("year"))
        .agg(pl.col("pm2_5").mean())
        .collect(engine="streaming")
    )


def duckdb_sql():
    import duckdb

    return duckdb.sql(f"""
        SELECT city, year(time) AS year, avg(pm2_5) AS pm2_5
        FROM read_csv('{CSV}') GROUP BY ALL
    """).fetchall()


STRATEGIES = {"pandas": pandas_full, "chunked": pandas_chunked,
              "polars": polars_lazy, "duckdb": duckdb_sql}

if __name__ == "__main__":
    name = sys.argv[1]
    start = time.perf_counter()
    result = STRATEGIES[name]()
    elapsed = time.perf_counter() - start
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # KiB on Linux
    print(f"{name:<8} {len(result):>3} groups  {elapsed * 1000:7,.0f} ms"
          f"  peak RSS {peak_mb:6.0f} MB")
