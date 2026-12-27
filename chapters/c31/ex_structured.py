from typing import Literal

from langchain_core.messages import AIMessage
from pydantic import BaseModel, Field

from tests.fakes import scripted


class Triage(BaseModel):
    """Route an incoming Atlas question to the right team."""

    team: Literal["data", "api", "people", "security"] = Field(
        description="Team that owns the answer"
    )
    urgent: bool = Field(description="True if it needs action within an hour")
    summary: str = Field(description="The request in at most 12 words")


def tool_call(name: str, **args: object) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "c1"}])


model = scripted(
    tool_call(
        "Triage", team="security", urgent=True, summary="API key pushed to GitHub"
    ),
    tool_call("Triage", team="finance", urgent=False, summary="Expense question"),
)
triage = model.with_structured_output(Triage)
result = triage.invoke("I just pushed our API key to a public GitHub repo!")
print(repr(result))

safe = model.with_structured_output(Triage, include_raw=True)
out = safe.invoke("Can I claim a taxi to the airport?")
print(type(out["parsing_error"]).__name__, "| parsed:", out["parsed"])
print(out["raw"].tool_calls[0]["args"])
