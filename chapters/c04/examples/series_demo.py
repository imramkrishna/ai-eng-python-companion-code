import json
from datetime import datetime, timedelta
from pathlib import Path

from series import HourlySeries
from stopwatch import Stopwatch

path = Path("data/raw/openmeteo/air_kathmandu_2025.json")
with Stopwatch("parse"):
    pm25 = HourlySeries.from_openmeteo(json.loads(path.read_text()), "pm2_5")

print(pm25)
print(len(pm25), pm25[0], pm25[-1])

first = (datetime(2025, 11, 1) - pm25.start) // timedelta(hours=1)
november = pm25[first : first + 30 * 24]
print(november)
print(f"mean {november.mean():.1f} µg/m³, missing hours: {november.missing()}")
print("worst hour:", max(value for value in november if value is not None))
print(pm25[24:48] == pm25[24:48], pm25[24:48] == pm25[0:24])
