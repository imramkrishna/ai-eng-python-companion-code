"""Validate model output that drives code: data, never code."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

CITIES = Literal["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]


class ChartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")  # unknown keys are an error

    city: CITIES
    metric: Literal["pm2_5", "pm10", "temperature_2m"]
    start: date
    end: date
    title: str = Field(max_length=80)


def parse_chart_request(raw: str) -> ChartRequest | None:
    try:
        return ChartRequest.model_validate_json(raw)
    except ValidationError:
        return None
