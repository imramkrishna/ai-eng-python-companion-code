"""Plotting functions for Pulse: each returns a figure and never shows or saves it."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns
from matplotlib.figure import Figure

from pulse.aqi import PM25_BREAKPOINTS, pm25_category
from pulse.features import add_calendar_features

# Color follows the city, never its rank. Validated for color-vision deficiency
# as an ordered set for line and bar charts (adjacent pairs).
CITY_COLORS: dict[str, str] = {
    "Kathmandu": "#2b59c3",
    "Pokhara": "#d97706",
    "Biratnagar": "#00a888",
    "Bharatpur": "#7c5cc4",
    "Dharan": "#c2414b",
}
MUTED = "#b8c0cc"
AQI_ORDER = [name for _, _, name in PM25_BREAKPOINTS]
DAILY_LIMIT = 35.4  # top of the EPA "Moderate" band, 24-hour PM2.5 in µg/m³


def daily_means(df: pd.DataFrame) -> pd.DataFrame:
    """Hourly tidy readings -> one row per city and day (rain summed)."""
    daily = (
        df.groupby(["city", pd.Grouper(key="time", freq="D")])
        .agg(
            pm2_5=("pm2_5", "mean"),
            temperature_2m=("temperature_2m", "mean"),
            precipitation=("precipitation", "sum"),
            wind_speed_10m=("wind_speed_10m", "mean"),
        )
        .reset_index()
    )
    return add_calendar_features(daily)


def monthly_small_multiples(df: pd.DataFrame) -> Figure:
    """One panel per city: that city in color, the other four in gray."""
    monthly = (
        df.groupby(["city", df["time"].dt.month.rename("month")])["pm2_5"]
        .mean()
        .reset_index()
    )
    g = sns.FacetGrid(monthly, col="city", col_order=list(CITY_COLORS),
                      height=2.2, aspect=0.66, sharey=True)
    for city, ax in g.axes_dict.items():
        for other, part in monthly.groupby("city"):
            if other != city:
                ax.plot(part["month"], part["pm2_5"], color=MUTED, lw=1)
        own = monthly[monthly["city"] == city]
        ax.plot(own["month"], own["pm2_5"], color=CITY_COLORS[city], lw=2.2)
        ax.axhline(DAILY_LIMIT, color="#59636e", lw=0.8, ls=(0, (4, 3)))
        ax.set_title(city)
        ax.set_xticks([1, 7, 12], ["Jan", "Jul", "Dec"])
    g.set_axis_labels("", "PM2.5 (µg/m³)")
    g.axes.flat[1].text(6.5, DAILY_LIMIT + 6, "EPA Moderate\nlimit", ha="center",
                        fontsize=7.5, color="#59636e")
    g.figure.suptitle("Every city breathes worst in winter; the Terai worst of all",
                      x=0.02, ha="left", y=1.04, fontweight="semibold")
    return g.figure


def hour_month_heatmap(df: pd.DataFrame, city: str) -> Figure:
    """Mean PM2.5 by hour of day (rows) and month (columns) for one city."""
    one = add_calendar_features(df[df["city"] == city])
    grid = one.pivot_table(index="hour", columns="month", values="pm2_5",
                           aggfunc="mean")
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    sns.heatmap(grid, cmap="Blues", ax=ax, linewidths=0.3, linecolor="white",
                cbar_kws={"label": "PM2.5 (µg/m³)", "shrink": 0.8})
    ax.set_xticklabels(["JFMAMJJASOND"[m - 1] for m in grid.columns], rotation=0)
    ax.set(xlabel="Month", ylabel="Hour of day (local time)")
    ax.tick_params(axis="y", rotation=0)
    ax.grid(False)  # the style's gridlines would cut through the cells
    ax.set_title(f"{city}: winter mornings and evenings are the danger hours",
                 loc="left")
    return fig


def aqi_days(df: pd.DataFrame) -> Figure:
    """Stacked horizontal bars: days per AQI category for each city."""
    daily = daily_means(df).dropna(subset=["pm2_5"])
    daily["category"] = daily["pm2_5"].map(pm25_category)
    counts = (
        pd.crosstab(daily["city"], daily["category"])
        .reindex(columns=AQI_ORDER, fill_value=0)
        .loc[:, lambda t: t.sum() > 0]
    )
    bad = counts.columns[counts.columns.get_loc("Unhealthy"):]
    unhealthy = counts[bad].sum(axis=1).sort_values()
    counts = counts.loc[unhealthy.index]  # worst city ends up on top
    # An ordered category gets an ordered ramp: light = cleaner, dark = worse.
    colors = sns.color_palette("YlOrRd", n_colors=len(counts.columns) + 1)[1:]
    fig, ax = plt.subplots(figsize=(7, 3.0))
    left = pd.Series(0, index=counts.index)
    for color, category in zip(colors, counts.columns):
        ax.barh(counts.index, counts[category], left=left, color=color,
                edgecolor="white", linewidth=1, label=category)
        left += counts[category]
    for y, (city, n) in enumerate(unhealthy.items()):
        ax.text(left[city] + 4, y, f"{n} days unhealthy+", va="center",
                fontsize=8, color="#3d4450")
    ax.set_xlim(0, 365 * 1.27)
    ax.set_axisbelow(True)
    ax.set_xlabel("Days in 2025")
    ax.grid(axis="y", visible=False)
    ax.legend(ncols=3, loc="upper center", bbox_to_anchor=(0.45, -0.22),
              fontsize=8)
    ax.set_title("Days per AQI category: Pokhara is the outlier", loc="left")
    return fig


def rain_vs_pm25(df: pd.DataFrame) -> Figure:
    """Daily rain against daily PM2.5, split by season to expose confounding."""
    daily = daily_means(df).dropna(subset=["pm2_5"])
    daily["rainy"] = daily["precipitation"] >= 1.0
    order = ["winter", "pre-monsoon", "monsoon", "post-monsoon"]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    sns.boxplot(daily, x="season", y="pm2_5", hue="rainy", order=order, ax=ax,
                palette={False: "#d97706", True: "#2b59c3"}, fliersize=1.5,
                linewidth=0.8, gap=0.15)
    ax.set(xlabel="", ylabel="Daily mean PM2.5 (µg/m³)")
    handles, _ = ax.get_legend_handles_labels()
    ax.legend(handles, ["dry day (under 1 mm)", "rainy day (1 mm or more)"],
              loc="upper right")
    ax.set_title("Season sets the level; rain lowers it in the shoulder seasons",
                 loc="left")
    return fig


def interactive_trend(df: pd.DataFrame) -> go.Figure:
    """Daily PM2.5 per city with hover details and a range slider."""
    daily = daily_means(df)
    fig = px.line(daily, x="time", y="pm2_5", color="city",
                  color_discrete_map=CITY_COLORS,
                  category_orders={"city": list(CITY_COLORS)},
                  hover_data={"precipitation": ":.1f", "temperature_2m": ":.1f"},
                  labels={"pm2_5": "PM2.5 (µg/m³)", "time": ""},
                  title="Daily mean PM2.5, Pulse cities, 2025")
    fig.update_xaxes(rangeslider_visible=True)
    fig.update_layout(template="simple_white", hovermode="x unified",
                      legend_title_text="", margin={"t": 60, "r": 20, "b": 20})
    fig.add_hline(y=DAILY_LIMIT, line_dash="dash", line_width=1,
                  line_color="#59636e", annotation_text="EPA Moderate limit",
                  annotation_position="top left")
    return fig
