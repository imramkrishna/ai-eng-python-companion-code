import numpy as np
import pandas as pd
import pytest

from pulse.eda import EDAReport, gap_runs


@pytest.fixture
def frame() -> pd.DataFrame:
    rng = np.random.default_rng(0)
    time = pd.date_range("2025-01-01", periods=24 * 90, freq="h")
    x = rng.lognormal(3, 0.8, len(time))
    df = pd.DataFrame({"time": time, "site": "A", "x": x, "y": x * 2 + 1})
    df.loc[100:129, "x"] = np.nan  # one 30-row outage
    return df


def test_gap_runs_counts_consecutive_missing() -> None:
    s = pd.Series([1, None, None, 3, None, 5])
    assert gap_runs(s).tolist() == [2, 1]


def test_build_reports_missing_and_longest_gap(frame: pd.DataFrame) -> None:
    report = EDAReport(frame, group_col="site").build()
    missing = report.tables["missing"].set_index("column")
    assert missing.loc["x", "missing"] == 30
    assert missing.loc["x", "longest_gap"] == 30
    assert report.overview["time_range"].startswith("2025-01-01")


def test_findings_flag_redundant_and_skewed_columns(frame: pd.DataFrame) -> None:
    texts = [f.text for f in EDAReport(frame, top_n=10).build().findings]
    assert any("nearly redundant" in t for t in texts)
    assert any("x is right-skewed" in t for t in texts)


def test_rendering_requires_build_and_escapes_html(frame: pd.DataFrame) -> None:
    report = EDAReport(frame.rename(columns={"y": "<script>"}))
    with pytest.raises(RuntimeError):
        report.to_markdown()
    html = report.build().to_html()
    assert "<script>" not in html and "&lt;script&gt;" in html
