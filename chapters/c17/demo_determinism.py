"""Does the answer depend on how we slice the batch? Count unfilled gaps."""

from datetime import date, timedelta

import pandas as pd

from pulse.config import get_settings
from pulse.etl import CONTEXT, extract, transform
from pulse.sources import OpenMeteoFileSource

settings = get_settings()
source = OpenMeteoFileSource(settings.data_dir / "raw" / "openmeteo")
cols = ["temperature_2m", "pm2_5"]


def gaps_left(pad: timedelta) -> pd.Series:
    """Run day by day with `pad` of context; count nulls left in 2025."""
    nulls = pd.Series(0, index=cols)
    for day in pd.date_range("2025-01-01", "2025-12-31").date:
        clean = transform(extract(source, settings.cities, day - pad, day + pad))
        nulls += clean.loc[clean["time"].dt.date == day, cols].isna().sum()
    return nulls


whole_year = transform(
    extract(source, settings.cities, date(2025, 1, 1), date(2025, 12, 31))
)
print("one batch    ", whole_year[cols].isna().sum().to_dict())
print("daily, no pad", gaps_left(timedelta(0)).to_dict())
print("daily, padded", gaps_left(CONTEXT).to_dict())
