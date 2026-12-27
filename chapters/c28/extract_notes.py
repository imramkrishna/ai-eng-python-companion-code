import json
from datetime import date
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel, Field

from fake_llm import FakeLLM, openai_text

SYSTEM = """\
You extract structured observations from Pulse field notes.

<rules>
- One observation per note line. City codes: KTM Kathmandu, PKR Pokhara,
  BRT Biratnagar, BHR Bharatpur, DHN Dharan.
- cause is the most likely driver of air quality or weather in the note.
- If the note gives no cause, use "unknown". Never invent details.
</rules>

<example>
<note>2025-02-03 BHR: dust from road works near the bus park</note>
<observation>{"date": "2025-02-03", "city": "Bharatpur", "cause": "dust",
"impact": "worse"}</observation>
</example>"""


class Observation(BaseModel):
    date: date
    city: Literal["Kathmandu", "Pokhara", "Biratnagar", "Bharatpur", "Dharan"]
    cause: Literal["smoke", "dust", "traffic", "inversion", "rain", "clear", "unknown"]
    impact: Literal["better", "worse", "neutral"]
    summary: str = Field(description="At most 12 words, in English")


class FieldNotes(BaseModel):
    observations: list[Observation]


def extract(client: OpenAI, model: str, notes: str) -> FieldNotes:
    response = client.responses.parse(
        model=model,
        instructions=SYSTEM,
        input=f"<notes>\n{notes}\n</notes>",
        text_format=FieldNotes,  # the SDK turns this into a strict JSON schema
    )
    if response.output_parsed is None:
        raise ValueError("model returned no parsable output (refusal?)")
    return response.output_parsed


if __name__ == "__main__":
    fake = FakeLLM()
    fake.add_json(
        openai_text(
            json.dumps(
                {
                    "observations": [
                        {
                            "date": "2025-01-09",
                            "city": "Kathmandu",
                            "cause": "inversion",
                            "impact": "worse",
                            "summary": "Thick haze, visibility under 1 km",
                        },
                        {
                            "date": "2025-03-02",
                            "city": "Pokhara",
                            "cause": "clear",
                            "impact": "better",
                            "summary": "Clear skies, Machhapuchhre visible",
                        },
                    ]
                }
            )
        )
    )
    client = OpenAI(api_key="test", http_client=fake.client())
    notes = "\n".join(open("data/raw/field_notes.txt").read().splitlines()[:3])
    result = extract(client, "gpt-5.4-mini", notes)
    for obs in result.observations:
        print(obs.date, obs.city, obs.cause, obs.impact, "|", obs.summary)
    fmt = fake.requests[0]["text"]["format"]
    print(fmt["type"], fmt["name"], fmt["strict"])
    print(sorted(fmt["schema"]["$defs"]["Observation"]["required"]))
