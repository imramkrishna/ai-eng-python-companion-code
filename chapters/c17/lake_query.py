"""Ad hoc analytics straight from the staged Parquet zone with DuckDB."""

import time

import duckdb

t0 = time.perf_counter()
result = duckdb.sql(
    """
    SELECT city,
           date_trunc('month', time) AS month,
           round(avg(pm2_5), 1)      AS pm25,
           count(*)                  AS hours
    FROM read_parquet('data/lake/staged/readings/*/*.parquet',
                      hive_partitioning = true)
    WHERE "date" BETWEEN DATE '2025-01-01' AND DATE '2025-02-28'
      AND city IN ('Kathmandu', 'Pokhara')
    GROUP BY ALL
    ORDER BY city, month
    """
)
print(result)
print(f"{time.perf_counter() - t0:.3f}s")
