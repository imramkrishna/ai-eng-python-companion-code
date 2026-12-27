import numpy as np, pandas as pd, warnings
warnings.simplefilter("always")
pd.set_option("display.width", 88)
import pandera.pandas as pa
print(pa.__name__)
df = pd.read_csv("../data/pulse_hourly_2025.csv", parse_dates=["time"])
df["relative_humidity_2m"] = df["relative_humidity_2m"].astype("float64")
schema = pa.DataFrameSchema(
    {
        "time": pa.Column("datetime64[us]"),
        "city": pa.Column(str, pa.Check.isin(["Kathmandu","Pokhara","Biratnagar","Bharatpur","Dharan"])),
        "pm2_5": pa.Column(float, pa.Check.in_range(0, 1000), nullable=True, required=False),
        "temperature_2m": pa.Column(float, pa.Check.in_range(-40, 50), nullable=True, required=False),
    },
    unique=["city", "time"],
)
print(schema.validate(df).shape)
bad = df.head(5).copy()
bad.loc[1, "pm2_5"] = -3.0
bad.loc[2, "city"] = "KATHMANDU"
bad = pd.concat([bad, bad.head(1)], ignore_index=True)
try:
    schema.validate(bad, lazy=True)
except pa.errors.SchemaErrors as e:
    print(e.failure_cases[["column", "check", "failure_case", "index"]])
# DateTime type
for dt in [pa.DateTime, "datetime64[ns]", pa.Timestamp]:
    try:
        pa.DataFrameSchema({"time": pa.Column(dt)}).validate(df[["time"]])
        print(dt, "ok")
    except Exception as e:
        print(dt, "fail", str(e)[:100])
