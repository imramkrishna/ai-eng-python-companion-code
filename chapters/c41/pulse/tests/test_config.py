from pathlib import Path

import pytest

from pulse.config import get_settings


@pytest.fixture
def clean_settings():
    get_settings.cache_clear()  # setup: forget any cached Settings
    yield get_settings
    get_settings.cache_clear()  # teardown: do not leak into the next test


def test_cities_from_environment(
    monkeypatch: pytest.MonkeyPatch, clean_settings
) -> None:
    monkeypatch.setenv("PULSE_CITIES", "Dharan, Pokhara")
    monkeypatch.setenv("PULSE_DATA_DIR", "/srv/pulse")
    settings = clean_settings()
    assert settings.cities == ["dharan", "pokhara"]
    assert settings.data_dir == Path("/srv/pulse")


@pytest.mark.parametrize("raw", ["", " , ,"], ids=["empty", "only-commas"])
def test_empty_city_list_is_rejected(monkeypatch, clean_settings, raw: str) -> None:
    monkeypatch.setenv("PULSE_CITIES", raw)
    with pytest.raises(ValueError, match="need at least one city"):
        clean_settings()
