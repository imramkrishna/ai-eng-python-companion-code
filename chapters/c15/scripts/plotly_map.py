"""Where are the Pulse cities, and how polluted was each one's winter?"""

import pandas as pd
import plotly.express as px

stations = pd.read_excel("data/raw/stations.xlsx", sheet_name="stations")
readings = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])

winter = readings[readings["time"].dt.month.isin([12, 1, 2])]
pm = winter.groupby("city", as_index=False)["pm2_5"].mean().round(1)
cities = stations.merge(pm, on="city")
print(cities[["city", "elevation_m", "pm2_5"]].to_string(index=False))

fig = px.scatter_geo(
    cities,
    lat="latitude",
    lon="longitude",
    size="pm2_5",
    color="pm2_5",
    color_continuous_scale="Blues",
    range_color=(0, cities["pm2_5"].max()),
    text="city",
    hover_name="city",
    hover_data={"province": True, "elevation_m": True, "latitude": False,
                "longitude": False},
    labels={"pm2_5": "Winter PM2.5"},
    title="Winter PM2.5: the lowland Terai cities fare worst",
)
fig.update_traces(textposition="top center", marker_line_color="white")
fig.update_geos(
    fitbounds="locations",  # zoom to the data instead of the whole globe
    showcountries=True,
    countrycolor="#9aa5b4",
    showland=True,
    landcolor="#f4f6f8",
    lataxis_range=[25.8, 29.5],
    lonaxis_range=[80.0, 88.3],
)
fig.update_layout(template="simple_white", margin={"t": 50, "l": 10, "r": 10})
fig.write_html("reports/figures/city-map.html", include_plotlyjs="cdn")
# fig.write_image(...) also works, but needs the map outline from the CDN
