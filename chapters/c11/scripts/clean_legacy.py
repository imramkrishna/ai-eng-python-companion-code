from pathlib import Path

import numpy as np
import pandas as pd

pd.set_option("display.width", 88)

RENAMES = {
    "City Name": "city",
    "Timestamp": "time",
    "Temp (C)": "temperature_2m",
    "PM2.5": "pm2_5",
    "Wind": "wind_speed_10m",
}


def clean_legacy(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path)
    df = raw.rename(columns=RENAMES)
    df["city"] = df["city"].str.strip().str.title()
    df["time"] = pd.to_datetime(df["time"], format="%d/%m/%Y %H:%M")
    df["temperature_2m"] = df["temperature_2m"].replace(-999, np.nan)
    df["pm2_5"] = pd.to_numeric(df["pm2_5"], errors="coerce")  # "ERR" -> NaN
    df["wind_speed_10m"] = (
        df["wind_speed_10m"].str.removesuffix(" km/h").astype("float64")
    )
    df = df.drop_duplicates(subset=["city", "time"], keep="last")
    return df.sort_values(["city", "time"]).reset_index(drop=True)


if __name__ == "__main__":
    raw = pd.read_csv("data/raw/legacy_readings.csv")
    print(raw.dtypes.to_string(), end="\n\n")
    print("exact duplicate rows:", raw.duplicated().sum())
    print(
        "-999 temps:",
        raw["Temp (C)"].eq(-999).sum(),
        "| ERR strings:",
        raw["PM2.5"].eq("ERR").sum(),
    )
    print(raw["City Name"].value_counts().to_dict(), end="\n\n")

    df = clean_legacy(Path("data/raw/legacy_readings.csv"))
    print(df.dtypes.to_string())
    print(df.shape, df.isna().sum().to_dict())
