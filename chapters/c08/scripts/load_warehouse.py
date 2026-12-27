"""Load the Pulse sample year into the Postgres warehouse (safe to re-run)."""

import argparse
import time

import pandas as pd
from sqlalchemy import func, select

from pulse.config import get_settings
from pulse.db import make_engine, metadata, readings, upsert_cities, upsert_readings


def main() -> None:
    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=settings.database_url, help="SQLAlchemy URL")
    args = parser.parse_args()

    engine = make_engine(args.url)
    metadata.create_all(engine)
    raw = settings.data_dir / "raw"
    stations = pd.read_excel(raw / "stations.xlsx", sheet_name="stations")
    hourly = pd.read_csv(
        settings.data_dir / "pulse_hourly_2025.csv", parse_dates=["time"]
    )

    start = time.perf_counter()
    n_cities = upsert_cities(engine, stations.rename(columns={"city": "name"}))
    n_readings = upsert_readings(engine, hourly)
    elapsed = time.perf_counter() - start
    print(
        f"cities written: {n_cities}, readings written: {n_readings} ({elapsed:.1f}s)"
    )

    summary = (
        select(
            readings.c.city,
            func.count().label("hours"),
            func.count(readings.c.pm2_5).label("pm25_hours"),
            func.max(readings.c.updated_at).label("last_write"),
        )
        .group_by(readings.c.city)
        .order_by(readings.c.city)
    )
    with engine.connect() as conn:
        report = pd.DataFrame(conn.execute(summary).mappings().all())
    print(report.assign(last_write=report.last_write.dt.strftime("%H:%M:%S")))
    engine.dispose()  # close pooled connections before exiting


if __name__ == "__main__":
    main()
