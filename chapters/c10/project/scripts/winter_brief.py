"""Print the air-quality brief the health office asked for."""

from pathlib import Path

import pandas as pd

from pulse.analysis import (
    attach_stations,
    load_hourly,
    monthly_pm25,
    province_season,
    worst_24h,
)

DATA = Path("data")


def main() -> None:
    pd.set_option("display.width", 88)
    hourly = load_hourly(DATA / "pulse_hourly_2025.csv")
    stations = pd.read_excel(DATA / "raw" / "stations.xlsx", sheet_name="stations")
    enriched = attach_stations(hourly, stations)

    print("Mean PM2.5 by province and season (µg/m³)")
    print(province_season(enriched), end="\n\n")
    print("Monthly mean PM2.5 by city (µg/m³), winter months")
    print(monthly_pm25(hourly).loc[[11, 12, 1, 2]], end="\n\n")
    print("Worst 24-hour window per city")
    print(worst_24h(hourly).to_string(index=False))


if __name__ == "__main__":
    main()
