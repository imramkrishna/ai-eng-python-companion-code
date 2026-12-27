from pathlib import Path

import polars as pl

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
pl.Config.set_tbl_width_chars(88)

# Eager: runs each step immediately, like pandas
df = pl.read_csv(CSV, try_parse_dates=True)
print(df.schema)

winter = (
    df.filter(pl.col("time").dt.month().is_in([12, 1, 2]))
    .group_by("city")
    .agg(
        pm25_mean=pl.col("pm2_5").mean(),
        pm25_p95=pl.col("pm2_5").quantile(0.95),
        bad_hours=(pl.col("pm2_5") > 55.4).sum(),
    )
    .sort("pm25_mean", descending=True)
)
print(winter)

# Lazy: build a plan, let the optimizer rewrite it, then run it
plan = (
    pl.scan_csv(CSV, try_parse_dates=True)
    .with_columns(year=pl.col("time").dt.year())
    .filter(pl.col("city") == "Kathmandu")
    .group_by("year")
    .agg(pl.col("pm2_5").mean().round(1).alias("pm25_mean"))
    .sort("year")
)
print(plan.explain())
print(plan.collect().head(3))
