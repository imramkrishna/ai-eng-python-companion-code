"""STAND-IN for Chapter 17's pulse.etl (same public names)."""

import time
import uuid
from datetime import date, datetime, timezone

import pandas as pd
from sqlalchemy import create_engine, text

from pulse.config import get_settings

DDL = """
CREATE TABLE IF NOT EXISTS readings (city text, time timestamp, temperature_2m float,
  pm2_5 float, PRIMARY KEY (city, time));
CREATE TABLE IF NOT EXISTS daily_city_stats (city text, date date, temp_mean float,
  temp_min float, temp_max float, rain_mm float, pm25_mean float, pm25_max float,
  aqi_category text, PRIMARY KEY (city, date));
CREATE TABLE IF NOT EXISTS pipeline_runs (run_id text PRIMARY KEY, run_date date,
  status text, started_at timestamptz, finished_at timestamptz, rows_loaded int,
  duration_s float, error text);
"""
_df = None


def run_pipeline(run_date: date) -> dict:
    global _df
    s = get_settings()
    eng = create_engine(s.database_url)
    run_id = uuid.uuid4().hex[:12]
    t0 = time.perf_counter()
    started = datetime.now(timezone.utc)
    with eng.begin() as c:
        for stmt in DDL.split(";"):
            if stmt.strip():
                c.execute(text(stmt))
        c.execute(
            text(
                "INSERT INTO pipeline_runs VALUES (:r,:d,'running',:s,NULL,NULL,NULL,NULL)"
            ),
            dict(r=run_id, d=run_date, s=started),
        )
    try:
        if _df is None:
            _df = pd.read_csv(
                s.data_dir / "pulse_hourly_2025.csv", parse_dates=["time"]
            )
        day = _df[_df.time.dt.date == run_date]
        if day.empty:
            raise ValueError(f"no source data for {run_date}")
        g = day.groupby("city")
        daily = pd.DataFrame(
            {
                "temp_mean": g.temperature_2m.mean(),
                "temp_min": g.temperature_2m.min(),
                "temp_max": g.temperature_2m.max(),
                "rain_mm": g.precipitation.sum(),
                "pm25_mean": g.pm2_5.mean(),
                "pm25_max": g.pm2_5.max(),
            }
        ).reset_index()
        with eng.begin() as c:
            for r in (
                day[["city", "time", "temperature_2m", "pm2_5"]]
                .astype(object)
                .where(day[["city", "time", "temperature_2m", "pm2_5"]].notna(), None)
                .to_dict("records")
            ):
                c.execute(
                    text(
                        "INSERT INTO readings VALUES (:city,:time,:temperature_2m,:pm2_5) ON CONFLICT (city,time) DO UPDATE SET temperature_2m=excluded.temperature_2m, pm2_5=excluded.pm2_5"
                    ),
                    r,
                )
            for r in daily.astype(object).where(daily.notna(), None).to_dict("records"):
                c.execute(
                    text(
                        "INSERT INTO daily_city_stats VALUES (:city,:d,:temp_mean,:temp_min,:temp_max,:rain_mm,:pm25_mean,:pm25_max,NULL) ON CONFLICT (city,date) DO UPDATE SET temp_mean=excluded.temp_mean"
                    ),
                    {**r, "d": run_date},
                )
        rows = len(day)
        status, err = "success", None
    except Exception as e:
        rows, status, err = 0, "failed", repr(e)
    dur = time.perf_counter() - t0
    with eng.begin() as c:
        c.execute(
            text(
                "UPDATE pipeline_runs SET status=:st, finished_at=now(), rows_loaded=:n, duration_s=:d, error=:e WHERE run_id=:r"
            ),
            dict(st=status, n=rows, d=dur, e=err, r=run_id),
        )
    if status == "failed":
        raise RuntimeError(err)
    return {
        "run_id": run_id,
        "status": status,
        "rows_loaded": rows,
        "duration_s": round(dur, 2),
    }
