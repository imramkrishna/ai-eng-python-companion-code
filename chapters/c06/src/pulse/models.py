"""Minimal stand-in for the Chapter 4 module (only what this chapter imports)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class City:
    name: str
    province: str
    latitude: float
    longitude: float
    elevation_m: float
