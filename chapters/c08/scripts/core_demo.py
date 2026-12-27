"""Create the Pulse schema in Postgres, then insert and query with SQLAlchemy Core."""

import pandas as pd
from sqlalchemy import func, insert, select

from pulse.db import cities, make_engine, metadata, readings, to_records

engine = make_engine("postgresql+psycopg://postgres:postgres@localhost:5432/c08")
metadata.create_all(engine)  # CREATE TABLE for each table that does not exist yet

stations = pd.read_excel("data/raw/stations.xlsx", sheet_name="stations")
stations = stations.rename(columns={"city": "name"})  # match the column name
hourly = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
jan_ktm = hourly[(hourly.city == "Kathmandu") & (hourly.time.dt.month == 1)]

with engine.begin() as conn:
    conn.execute(insert(cities), to_records(stations))
    result = conn.execute(insert(readings), to_records(jan_ktm))
    print("inserted readings:", result.rowcount)

pm25_mean = func.avg(readings.c.pm2_5)
day = func.date(readings.c.time).label("day")
worst_days = (
    select(readings.c.city, cities.c.province, day, pm25_mean.label("pm25"))
    .join(cities, cities.c.name == readings.c.city)
    .where(readings.c.pm2_5.is_not(None))
    .group_by(readings.c.city, cities.c.province, day)
    .order_by(pm25_mean.desc())
    .limit(3)
)
with engine.connect() as conn:
    for row in conn.execute(worst_days):
        print(f"{row.day}  {row.city} ({row.province})  PM2.5 {row.pm25:.1f}")
