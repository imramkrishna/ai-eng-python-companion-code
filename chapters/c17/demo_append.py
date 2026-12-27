"""Why appends are not idempotent: load the same day twice."""

from datetime import date

import pandas as pd
from sqlalchemy import text

from pulse.config import get_settings
from pulse.db import make_engine
from pulse.sources import OpenMeteoFileSource

settings = get_settings()
engine = make_engine(settings.database_url)
source = OpenMeteoFileSource(settings.data_dir / "raw" / "openmeteo")
day = source.fetch("Kathmandu", date(2025, 7, 15), date(2025, 7, 15))

for attempt in (1, 2):  # the "retry" after a timeout that actually succeeded
    day.to_sql("naive_readings", engine, if_exists="append", index=False)

with engine.connect() as conn:
    rows, rain = conn.execute(
        text("SELECT count(*), sum(precipitation) FROM naive_readings")
    ).one()
print(f"rows={rows} rain_mm={rain:.1f} (true rain: {day['precipitation'].sum():.1f})")
