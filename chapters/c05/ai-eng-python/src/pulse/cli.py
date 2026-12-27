"""The `pulse` command (declared in [project.scripts] in pyproject.toml)."""

import argparse
import logging

import pydantic

from pulse import __version__
from pulse.config import Settings, get_settings
from pulse.doctor import check_city_files
from pulse.errors import ConfigError, PulseError, SourceError, ValidationError
from pulse.logging_config import configure_logging

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pulse", description="Pulse tools.")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--debug", action="store_true", help="debug logs, tracebacks")
    parser.add_argument("--json-logs", action="store_true", help="JSON log lines")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="check settings and raw data files")
    return parser


def load_settings() -> Settings:
    try:
        return get_settings()
    except pydantic.ValidationError as exc:
        details = "; ".join(f"{err['loc'][0]}: {err['msg']}" for err in exc.errors())
        raise ConfigError(f"invalid settings: {details}") from exc


def doctor(settings: Settings) -> int:
    raw_dir = settings.data_dir / "raw" / "openmeteo"
    logger.info("checking %d cities in %s", len(settings.cities), raw_dir)
    failures = 0
    try:
        reports = check_city_files(raw_dir, settings.cities)
    except* SourceError as unreadable:
        failures += len(unreadable.exceptions)
        for error in unreadable.exceptions:
            logger.error("unreadable %s", error)
    except* ValidationError as malformed:
        failures += len(malformed.exceptions)
        for problem in malformed.exceptions:
            logger.error("malformed %s", problem)
    if failures:
        return 1
    for report in reports:  # results go to stdout; diagnostics went to stderr
        gaps = sum(report.missing.values())
        print(f"{report.path.name:28} {report.hours:5} hours {gaps:4} nulls")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    configure_logging("DEBUG" if args.debug else "INFO", json=args.json_logs)
    try:
        if args.command == "doctor":
            return doctor(load_settings())
        raise AssertionError(f"unhandled command {args.command!r}")
    except PulseError as exc:
        # Expected failure: one clear line; the full traceback only with --debug.
        logger.error("%s", exc, exc_info=args.debug)
        return 1
