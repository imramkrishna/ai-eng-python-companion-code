from pathlib import Path

import duckdb
import pandas as pd
import polars as pl
import pyarrow as pa

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
pldf = pl.read_csv(CSV, try_parse_dates=True).rechunk()  # one contiguous chunk

readings: pa.Table = pldf.to_arrow()  # Polars -> Arrow
pm = readings.column("pm2_5").chunk(0)
print(pm.type, "| nulls:", pm.null_count, "| buffers:", len(pm.buffers()))
validity, values = pm.buffers()
print(f"validity bitmap {validity.size:>9,} bytes  values {values.size:>9,} bytes")

back = pl.from_arrow(readings)  # Arrow -> Polars
same = back["pm2_5"].to_arrow().buffers()[1].address == values.address
print("Polars <- Arrow reuses the buffer:", same)

pdf = readings.to_pandas(types_mapper=pd.ArrowDtype)  # Arrow-backed pandas
print(pdf["city"].dtype, "|", pdf["pm2_5"].dtype)

# DuckDB scans the Arrow table in place, no copy
top = duckdb.sql("""
    SELECT city, round(avg(pm2_5), 1) AS pm25
    FROM readings GROUP BY city ORDER BY pm25 DESC LIMIT 2
""")
print(top.pl())
