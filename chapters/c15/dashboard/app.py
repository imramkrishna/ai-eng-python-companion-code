"""Pulse air-quality dashboard. Run with: uv run streamlit run dashboard/app.py"""

from datetime import date

import pandas as pd
import streamlit as st

from pulse import viz
from pulse.aqi import pm25_category

st.set_page_config(page_title="Pulse air quality", layout="wide")


@st.cache_data  # parse the CSV once per session, not on every widget click
def load() -> pd.DataFrame:
    return pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])


hourly = load()

# One filter row above everything it scopes.
left, right = st.columns([1, 2])
city = left.selectbox("City", list(viz.CITY_COLORS))
start, end = right.slider("Date range", min_value=date(2025, 1, 1),
                          max_value=date(2025, 12, 31),
                          value=(date(2025, 1, 1), date(2025, 12, 31)))
in_range = hourly["time"].between(pd.Timestamp(start),
                                  pd.Timestamp(end) + pd.Timedelta(hours=23))
selected = hourly[in_range]
daily = viz.daily_means(selected)
mine = daily[daily["city"] == city].dropna(subset=["pm2_5"])

st.title(f"Air quality in {city}")
if mine.empty:
    st.warning("No readings in this range.")
    st.stop()

# KPI row: the three numbers a reader wants before any chart.
k1, k2, k3 = st.columns(3)
mean_pm = mine["pm2_5"].mean()
k1.metric("Mean PM2.5", f"{mean_pm:.1f} µg/m³", help=pm25_category(mean_pm))
worst = mine.loc[mine["pm2_5"].idxmax()]
k2.metric(f"Worst day ({worst['time']:%d %b})", f"{worst['pm2_5']:.0f} µg/m³")
k3.metric("Days above 35.4 µg/m³", int((mine["pm2_5"] > viz.DAILY_LIMIT).sum()))

trend = viz.interactive_trend(selected)
trend.update_layout(height=380)
st.plotly_chart(trend, width="stretch")

c1, c2 = st.columns(2)
c1.pyplot(viz.hour_month_heatmap(selected, city))
c2.pyplot(viz.aqi_days(selected))
