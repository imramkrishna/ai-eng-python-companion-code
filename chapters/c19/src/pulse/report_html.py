"""Render the monthly report to self-contained HTML, and from HTML to PDF."""

import base64
import io
from pathlib import Path

import pandas as pd
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from matplotlib.dates import DateFormatter
from matplotlib.figure import Figure
from weasyprint import HTML

from pulse.aqi import PM25_BREAKPOINTS, pm25_category
from pulse.report_data import ReportData
from pulse.report_excel import AQI_COLORS

TEMPLATES = Path(__file__).parent / "templates"

env = Environment(
    loader=FileSystemLoader(TEMPLATES),
    autoescape=select_autoescape(["html", "j2"]),
    undefined=StrictUndefined,  # a typo in the template fails loudly
    trim_blocks=True,
    lstrip_blocks=True,
)


def fmt_num(value: float, dp: int = 1) -> str:
    return "–" if pd.isna(value) else f"{value:,.{dp}f}"


env.filters["num"] = fmt_num
env.filters["aqi"] = pm25_category


def pm25_chart(data: ReportData) -> str:
    """Daily PM2.5 per city over shaded AQI bands, as a base64 PNG data URI."""
    fig = Figure(figsize=(7.2, 3.0), dpi=200)  # no pyplot: no global state
    ax = fig.add_subplot()
    lower = 0.0
    for upper, label in PM25_BREAKPOINTS[:5]:
        ax.axhspan(lower, upper, color=AQI_COLORS[label][0], alpha=0.12, lw=0)
        lower = upper
    for city, rows in data.daily.groupby("city"):
        ax.plot(rows["date"], rows["pm25_mean"], label=city, lw=1.6)
    top = data.daily["pm25_mean"].max() * 1.1
    ax.set(ylim=(0, top), xlim=(data.daily["date"].min(), data.daily["date"].max()))
    ax.set_ylabel("PM2.5 (µg/m³)")
    ax.xaxis.set_major_formatter(DateFormatter("%d %b"))
    ax.legend(ncols=5, loc="upper center", bbox_to_anchor=(0.5, 1.14), frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def render_html(data: ReportData) -> str:
    template = env.get_template("monthly_report.html.j2")
    return template.render(
        data=data,
        title=f"Pulse air-quality report — {data.period.strftime('%B %Y')}",
        cities=data.summary.to_dict("records"),
        chart=pm25_chart(data),
        colors=AQI_COLORS,
        css=(TEMPLATES / "report.css").read_text(),
    )


def write_html(data: ReportData, path: Path) -> Path:
    path.write_text(render_html(data), encoding="utf-8")
    return path


def write_pdf(html_path: Path, pdf_path: Path) -> Path:
    HTML(filename=html_path, base_url=str(TEMPLATES)).write_pdf(pdf_path)
    return pdf_path
