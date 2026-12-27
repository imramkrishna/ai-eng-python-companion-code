"""Stub of Chapter 5's exception hierarchy (only what Ch 9 needs)."""


class PulseError(Exception):
    """Base class for Pulse errors."""


class SourceError(PulseError):
    """A data source could not deliver data."""
