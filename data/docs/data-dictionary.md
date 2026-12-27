# Pulse Data Dictionary

*Owner: Head of Data Platform · Covers the `pulse` warehouse tables `readings` and `daily_city_stats`*

This dictionary defines every column that analysts, the public API and Atlas rely on. If code and this document disagree, raise it in `#data-platform`. Do not silently follow either one.

## Conventions

- **Time zone:** all timestamps are local **Asia/Kathmandu (NPT, UTC+05:45, no daylight saving)**, stored *naive* (without an offset), for example `2025-01-01 00:00:00`. UTC is never stored in these tables.
- **Cities:** exactly five values, in title case: `Kathmandu`, `Pokhara`, `Biratnagar`, `Bharatpur`, `Dharan`.
- **Missing values** are SQL `NULL` (`NaN` in pandas). They are **never** zero-filled and never replaced by sentinel values such as `-999`.

## Hourly tidy table: `readings`

One row per city per hour. Primary key: **(`city`, `time`)**. A full year has 8,760 rows per city. The 2025 table has **43,800 rows**. The same schema is exported as `pulse_hourly_<year>.csv`.

| Column | Type | Unit | Description | Source |
|---|---|---|---|---|
| `time` | timestamp (naive, NPT) | none | Start of the hour, local time | Pipeline |
| `city` | text | none | One of the five cities | Pipeline |
| `temperature_2m` | float, 1 decimal | °C | Air temperature 2 m above ground | Open-Meteo Forecast API (Archive API for backfills) |
| `relative_humidity_2m` | integer | % | Relative humidity at 2 m, 0–100 | Open-Meteo |
| `precipitation` | float, 1 decimal | mm | Total precipitation over the preceding hour | Open-Meteo |
| `wind_speed_10m` | float, 1 decimal | km/h | Wind speed 10 m above ground | Open-Meteo |
| `pm2_5` | float, 1 decimal | µg/m³ | Hourly mean fine-particle concentration | Pulse station network |
| `pm10` | float, 1 decimal | µg/m³ | Hourly mean coarse-particle concentration | Pulse station network |

**Sources.** Weather comes from the Open-Meteo API with `timezone=Asia/Kathmandu`. PM2.5 and PM10 come from Pulse's own station network, with one optical particle monitor per city (station IDs **KTM-01, PKR-01, BRT-01, BHR-01, DHN-01**). The station gateway publishes readings in the same JSON shape as the Open-Meteo Air Quality API (`hourly=pm2_5,pm10`), so a single parser reads both. Raw files are kept unchanged in the raw zone as `weather_<city>_<year>.json` and `air_<city>_<year>.json`.

### Null semantics

- `temperature_2m` null: an upstream dropout for that hour. In 2025 there are **185** null temperatures.
- `pm2_5` and `pm10` null: no valid measurement, usually a **station outage**, typically lasting 3–48 hours. Both columns come from the same instrument, so they are always null together. In 2025 there are **706** null `pm2_5` values (and the same number of null `pm10` values).
- `precipitation = 0.0` means *no rain*. It does not mean missing.
- A value that fails range validation is moved to the quarantine table and stored as null. Valid ranges: temperature −30 to 50 °C; `pm2_5` 0 to 1,000 µg/m³.
- In analysis, the cleaning pipeline may linearly interpolate gaps of **at most 3 consecutive hours**. Longer gaps must stay null.

## Daily table: `daily_city_stats`

One row per city per local calendar day. Primary key: **(`city`, `date`)**. 2025 has 1,825 rows (5 cities × 365 days). The table is written by the daily close at 01:15 NPT and refreshed by every backfill.

| Column | Type | Unit | Definition |
|---|---|---|---|
| `city` | text | none | One of the five cities |
| `date` | date | none | Local NPT calendar date; covers hourly rows from 00:00 to 23:00 |
| `temp_mean` | float, 1 decimal | °C | Mean of hourly `temperature_2m` |
| `temp_min` | float, 1 decimal | °C | Minimum hourly `temperature_2m` |
| `temp_max` | float, 1 decimal | °C | Maximum hourly `temperature_2m` |
| `rain_mm` | float, 1 decimal | mm | Sum of hourly `precipitation` |
| `pm25_mean` | float, 1 decimal | µg/m³ | Mean of hourly `pm2_5`, rounded half up to 1 decimal |
| `pm25_max` | float, 1 decimal | µg/m³ | Highest hourly `pm2_5` of the day |
| `aqi_category` | text | none | Category of `pm25_mean`, one of the six labels in the AQI Guide (Good … Hazardous) |

**Completeness rule:** `pm25_mean`, `pm25_max` and `aqi_category` are null when fewer than **18 of 24** hourly `pm2_5` values are present. The temperature columns follow the same 18-hour rule. `aqi_category` is never computed from `pm25_max`.

## Season definitions

The `season` feature is derived from the month alone:

| Season | Months |
|---|---|
| `winter` | December, January, February |
| `pre-monsoon` | March, April, May |
| `monsoon` | June, July, August, September |
| `post-monsoon` | October, November |

Season is assigned by month only, with no season-year. January 2025 and December 2025 are therefore both `winter` in the 2025 data, even though they belong to different winters. Group by year *and* season with care.

## Station metadata (`stations` sheet)

| City | Province | District | Elevation (m) |
|---|---|---|---|
| Kathmandu | Bagmati | Kathmandu | 1,400 |
| Pokhara | Gandaki | Kaski | 822 |
| Biratnagar | Koshi | Morang | 72 |
| Bharatpur | Bagmati | Chitwan | 208 |
| Dharan | Koshi | Sunsari | 349 |

## Other tables

- `pipeline_runs`: one row per ETL run with its status, row counts and duration (see the Pipeline Runbook).
- `cities`: the five cities with their coordinates, mirroring the `stations` sheet.

Data classification: `readings` and `daily_city_stats` are **Public** once published through the API. Raw station diagnostics are **Internal**.
