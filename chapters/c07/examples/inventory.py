"""List the raw Pulse data files with their sizes."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

for path in sorted(RAW_DIR.rglob("*")):
    if path.is_file():
        size_kb = path.stat().st_size / 1024
        print(f"{path.relative_to(RAW_DIR).as_posix():38} {size_kb:7.1f} KB")
