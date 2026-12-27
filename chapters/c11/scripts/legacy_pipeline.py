import pandas as pd

from pulse.clean import default_pipeline

pd.set_option("display.width", 88)

raw = pd.read_csv("data/raw/legacy_readings.csv")
# Structure only: names, city spelling, date format. Values stay messy.
shaped = raw.rename(
    columns={
        "City Name": "city",
        "Timestamp": "time",
        "Temp (C)": "temperature_2m",
        "PM2.5": "pm2_5",
        "Wind": "wind_speed_10m",
    }
).assign(
    city=lambda d: d["city"].str.title(),
    time=lambda d: pd.to_datetime(d["time"], format="%d/%m/%Y %H:%M"),
)
pipe = default_pipeline()
clean = pipe.run(shaped)
print(pipe.report_frame())
print(clean.dtypes.to_string())
