"""Show what Pulse's JSON log lines contain."""

import logging
from pathlib import Path

from pulse.doctor import inspect_raw_file
from pulse.errors import SourceError
from pulse.logging_config import configure_logging

configure_logging("DEBUG", json=True)
log = logging.getLogger("pulse.etl")

log.info("extracted %s", "dharan", extra={"city": "dharan", "rows": 8760})
try:
    inspect_raw_file(Path("data/raw/openmeteo/air_jumla_2025.json"))
except SourceError:
    log.exception("extract failed", extra={"city": "jumla"})
logging.getLogger("urllib3").info("dropped: the root logger is at WARNING")
