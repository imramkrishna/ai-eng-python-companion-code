import pandas as pd
from pulse.clean import default_pipeline
from pulse.features import add_calendar_features, daily_summary

pd.set_option("display.width", 88)
pd.set_option("display.max_columns", 10)
raw = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
pipe = default_pipeline()
clean = pipe.run(raw)
print(pipe.report_frame())
print(clean.isna().sum().to_dict())
feat = add_calendar_features(clean)
print(feat[["time", "city", "month", "hour", "dayofweek", "season"]].sample(4, random_state=1))
daily = daily_summary(clean)
print(daily.shape)
print(daily.head(3))
print(daily["aqi_category"].value_counts(dropna=False))
