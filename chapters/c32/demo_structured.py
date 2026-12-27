from pydantic import BaseModel, Field

from agents.analyst import AnalystContext, build_agent
from agents.fakes import ScriptedChatModel, call
from langchain.agents.structured_output import ToolStrategy


class CityFigure(BaseModel):
    city: str
    value: float


class AnalystAnswer(BaseModel):
    """A grounded answer from the Pulse analyst."""

    summary: str = Field(description="Two-sentence answer for a non-expert.")
    figures: list[CityFigure] = Field(description="Numbers quoted in the summary.")
    sql: list[str] = Field(description="The queries that produced the figures.")


Q = (
    "SELECT city, max(pm25_max) AS peak FROM daily_city_stats "
    "GROUP BY city ORDER BY peak DESC LIMIT 2"
)
script = [
    call("run_sql", "c1", sql=Q),
    call(
        "AnalystAnswer",
        "c2",
        summary="Biratnagar recorded the highest hourly "
        "PM2.5 of 2025 at 255.3 µg/m³, ahead of Bharatpur at 231.8.",
        figures=[
            {"city": "Biratnagar", "value": 255.3},
            {"city": "Bharatpur", "value": 231.8},
        ],
        sql=[Q],
    ),
]
agent = build_agent(
    ScriptedChatModel(messages=iter(script)),
    response_format=ToolStrategy(AnalystAnswer),
)
result = agent.invoke(
    {"messages": [{"role": "user", "content": "Where was the worst hour of 2025?"}]},
    context=AnalystContext(user_id="u-42", role="analyst"),
)
answer = result["structured_response"]
print(type(answer).__name__)
print(answer.model_dump_json(indent=2))
print([m.type for m in result["messages"]])
print(result["messages"][-1].content)
