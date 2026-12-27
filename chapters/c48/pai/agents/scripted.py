"""Script a PydanticAI run: each model turn returns the next prepared response."""

from collections.abc import Callable
from typing import Any

from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

Step = Callable[[AgentInfo], ModelResponse]


def call(tool: str, **args: Any) -> Step:
    return lambda info: ModelResponse(parts=[ToolCallPart(tool, args)])


def final(**fields: Any) -> Step:
    """Answer through the agent's structured-output tool, whatever it is named."""
    return lambda info: ModelResponse(
        parts=[ToolCallPart(info.output_tools[0].name, fields)]
    )


def scripted(*steps: Step) -> FunctionModel:
    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        turn = sum(isinstance(m, ModelResponse) for m in messages)
        return steps[turn](info)

    return FunctionModel(respond)
