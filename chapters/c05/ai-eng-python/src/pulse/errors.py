"""Exception hierarchy for Pulse.

Everything Pulse raises on purpose derives from PulseError, so callers can
catch "any Pulse problem" with one except clause and let real bugs through.
"""


class PulseError(Exception):
    """Base class for all deliberate Pulse errors."""


class ConfigError(PulseError):
    """Settings are missing or invalid."""


class SourceError(PulseError):
    """A data source (file, API, database) could not be read."""

    def __init__(self, message: str, *, source: str = "", city: str = "") -> None:
        super().__init__(message)
        self.source = source
        self.city = city

    def __str__(self) -> str:
        prefix = f"{self.source}: " if self.source else ""
        return f"{prefix}{self.args[0]}"


class ValidationError(PulseError):
    """Data was read but has the wrong shape or impossible values."""

    def __init__(self, message: str, *, field: str = "") -> None:
        super().__init__(message)
        self.field = field
