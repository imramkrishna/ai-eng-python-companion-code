from pathlib import Path

import duckdb
import polars as pl

from pulse.perf import bench

LAKE = Path("data/lake")
CSV = Path("bigdata/pulse_hourly_2016_2025.csv")

# Polars: hive partitions become columns; filters on them prune whole folders
lake = pl.scan_parquet(LAKE / "**/*.parquet", hive_partitioning=True)
query = (
    lake.filter((pl.col("city") == "Kathmandu") & (pl.col("year") == 2024))
    .group_by("aqi_category")
    .agg(hours=pl.len())
    .sort("aqi_category")
)
print(query.collect())

# DuckDB: the same lake through SQL
sql = f"""
    SELECT city, year, round(avg(pm2_5), 1) AS pm25,
           count(*) FILTER (WHERE aqi_category = 'Unhealthy') AS unhealthy_h
    FROM read_parquet('{LAKE}/**/*.parquet', hive_partitioning = true)
    WHERE year = 2024
    GROUP BY ALL ORDER BY pm25 DESC
"""
print(duckdb.sql(sql))

one_csv = f"SELECT avg(pm2_5) FROM read_csv('{CSV}') WHERE city = 'Kathmandu'"
one_lake = (f"SELECT avg(pm2_5) FROM read_parquet('{LAKE}/**/*.parquet', "
            "hive_partitioning = true) WHERE city = 'Kathmandu'")
print(bench(lambda: duckdb.sql(one_csv).fetchall(), label="DuckDB over CSV"))
print(bench(lambda: duckdb.sql(one_lake).fetchall(), label="DuckDB over lake"))

single = Path("data/pulse_hourly_2016_2025.parquet")
pl.read_csv(CSV, try_parse_dates=True).write_parquet(single)
print(f"CSV {CSV.stat().st_size / 1e6:.1f} MB | Parquet {single.stat().st_size / 1e6:.1f} MB")
one_file = f"SELECT avg(pm2_5) FROM '{single}' WHERE city = 'Kathmandu'"
print(bench(lambda: duckdb.sql(one_file).fetchall(), label="DuckDB over Parquet"))
