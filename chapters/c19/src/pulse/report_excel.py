"""Write the monthly report as a formatted Excel workbook with native charts."""

from pathlib import Path

import pandas as pd

from pulse.aqi import PM25_BREAKPOINTS
from pulse.report_data import ReportData

# Official US EPA AQI colors, paired with a readable font color.
AQI_COLORS = {
    "Good": ("#00E400", "#000000"),
    "Moderate": ("#FFFF00", "#000000"),
    "Unhealthy for Sensitive Groups": ("#FF7E00", "#000000"),
    "Unhealthy": ("#FF0000", "#FFFFFF"),
    "Very Unhealthy": ("#8F3F97", "#FFFFFF"),
    "Hazardous": ("#7E0023", "#FFFFFF"),
}
SUMMARY_COLUMNS = {
    "city": "City",
    "pm25_mean": "Mean PM2.5",
    "change_pct": "vs last month %",
    "worst_day": "Worst day PM2.5",
    "worst_date": "Worst date",
    "unhealthy_days": "Unhealthy days",
    "temp_mean": "Mean temp °C",
    "rain_mm": "Rain mm",
    "coverage_pct": "PM2.5 coverage %",
}


def write_excel(data: ReportData, path: Path) -> Path:
    summary = data.summary[list(SUMMARY_COLUMNS)].rename(columns=SUMMARY_COLUMNS)
    grid = data.daily.pivot(index="date", columns="city", values="pm25_mean")
    with pd.ExcelWriter(path, engine="xlsxwriter", datetime_format="yyyy-mm-dd") as xw:
        book = xw.book
        book.set_properties({"title": f"Pulse air quality {data.period}"})
        title = book.add_format({"bold": True, "font_size": 14})
        one_dp = book.add_format({"num_format": "0.0"})

        # Sheet 1: headline table and the AQI day counts beneath it.
        summary.to_excel(
            xw, sheet_name="Summary", startrow=2, index=False, float_format="%.1f"
        )
        cats_row = len(summary) + 5
        data.categories.to_excel(xw, sheet_name="Summary", startrow=cats_row)
        ws = xw.sheets["Summary"]
        ws.write(
            0, 0, f"Pulse air-quality report — {data.period.strftime('%B %Y')}", title
        )
        ws.set_column(0, len(SUMMARY_COLUMNS) - 1, 15)
        ws.conditional_format(
            3, 5, 2 + len(summary), 5, {"type": "data_bar", "bar_color": "#F4A6A6"}
        )

        # Sheet 2: the daily grid, colored by AQI band, plus a line chart.
        grid.to_excel(xw, sheet_name="Daily PM2.5", float_format="%.1f")
        ws = xw.sheets["Daily PM2.5"]
        ws.set_column(0, 0, 12)
        ws.set_column(1, grid.shape[1], 11, one_dp)
        ws.freeze_panes(1, 1)
        color_aqi_bands(book, ws, last_row=len(grid), last_col=grid.shape[1])
        add_trend_chart(book, ws, grid)

        # Sheet 3: the long table for filtering and pivoting by hand.
        data.daily.to_excel(xw, sheet_name="Daily detail", index=False)
        ws = xw.sheets["Daily detail"]
        ws.autofilter(0, 0, len(data.daily), data.daily.shape[1] - 1)
        ws.freeze_panes(1, 0)
        ws.autofit()
    return path


def color_aqi_bands(book, ws, last_row: int, last_col: int) -> None:
    # Excel treats a blank cell as 0, which would paint missing days "Good".
    gray = book.add_format({"bg_color": "#D9D9D9"})
    blanks = {"type": "blanks", "format": gray, "stop_if_true": True}
    ws.conditional_format(1, 1, last_row, last_col, blanks)
    lower = 0.0
    for upper, label in PM25_BREAKPOINTS:
        bg, fg = AQI_COLORS[label]
        fmt = book.add_format({"bg_color": bg, "font_color": fg})
        rule = {"type": "cell", "format": fmt}
        if upper == float("inf"):
            rule |= {"criteria": ">=", "value": lower}
        else:
            rule |= {"criteria": "between", "minimum": lower, "maximum": upper}
        ws.conditional_format(1, 1, last_row, last_col, rule)
        lower = round(upper + 0.1, 1)  # breakpoints are inclusive, 0.1 apart


def add_trend_chart(book, ws, grid: pd.DataFrame) -> None:
    chart = book.add_chart({"type": "line"})
    n = len(grid)
    for col in range(1, grid.shape[1] + 1):
        chart.add_series(
            {
                "name": ["Daily PM2.5", 0, col],
                "categories": ["Daily PM2.5", 1, 0, n, 0],
                "values": ["Daily PM2.5", 1, col, n, col],
                "line": {"width": 1.75},
            }
        )
    chart.set_title({"name": "Daily mean PM2.5 (µg/m³)"})
    chart.set_x_axis({"date_axis": True, "num_format": "dd mmm"})
    chart.set_size({"width": 720, "height": 360})
    ws.insert_chart(1, grid.shape[1] + 2, chart)
