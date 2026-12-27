"""Validate at the boundary: shape, type, range and allowed values."""

from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class SearchQuery(BaseModel):
    q: str = Field(min_length=1, max_length=200)
    city: Literal["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]
    order_by: Literal["time", "pm2_5"] = "time"
    limit: int = Field(default=50, ge=1, le=500)


print(SearchQuery(q="haze", city="pokhara", limit="20"))
try:
    SearchQuery(q="", city="pokhara'; DROP TABLE readings; --", limit=10_000)
except ValidationError as exc:
    for error in exc.errors():
        print(error["loc"], "-", error["msg"][:60])
