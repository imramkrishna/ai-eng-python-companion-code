from pydantic import ValidationError

from pulse.models import Reading

row = {"time": "2025-01-05 00:00", "city": "KATHMANDU ", "pm2_5": "79.2", "pm10": ""}
reading = Reading.model_validate(row)
print(reading.model_dump(include={"city", "pm2_5", "pm10"}))
print(reading.model_dump_json(exclude_none=True))

bad = {
    "time": "05/01/2025 00:00",
    "city": "Lalitpur",
    "relative_humidity_2m": 140,
    "wind_speed_10m": "5.2 km/h",
}
try:
    Reading.model_validate(bad)
except ValidationError as exc:
    print(f"{exc.error_count()} errors:")
    for err in exc.errors():
        print(f"  {err['loc'][0]}: {err['msg']}")

try:
    Reading(time="2025-01-05T00:00", city="Dharan", pm2_5=120.0, pm10=80.0)
except ValidationError as exc:
    print(exc.errors()[0]["msg"])
