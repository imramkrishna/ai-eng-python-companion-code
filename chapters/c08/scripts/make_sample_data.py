"""Generate the Pulse sample dataset used throughout the book.

The data is synthetic but shaped exactly like Open-Meteo's weather and
air-quality responses for five Nepali cities, so every example in the book
is reproducible offline. Run:  uv run python scripts/make_sample_data.py
"""

from __future__ import annotations

import argparse
import json
import math
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

CITIES = {
    # city: (latitude, longitude, elevation_m, province, district)
    "Kathmandu": (27.7172, 85.3240, 1400, "Bagmati", "Kathmandu"),
    "Pokhara": (28.2096, 83.9856, 822, "Gandaki", "Kaski"),
    "Biratnagar": (26.4525, 87.2718, 72, "Koshi", "Morang"),
    "Bharatpur": (27.6833, 84.4333, 208, "Bagmati", "Chitwan"),
    "Dharan": (26.8125, 87.2836, 349, "Koshi", "Sunsari"),
}
# annual mean temperature (C), annual rainfall (mm), winter PM2.5 level
CLIMATE = {
    "Kathmandu": (18.5, 1450, 85),
    "Pokhara": (20.5, 3900, 48),
    "Biratnagar": (25.5, 1900, 110),
    "Bharatpur": (24.5, 2000, 100),
    "Dharan": (24.0, 2300, 70),
}
MONSOON_SHARE = np.array(  # share of annual rain falling in each month
    [0.01, 0.015, 0.02, 0.035, 0.07, 0.16, 0.24, 0.22, 0.14, 0.05, 0.007, 0.003]
)


def city_rng(city: str, year: int) -> np.random.Generator:
    return np.random.default_rng(zlib.crc32(f"{city}-{year}".encode()))


def simulate_city(city: str, year: int) -> pd.DataFrame:
    rng = city_rng(city, year)
    mean_t, rain_mm, winter_pm = CLIMATE[city]
    time = pd.date_range(f"{year}-01-01", f"{year}-12-31 23:00", freq="h")
    n = len(time)
    doy = time.dayofyear.to_numpy()
    hour = time.hour.to_numpy()
    month = time.month.to_numpy()
    monsoon = np.isin(month, [6, 7, 8, 9])

    season = -np.cos(2 * np.pi * (doy - 15) / 365.25)
    diurnal = np.cos(2 * np.pi * (hour - 14) / 24)
    d_amp = np.where(monsoon, 2.6, 5.2)
    noise = np.zeros(n)
    eps = rng.normal(0, 0.45, n)
    for i in range(1, n):
        noise[i] = 0.92 * noise[i - 1] + eps[i]
    temp = mean_t + 7.0 * season + d_amp * diurnal + noise

    # rain: Bernoulli occurrence x gamma amount, scaled to the monthly budget
    p_rain = MONSOON_SHARE[month - 1] * 2.4 * (1 + 0.6 * (hour >= 15))
    wet = rng.random(n) < np.clip(p_rain, 0, 0.9)
    amount = rng.gamma(0.8, 2.5, n) * wet
    for m in range(1, 13):
        mask = month == m
        total = amount[mask].sum()
        if total > 0:
            amount[mask] *= rain_mm * MONSOON_SHARE[m - 1] / total
    precip = np.round(amount, 1)

    rh = 62 + 22 * (season + 0.4 * monsoon) - 12 * diurnal + rng.normal(0, 4, n)
    rh = np.clip(rh + 8 * (precip > 0), 12, 100)
    wind = np.clip(
        5 + 3 * diurnal + 2 * np.isin(month, [3, 4]) + rng.gamma(2, 1, n), 0, 45
    )

    dry = np.clip(np.cos(2 * np.pi * (doy - 20) / 365.25), 0, None)
    level = 12 + (winter_pm - 12) * dry**1.3
    peaks = (
        1
        + 0.35 * np.exp(-((hour - 9) ** 2) / 4)
        + 0.3 * np.exp(-((hour - 20) ** 2) / 6)
    )
    mixing = 1 - 0.25 * np.exp(-((hour - 15) ** 2) / 8)
    washout = np.where(precip > 0, 0.55, 1.0)
    pm25 = level * peaks * mixing * washout * rng.lognormal(0, 0.22, n)
    pm10 = pm25 * rng.uniform(1.55, 2.05, n)

    df = pd.DataFrame(
        {
            "time": time,
            "temperature_2m": np.round(temp, 1),
            "relative_humidity_2m": np.round(rh).astype(int),
            "precipitation": precip,
            "wind_speed_10m": np.round(wind, 1),
            "pm2_5": np.round(pm25, 1),
            "pm10": np.round(pm10, 1),
        }
    )
    # sensor outages on the air-quality station: 3-48 hour gaps, ~2% of hours
    for _ in range(rng.integers(5, 9)):
        start = rng.integers(0, n - 48)
        df.loc[start : start + rng.integers(3, 48), ["pm2_5", "pm10"]] = np.nan
    # scattered weather dropouts
    drop = rng.random(n) < 0.004
    df.loc[drop, "temperature_2m"] = np.nan
    return df


