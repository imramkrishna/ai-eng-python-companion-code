"""Parse free-text Pulse field notes into structured records."""

import logging
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date
from pathlib import Path

log = logging.getLogger(__name__)

STATION_CODES = {
    "KTM": "Kathmandu",
    "PKR": "Pokhara",
    "BRT": "Biratnagar",
    "BHR": "Bharatpur",
    "DHN": "Dharan",
}
NOTE_RE = re.compile(
    r"""
    ^(?P<day>\d{4}-\d{2}-\d{2})   # ISO date at the start of the line
    \s+(?P<code>[A-Z]{3}):        # three-letter station code
    \s*(?P<text>.+?)\s*$          # the free text, trimmed
    """,
    re.VERBOSE,
)
QUANTITY_RE = re.compile(r"(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>mm|km|°C)\b")


@dataclass(frozen=True, slots=True)
class FieldNote:
    day: date
    city: str
    text: str
    quantities: tuple[tuple[float, str], ...]


def parse_notes(lines: Iterable[str]) -> Iterator[FieldNote]:
    """Yield one FieldNote per valid line; log and skip the rest."""
    for lineno, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        m = NOTE_RE.match(line)
        if m is None or m["code"] not in STATION_CODES:
            log.warning("line %d: unrecognized note %r", lineno, line.strip())
            continue
        try:
            day = date.fromisoformat(m["day"])
        except ValueError:
            log.warning("line %d: invalid date %r", lineno, m["day"])
            continue
        quantities = tuple(
            (float(q["value"]), q["unit"]) for q in QUANTITY_RE.finditer(m["text"])
        )
        yield FieldNote(day, STATION_CODES[m["code"]], m["text"], quantities)


def read_notes(path: Path) -> list[FieldNote]:
    with path.open(encoding="utf-8") as f:
        return list(parse_notes(f))


if __name__ == "__main__":
    logging.basicConfig(format="%(levelname)s %(message)s")
    for note in read_notes(Path("data/raw/field_notes.txt")):
        print(note.day, f"{note.city:<10}", note.quantities)
