from dataclasses import dataclass

from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext
from pydantic_ai.models.test import TestModel


@dataclass
class Deps:
    user_id: str
    city: str


class CityBrief(BaseModel):
    city: str
    pm25_mean: float = Field(ge=0)
    category: str


agent = Agent(
    "openai:gpt-5.4-mini",
    deps_type=Deps,
    output_type=CityBrief,
    instructions="You brief Pulse Labs staff on air quality.",
    defer_model_check=True,
)


@agent.instructions
def who(ctx: RunContext[Deps]) -> str:
    return f"The user is {ctx.deps.user_id}; their home city is {ctx.deps.city}."


@agent.tool
def january_pm25(ctx: RunContext[Deps], city: str) -> float:
    """Mean PM2.5 (µg/m³) for a city in January 2025."""
    return {"Dharan": 73.8, "Pokhara": 50.2}.get(city, 0.0)


with agent.override(model=TestModel()):
    result = agent.run_sync("Brief me", deps=Deps("user-42", "Dharan"))
print(repr(result.output))
print(result.usage)
for message in result.all_messages():
    for part in message.parts:
        print(f"{message.kind:9} {part.part_kind:12} {getattr(part, 'tool_name', '')}")
