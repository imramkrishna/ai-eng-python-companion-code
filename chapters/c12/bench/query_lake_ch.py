from pathlib import Path

import duckdb

from pulse.perf import bench

LAKE = Path("data/lake")
CSV = Path("bigdata/pulse_hourly_2016_2025.csv")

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
