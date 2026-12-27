"""Turn free-text field notes into validated Pydantic objects."""

import datetime as dt
from pathlib import Path
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel, Field

CITY_CODES = "KTM=Kathmandu, PKR=Pokhara, BRT=Biratnagar, BHR=Bharatpur, DHN=Dharan"


class FieldObservation(BaseModel):
    date: dt.date
    city: Literal["Kathmandu", "Pokhara", "Biratnagar", "Bharatpur", "Dharan"]
    category: Literal["smoke", "haze", "rain", "flooding", "clear", "traffic", "other"]
    severity: int = Field(ge=1, le=5, description="1 = minor, 5 = dangerous")
    summary: str = Field(description="One short sentence in plain English")


INSTRUCTIONS = (
    f"Extract one observation from a Pulse field note. City codes: {CITY_CODES}."
)


def extract_openai(client: OpenAI, note: str, model: str) -> FieldObservation:
    response = client.responses.parse(
        model=model,
        instructions=INSTRUCTIONS,
        input=note,
        text_format=FieldObservation,
    )
    if response.output_parsed is None:  # refusal or truncated output
        raise ValueError(f"no structured output for note: {note!r}")
    return response.output_parsed


if __name__ == "__main__":
    client = OpenAI()
    for line in Path("data/raw/field_notes.txt").read_text().splitlines():
        obs = extract_openai(client, line, "gpt-5.4-mini")
        print(obs.model_dump_json())
