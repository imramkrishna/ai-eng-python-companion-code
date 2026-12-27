"""Build the Pulse 2025 visual report: PNGs for print, HTML for the browser."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no display needed: we only write files

import matplotlib.pyplot as plt
import pandas as pd

from pulse import viz

OUT = Path("reports/figures")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
    static = {
        "seasonal.png": viz.monthly_small_multiples(df),
        "heatmap-kathmandu.png": viz.hour_month_heatmap(df, "Kathmandu"),
        "aqi-days.png": viz.aqi_days(df),
        "rain-vs-pm25.png": viz.rain_vs_pm25(df),
    }
    for name, fig in static.items():
        fig.savefig(OUT / name)
        plt.close(fig)  # free memory: figures live until closed
        print(f"wrote {OUT / name}")
    trend = viz.interactive_trend(df)
    trend.write_html(OUT / "trend.html", include_plotlyjs="cdn")
    trend.write_image(OUT / "trend.png", width=900, height=480, scale=2)
    print(f"wrote {OUT / 'trend.html'} and trend.png")


if __name__ == "__main__":
    main()
