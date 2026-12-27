from pathlib import Path

import pandas as pd

from pulse.perf import bench

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
FLOATS = ["temperature_2m", "precipitation", "wind_speed_10m", "pm2_5", "pm10"]
DTYPES = {"city": "category", "relative_humidity_2m": "uint8"} | dict.fromkeys(
    FLOATS, "float32"
)
variants = {
    "C engine, defaults": dict(),
    "C engine, dtype=": dict(dtype=DTYPES),
    "pyarrow engine, dtype=": dict(dtype=DTYPES, engine="pyarrow"),
    "pyarrow backend": dict(engine="pyarrow", dtype_backend="pyarrow"),
}
for label, kwargs in variants.items():
    result = bench(
        lambda kw=kwargs: pd.read_csv(CSV, parse_dates=["time"], **kw),
        label=label, repeat=5,
    )
    mb = pd.read_csv(CSV, parse_dates=["time"], **kwargs).memory_usage(deep=True)
    print(f"{result}  {mb.sum() / 1e6:5.1f} MB")
