"""Checkpoint: the file source must reproduce the published tidy CSV exactly."""

from datetime import date

import pandas as pd

from pulse.models import CITIES
from pulse.sources import TIDY_DTYPES, LegacyCSVSource, OpenMeteoFileSource

source = OpenMeteoFileSource("data/raw/openmeteo")
names = [city.name for city in CITIES.values()]
year = (date(2025, 1, 1), date(2025, 12, 31))

tidy = source.fetch_many(names, *year)

expected = pd.read_csv("data/pulse_hourly_2025.csv").astype(TIDY_DTYPES)
pd.testing.assert_frame_equal(tidy, expected)
print(f"OpenMeteoFileSource matches the tidy CSV: {tidy.shape}")
print(tidy.isna().sum()[["temperature_2m", "pm2_5", "pm10"]].to_dict())

legacy = LegacyCSVSource("data/raw/legacy_readings.csv")
old = legacy.fetch_many(["Kathmandu", "Dharan"], *year)
print(f"LegacyCSVSource: {len(old)} rows, {len(legacy.rejected)} rejected")
print(old.isna().sum()[["temperature_2m", "pm2_5", "wind_speed_10m"]].to_dict())
