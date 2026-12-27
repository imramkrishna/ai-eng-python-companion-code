#hide
import pandas as pd
pd.set_option("display.width", 88)
from prep import *
hourly = prepare(pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"]))
#---
from timeit import timeit
#---
def daily_range(g: pd.DataFrame) -> float:
    return g["pm2_5"].max() - g["pm2_5"].min()
#---
by_day = hourly.groupby(["city", "date"])
slow = by_day.apply(daily_range)
fast = by_day["pm2_5"].max() - by_day["pm2_5"].min()
slow.equals(fast)
#---
round(timeit(lambda: by_day.apply(daily_range), number=3) / 3, 3)
#---
round(timeit(lambda: by_day["pm2_5"].max() - by_day["pm2_5"].min(), number=3) / 3, 4)
