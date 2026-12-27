"""Summarize the same city and period from every available data source."""

from datetime import date

from pulse.sources import DataSource, LegacyCSVSource, OpenMeteoFileSource


def summarize(source: DataSource, city: str, start: date, end: date) -> str:
    """Works with ANY DataSource: it relies only on the fetch() contract."""
    frame = source.fetch(city, start, end)
    return (
        f"{type(source).__name__:<20} {len(frame):>5} rows  "
        f"temp {frame['temperature_2m'].mean():5.1f} °C  "
        f"PM2.5 {frame['pm2_5'].mean():5.1f} µg/m³  "
        f"({frame['pm2_5'].isna().sum()} missing)"
    )


def main() -> None:
    sources: list[DataSource] = [
        OpenMeteoFileSource("data/raw/openmeteo"),
        LegacyCSVSource("data/raw/legacy_readings.csv"),
    ]
    winter = (date(2025, 1, 1), date(2025, 2, 28))
    for city in ("Kathmandu", "Dharan"):
        print(f"{city}, {winter[0]} to {winter[1]}")
        for source in sources:
            print("  " + summarize(source, city, *winter))


if __name__ == "__main__":
    main()
