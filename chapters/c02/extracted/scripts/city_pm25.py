import csv
from pathlib import Path

CSV_PATH = Path("data/pulse_hourly_2025.csv")

with CSV_PATH.open(newline="") as f:
    rows = list(csv.DictReader(f))

cities = sorted({row["city"] for row in rows})  # set comprehension: unique names

# One pass over the rows to group values: clearer as a loop than a comprehension
pm25_by_city: dict[str, list[float]] = {}
for row in rows:
    if row["pm2_5"]:  # empty string means the sensor was offline
        pm25_by_city.setdefault(row["city"], []).append(float(row["pm2_5"]))

mean_pm25 = {city: sum(vals) / len(vals) for city, vals in pm25_by_city.items()}
hours_over = {city: sum(v > 55.4 for v in vals) for city, vals in pm25_by_city.items()}

print(f"{len(rows):,} rows; cities: {', '.join(cities)}")
for city in cities:
    print(
        f"{city:<11} mean PM2.5 {mean_pm25[city]:5.1f} µg/m³"
        f"   hours over 55.4: {hours_over[city]:>5,}"
    )
