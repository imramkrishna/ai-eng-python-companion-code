# Pulse Air Quality Guide: PM2.5 Categories and Health Advice

*Owner: Air Quality Scientist · Reviewed by: Head of Data Platform · Applies to the dashboard, public API and morning bulletin*

This guide explains how Pulse turns PM2.5 measurements into the categories shown on the dashboard, in the public API and in the daily morning bulletin. The breakpoints and guideline values below are public standards. Everything else is Pulse Labs policy.

## What PM2.5 is

PM2.5 is particulate matter with a diameter of 2.5 micrometres or less, measured in **µg/m³** (micrograms per cubic metre). The particles are small enough to reach deep into the lungs and the bloodstream. Pulse also stores PM10 (coarser dust), but categories are based on **PM2.5 only**.

## The six categories (US EPA, 2024 revision)

Pulse uses the US EPA categories for **24-hour PM2.5**, as revised in 2024:

| Category | 24-hour PM2.5 (µg/m³) | Dashboard colour |
|---|---|---|
| Good | 0–9.0 | Green |
| Moderate | 9.1–35.4 | Yellow |
| Unhealthy for Sensitive Groups | 35.5–55.4 | Orange |
| Unhealthy | 55.5–125.4 | Red |
| Very Unhealthy | 125.5–225.4 | Purple |
| Hazardous | 225.5 and above | Maroon |

Pulse reports the **category and the concentration**. It does not publish the numeric 0–500 AQI index value.

## Other reference values

- **WHO 2021 Air Quality Guidelines:** 24-hour PM2.5 of **15 µg/m³** and annual mean of **5 µg/m³**.
- **Nepal National Ambient Air Quality Standard:** 24-hour PM2.5 of **40 µg/m³**.

A daily mean of 40 µg/m³ is already "Unhealthy for Sensitive Groups" on the EPA scale. The WHO 24-hour guideline of 15 µg/m³ falls inside "Moderate". When a city's daily mean is **above 40 µg/m³**, the dashboard shows an "Exceeds national standard" badge.

## How Pulse computes the daily category

1. Take the hourly `pm2_5` values for the local calendar day, 00:00–23:00 NPT.
2. Require at least **18 valid hourly values** (75% completeness). If there are fewer, `pm25_mean` and `aqi_category` are left null and the dashboard shows "Insufficient data". We never guess a category.
3. Compute the mean and **round it to one decimal place** (round half up). For example, 35.45 becomes 35.5, which is Unhealthy for Sensitive Groups.
4. Look up the category of the rounded mean in the table above. The result is stored in `daily_city_stats.aqi_category`.

`pm25_max` (the highest hourly value of the day) is stored for context and smoke alerts, but it is **never** used to assign the daily category. Hourly values shown on the dashboard use the same colours, but they are labelled *indicative*, because the breakpoints are defined for 24-hour averages.

The daily close job finalizes yesterday's category at 01:15 NPT. The **morning bulletin** for all five cities goes out at **07:00 NPT**.

## Health advice by category

Sensitive groups include people with heart or lung disease (including asthma), older adults, children and teenagers, pregnant people, and outdoor workers.

- **Good:** Air quality is satisfactory. Enjoy outdoor activities.
- **Moderate:** Unusually sensitive people should consider reducing prolonged or heavy exertion outdoors.
- **Unhealthy for Sensitive Groups:** Sensitive groups should reduce prolonged or heavy outdoor exertion and keep reliever medication at hand. Schools should move intense sports indoors.
- **Unhealthy:** Everyone should reduce prolonged or heavy exertion. Sensitive groups should avoid it. Wear a well-fitted N95 or KN95 mask outdoors.
- **Very Unhealthy:** Everyone should avoid prolonged exertion outdoors. Sensitive groups should stay indoors with windows closed and use an air purifier if available.
- **Hazardous:** Everyone should avoid all outdoor physical activity. Follow guidance from local authorities.

Pulse sends a **push notification** when a city's daily category is **Unhealthy or worse**, at most once per city per day. Pulse advice is general information, not medical advice.

## Seasonal patterns in Nepal

Pulse uses four seasons (see the Data Dictionary): winter (Dec–Feb), pre-monsoon (Mar–May), monsoon (Jun–Sep) and post-monsoon (Oct–Nov).

- **Winter (Dec–Feb): the worst season.** Cold nights create **temperature inversions** that trap emissions near the ground, especially in the bowl-shaped Kathmandu Valley. Brick kilns, vehicle traffic and household burning add to the load. In 2025 the Terai cities were worst: **Biratnagar** had the highest winter mean PM2.5 of the five cities, and **Pokhara** had the lowest.
- **Pre-monsoon (Mar–May): smoke episodes.** Forest fires and crop-residue burning, plus dry dust, cause multi-day smoke events, typically from late March to April. Levels fall steadily through May as pre-monsoon showers begin.
- **Monsoon (Jun–Sep): the cleanest season.** Rain washes particles out of the air (**monsoon washout**), and daily means are usually Good or Moderate in every city.
- **Post-monsoon (Oct–Nov): the rise.** Rainfall stops, festival traffic around Dashain and Tihar picks up, and post-harvest burning begins. Levels climb sharply in November.

**Daily cycle:** PM2.5 peaks in the **morning (around 09:00)** and **evening (around 20:00)**, when traffic is heavy and the air near the ground is stable. It is lowest in mid-afternoon (around 15:00), when the atmosphere mixes best. Advise users to exercise in the afternoon on polluted days.
