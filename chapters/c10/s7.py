#hide
import pandas as pd
pd.set_option("display.width", 88)
from prep import *
hourly = prepare(pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"]))
#---
long = hourly.melt(
    id_vars=["time", "city"],
    value_vars=["temperature_2m", "pm2_5", "pm10"],
    var_name="variable",
    value_name="value",
)
long.shape
#---
long.groupby("variable")["value"].agg(["mean", "max"]).round(1)
#---
hourly.pivot(index="month", columns="city", values="pm2_5")
#---
monthly = hourly.pivot_table(
    index="month", columns="city", values="pm2_5", aggfunc="mean", margins=True
)
monthly.round(1).loc[[1, 2, 11, 12, "All"]]
#---
season_city = hourly.groupby(["season", "city"])["pm2_5"].mean().round(1)
season_city.head(3)
#---
wide = season_city.unstack("city")
wide
#---
wide.stack().equals(season_city)
#---
season_city.xs("Pokhara", level="city")
#---
daily = hourly.groupby(["city", "date"])["pm2_5"].mean()
daily_cat = pm25_categories(daily).rename("category")
pd.crosstab(daily_cat.index.get_level_values("city"), daily_cat, rownames=["city"], colnames=[None])
