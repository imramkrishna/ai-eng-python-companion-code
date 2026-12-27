"""Load the Pulse sample data into a small warehouse for the analyst agent."""

import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

DB_URL = os.environ.get(
    "PULSE_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/c32"
)
DATA = Path("data")

DDL = """
DROP TABLE IF EXISTS readings, daily_city_stats, cities, staff_contacts;
CREATE TABLE cities (
    name text PRIMARY KEY, province text, district text,
    latitude double precision, longitude double precision, elevation_m integer
);
CREATE TABLE readings (
    city text REFERENCES cities(name), time timestamp,
    temperature_2m real, relative_humidity_2m real, precipitation real,
    wind_speed_10m real, pm2_5 real, pm10 real,
    PRIMARY KEY (city, time)
);
CREATE TABLE staff_contacts (name text, phone text, home_address text);
INSERT INTO staff_contacts VALUES ('Asha Gurung', '+977-98000000', 'Lalitpur');
"""

DAILY = """
CREATE TABLE daily_city_stats AS
SELECT city, time::date AS date,
       round(avg(temperature_2m)::numeric, 1) AS temp_mean,
       min(temperature_2m) AS temp_min, max(temperature_2m) AS temp_max,
       round(sum(precipitation)::numeric, 1) AS rain_mm,
       round(avg(pm2_5)::numeric, 1) AS pm25_mean, max(pm2_5) AS pm25_max
FROM readings GROUP BY city, time::date;
ALTER TABLE daily_city_stats ADD PRIMARY KEY (city, date);
ALTER TABLE daily_city_stats ADD COLUMN aqi_category text;
UPDATE daily_city_stats SET aqi_category = CASE
    WHEN pm25_mean IS NULL THEN NULL
    WHEN pm25_mean <= 9.0 THEN 'Good'
    WHEN pm25_mean <= 35.4 THEN 'Moderate'
    WHEN pm25_mean <= 55.4 THEN 'Unhealthy for Sensitive Groups'
    WHEN pm25_mean <= 125.4 THEN 'Unhealthy'
    WHEN pm25_mean <= 225.4 THEN 'Very Unhealthy'
    ELSE 'Hazardous' END;
"""

READER = """
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'pulse_reader') THEN
    CREATE ROLE pulse_reader LOGIN PASSWORD 'reader';
  END IF;
END $$;
GRANT USAGE ON SCHEMA public TO pulse_reader;
GRANT SELECT ON cities, readings, daily_city_stats TO pulse_reader;
"""


def main() -> None:
    engine = create_engine(DB_URL)
    stations = pd.read_excel(DATA / "raw" / "stations.xlsx", sheet_name="stations")
    stations = stations.rename(columns={"city": "name"})
    hourly = pd.read_csv(DATA / "pulse_hourly_2025.csv", parse_dates=["time"])
    with engine.begin() as conn:
        conn.execute(text(DDL))
    stations.to_sql("cities", engine, if_exists="append", index=False)
    hourly.to_sql("readings", engine, if_exists="append", index=False, chunksize=5000)
    with engine.begin() as conn:
        conn.execute(text(DAILY))
        conn.execute(text(READER))
        n = conn.execute(text("SELECT count(*) FROM daily_city_stats")).scalar_one()
    print(f"readings: {len(hourly):,} rows, daily_city_stats: {n:,} rows")


if __name__ == "__main__":
    main()
