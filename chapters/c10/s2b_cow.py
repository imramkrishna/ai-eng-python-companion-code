#hide
import pandas as pd
import numpy as np
pd.set_option("display.width", 88)
df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
#---
winter = df[df["time"].dt.month.isin([12, 1, 2])]
winter["pm2_5"] = winter["pm2_5"].clip(upper=150)
df["pm2_5"].max(), winter["pm2_5"].max()
#---
trial = df.copy()
is_pokhara = trial["city"] == "Pokhara"
trial[is_pokhara]["pm2_5"] = trial[is_pokhara]["pm2_5"].clip(upper=100)
#---
trial.loc[is_pokhara, "pm2_5"].max()
#---
trial.loc[is_pokhara, "pm2_5"] = trial.loc[is_pokhara, "pm2_5"].clip(upper=100)
trial.loc[is_pokhara, "pm2_5"].max()
#---
import numpy as np
renamed = df.rename(columns={"pm2_5": "pm25"})
np.shares_memory(renamed["pm25"].to_numpy(), df["pm2_5"].to_numpy())
#---
renamed.loc[0, "pm25"] = -1.0
np.shares_memory(renamed["pm25"].to_numpy(), df["pm2_5"].to_numpy())
#---
df["pm10"].to_numpy().flags.writeable