def to_openmeteo(city: str, df: pd.DataFrame, kind: str) -> dict:
    lat, lon, elev, *_ = CITIES[city]
    cols = (
        ["temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m"]
        if kind == "weather"
        else ["pm2_5", "pm10"]
    )
    units = {
        "temperature_2m": "°C",
        "relative_humidity_2m": "%",
        "precipitation": "mm",
        "wind_speed_10m": "km/h",
        "pm2_5": "μg/m³",
        "pm10": "μg/m³",
    }
    hourly = {"time": df["time"].dt.strftime("%Y-%m-%dT%H:%M").tolist()}
    for c in cols:
        hourly[c] = [
            None if (isinstance(v, float) and math.isnan(v)) else v
            for v in df[c].tolist()
        ]
    return {
        "latitude": lat,
        "longitude": lon,
        "generationtime_ms": 0.41,
        "utc_offset_seconds": 20700,
        "timezone": "Asia/Kathmandu",
        "timezone_abbreviation": "GMT+5:45",
        "elevation": float(elev),
        "hourly_units": {"time": "iso8601", **{c: units[c] for c in cols}},
        "hourly": hourly,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data")
    ap.add_argument("--years", nargs="+", type=int, default=[2025])
    args = ap.parse_args()
    out = Path(args.out)
    raw = out / "raw" / "openmeteo"
    raw.mkdir(parents=True, exist_ok=True)

    frames = []
    for year in args.years:
        for city in CITIES:
            df = simulate_city(city, year)
            slug = city.lower()
            for kind in ("weather", "air"):
                payload = to_openmeteo(city, df, kind)
                path = raw / f"{kind}_{slug}_{year}.json"
                path.write_text(json.dumps(payload))
            frames.append(df.assign(city=city))

    tidy = pd.concat(frames, ignore_index=True)
    tidy = tidy[
        ["time", "city"] + [c for c in tidy.columns if c not in ("time", "city")]
    ]
    years = (
        f"{min(args.years)}"
        if len(args.years) == 1
        else f"{min(args.years)}_{max(args.years)}"
    )
    tidy.to_csv(out / f"pulse_hourly_{years}.csv", index=False)

    stations = pd.DataFrame(
        [
            {
                "city": c,
                "province": v[3],
                "district": v[4],
                "latitude": v[0],
                "longitude": v[1],
                "elevation_m": v[2],
            }
            for c, v in CITIES.items()
        ]
    )
    stations.to_excel(out / "raw" / "stations.xlsx", sheet_name="stations", index=False)

    # a messy export from a "legacy" logger, used in the cleaning chapters
    rng = np.random.default_rng(7)
    legacy = tidy[tidy["city"].isin(["Kathmandu", "Dharan"])].sample(
        400, random_state=7
    )
    legacy = legacy.sort_values("time")
    messy = pd.DataFrame(
        {
            "City Name": legacy["city"]
            .str.upper()
            .where(rng.random(400) < 0.3, legacy["city"]),
            "Timestamp": legacy["time"].dt.strftime("%d/%m/%Y %H:%M"),
            "Temp (C)": legacy["temperature_2m"].where(rng.random(400) > 0.02, -999),
            "PM2.5": legacy["pm2_5"]
            .astype(object)
            .where(rng.random(400) > 0.03, "ERR"),
            "Wind": legacy["wind_speed_10m"].map(lambda v: f"{v} km/h"),
        }
    )
    messy = pd.concat([messy, messy.sample(12, random_state=3)]).reset_index(drop=True)
    messy.to_csv(out / "raw" / "legacy_readings.csv", index=False)

    (out / "raw" / "field_notes.txt").write_text(
        "2025-01-09 KTM: thick haze over the valley, visibility under 1 km at 9am\n"
        "2025-01-17 BRT: brick kilns active east of the city, strong smell of smoke\n"
        "2025-03-02 PKR: clear skies, Machhapuchhre visible all morning\n"
        "2025-03-28 KTM: forest fire smoke from the south, sensor reading very high\n"
        "2025-06-14 DHN: first heavy monsoon rain, street flooding near the clock tower\n"
        "2025-07-22 PKR: 140 mm in 24 hours, landslide warnings on the highway\n"
        "2025-10-05 BHR: festival traffic, evening congestion on the main road\n"
        "2025-12-11 KTM: winter inversion, morning smog lifted by noon\n",
        encoding="utf-8",
    )
    print(f"wrote {len(tidy):,} hourly rows for {len(CITIES)} cities to {out}/")


if __name__ == "__main__":
    main()
