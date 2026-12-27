import textwrap

import numpy as np
import pandas as pd
from scipy.stats import skew
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import (
    MinMaxScaler,
    OneHotEncoder,
    OrdinalEncoder,
    RobustScaler,
    StandardScaler,
)

from pulse.clean import default_pipeline
from pulse.features import SEASONS, add_calendar_features

pd.set_option("display.width", 88)
raw = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
df = add_calendar_features(default_pipeline().run(raw)).dropna(subset=["pm2_5"])

print(f"skew pm2_5={skew(df['pm2_5']):.2f}  log1p={skew(np.log1p(df['pm2_5'])):.2f}")

x = df[["pm2_5"]]
for scaler in (StandardScaler(), MinMaxScaler(), RobustScaler()):
    z = scaler.fit_transform(x).ravel()
    print(
        f"{type(scaler).__name__:15} median={np.median(z):6.2f} "
        f"p99={np.percentile(z, 99):6.2f} max={z.max():6.2f}"
    )

# Time-ordered split: fit on Jan-Sep, apply to Oct-Dec.
train = df[df["time"] < "2025-10-01"]
test = df[df["time"] >= "2025-10-01"]

pre = ColumnTransformer(
    [
        ("num", StandardScaler(), ["temperature_2m", "wind_speed_10m"]),
        ("city", OneHotEncoder(handle_unknown="ignore"), ["city"]),
        ("season", OrdinalEncoder(categories=[SEASONS]), ["season"]),
    ],
    sparse_threshold=0.0,
    verbose_feature_names_out=False,
)
X_train = pre.fit_transform(train)  # learns means, stds, city list
X_test = pre.transform(test)  # reuses them; never refit on test
print(X_train.shape, X_test.shape)
print(textwrap.fill(", ".join(pre.get_feature_names_out()), width=80))

scaler = pre.named_transformers_["num"]
leaky = StandardScaler().fit(df[["temperature_2m", "wind_speed_10m"]])
print(
    "train-only mean:", scaler.mean_.round(2), "| all-data mean:", leaky.mean_.round(2)
)
