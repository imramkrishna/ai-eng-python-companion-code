import math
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
        self.latitude = latitude
        self.longitude = longitude
        self.elevation_m = elevation_m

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
