import json
import math
from pathlib import Path
from typing import Any, Self


class Station:
    """A weather and air-quality monitoring station."""

    country = "Nepal"  # class attribute: one value shared by every Station
    EARTH_RADIUS_KM = 6371.0

    def __init__(
        self, name: str, latitude: float, longitude: float, elevation_m: float
    ) -> None:
        # instance attributes: each Station gets its own copies
        self.name = name
        self.latitude = latitude  # runs the property setter below
        self.longitude = longitude
        self.elevation_m = elevation_m

    @property
    def latitude(self) -> float:
        return self._latitude

    @latitude.setter
    def latitude(self, value: float) -> None:
        if not -90.0 <= value <= 90.0:
            raise ValueError(f"latitude must be in [-90, 90], got {value}")
        self._latitude = float(value)

    @property
    def coordinates(self) -> tuple[float, float]:
        """Read-only: computed from other attributes, no setter."""
        return (self.latitude, self.longitude)

    @classmethod
    def from_openmeteo(cls, name: str, payload: dict[str, Any]) -> Self:
        """Alternative constructor: build a Station from an Open-Meteo response."""
        return cls(
            name, payload["latitude"], payload["longitude"], payload["elevation"]
        )

    @staticmethod
    def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Great-circle distance between two points on Earth."""
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = phi2 - phi1
        dlmb = math.radians(lon2 - lon1)
        h = math.sin(dphi / 2) ** 2
        h += math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
        return 2 * Station.EARTH_RADIUS_KM * math.asin(math.sqrt(h))

    def distance_to(self, other: "Station") -> float:
        return self.haversine_km(
            self.latitude, self.longitude, other.latitude, other.longitude
        )

    def describe(self) -> str:
        return f"{self.name}, {self.country} ({self.elevation_m:.0f} m)"


if __name__ == "__main__":
    raw = Path("data/raw/openmeteo")
    ktm = Station.from_openmeteo(
        "Kathmandu", json.loads((raw / "weather_kathmandu_2025.json").read_text())
    )
    dhn = Station.from_openmeteo(
        "Dharan", json.loads((raw / "weather_dharan_2025.json").read_text())
    )
    print(ktm.describe())
    print(dhn.describe())
    print(f"Kathmandu -> Dharan: {ktm.distance_to(dhn):.1f} km")
    print(ktm.__dict__)
    print(ktm)
