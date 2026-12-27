"""Structured audit events for every guarded model call."""

import hashlib
import sys

import structlog

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
)
log = structlog.get_logger("atlas.audit")


def fingerprint(text: str) -> str:
    """Stable short hash: correlate events without storing raw prompts here."""
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def audit(event: str, *, user_id: int, **fields: object) -> None:
    log.info(event, user_id=user_id, **fields)
