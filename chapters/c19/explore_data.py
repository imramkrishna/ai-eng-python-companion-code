import pandas as pd

from pulse.report_data import prepare_report_data

pd.set_option("display.width", 88)
pd.set_option("display.precision", 1)

hourly = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
data = prepare_report_data(hourly, "2025-03")
cols = ["city", "pm25_mean", "worst_date", "unhealthy_days", "coverage_pct"]
print(data.summary[cols + ["change_pct"]].to_string(index=False))
print(data.categories.iloc[:, 1:5].to_string())
print(*data.highlights, sep="\n")
