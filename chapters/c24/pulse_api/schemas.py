import datetime as dt
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class City(StrEnum):
    kathmandu = "Kathmandu"
    pokhara = "Pokhara"
    biratnagar = "Biratnagar"
    bharatpur = "Bharatpur"
    dharan = "Dharan"


class DailyStatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # read ORM objects

    date: dt.date
    pm25_mean: float | None
    pm25_max: float | None
    temp_mean: float | None
    aqi_category: str | None


class AlertIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    city: City
    pm25_threshold: float = Field(gt=0, le=500, description="µg/m³, 24-h mean")
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    city: City
    pm25_threshold: float
    created_at: dt.datetime
