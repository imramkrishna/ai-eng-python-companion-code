import zipfile
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import load_workbook

from pulse.report import build_report

CSV = Path(__file__).parents[1] / "data" / "pulse_hourly_2025.csv"


@pytest.fixture(scope="module")
def files(tmp_path_factory) -> dict[str, Path]:
    hourly = pd.read_csv(CSV, parse_dates=["time"])
    return build_report(hourly, tmp_path_factory.mktemp("r"), "2025-03")


def test_workbook_structure(files):
    wb = load_workbook(files["xlsx"])
    assert wb.sheetnames == ["Summary", "Daily PM2.5", "Daily detail"]
    assert wb["Summary"]["A1"].value.endswith("March 2025")
    grid = wb["Daily PM2.5"]
    assert grid.max_row == 32  # header + 31 days
    rules = [r for cf in grid.conditional_formatting for r in cf.rules]
    assert rules[0].type == "containsBlanks" and len(rules) == 7


def test_workbook_has_native_chart(files):
    with zipfile.ZipFile(files["xlsx"]) as zf:
        charts = [n for n in zf.namelist() if n.startswith("xl/charts/chart")]
    assert len(charts) == 1


def test_html_and_pdf(files):
    html = files["html"].read_text()
    assert "Biratnagar" in html and "{{" not in html
    assert files["pdf"].read_bytes().startswith(b"%PDF-")


def test_unknown_period_fails_loudly(tmp_path):
    hourly = pd.read_csv(CSV, parse_dates=["time"])
    with pytest.raises(ValueError, match="no readings"):
        build_report(hourly, tmp_path, "2031-01")
