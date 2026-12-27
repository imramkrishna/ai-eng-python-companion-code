import pytest
from pydantic import ValidationError

from pulse.config import Settings


def test_cities_from_comma_separated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PULSE_CITIES", "Kathmandu, Dharan")
    settings = Settings(_env_file=None)  # ignore any developer .env file
    assert settings.cities == ["kathmandu", "dharan"]


def test_empty_city_list_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PULSE_CITIES", " , ")
    with pytest.raises(ValidationError, match="need at least one city"):
        Settings(_env_file=None)
