"""Write a formatted two-sheet Excel workbook for the Pulse field team."""

from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill

from pulse.ingest import load_all


def style_sheet(ws, number_format: str | None = None) -> None:
    for cell in ws[1]:  # the header row; openpyxl counts from 1, like Excel
        cell.font = Font(bold=True)
        cell.fill = PatternFill(fill_type="solid", start_color="DDE7F5")
    for col in ws.iter_cols(min_row=2):
        ws.column_dimensions[col[0].column_letter].width = 13
        for cell in col:
            if number_format and isinstance(cell.value, float):
                cell.number_format = number_format
    ws.freeze_panes = "B2"  # keep the header row and first column visible
    ws.auto_filter.ref = ws.dimensions


def build_workbook(raw_dir: Path, out: Path) -> Path:
    stations = pd.read_excel(raw_dir / "stations.xlsx", sheet_name="stations")
    df = load_all(raw_dir / "openmeteo", 2025)
    month = df["time"].dt.strftime("%Y-%m").rename("month")
    pivot = df.pivot_table(index=month, columns="city", values="pm2_5")
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        stations.to_excel(writer, sheet_name="stations", index=False)
        pivot.to_excel(writer, sheet_name="monthly_pm25")
        style_sheet(writer.sheets["stations"])
        style_sheet(writer.sheets["monthly_pm25"], number_format="0.0")
    return out


if __name__ == "__main__":
    path = build_workbook(Path("data/raw"), Path("data/processed/pulse_2025.xlsx"))
    sheets = pd.read_excel(path, sheet_name=None, index_col=0)
    print({name: frame.shape for name, frame in sheets.items()})
    print(sheets["monthly_pm25"].round(1).head(3).to_string())
