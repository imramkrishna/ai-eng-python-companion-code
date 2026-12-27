"""A scripted chat model for testing agents offline."""

from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


class ScriptedChatModel(GenericFakeChatModel):
    """Replays a fixed list of AIMessages and accepts any tools."""

    def bind_tools(self, tools: Any, **kwargs: Any) -> "ScriptedChatModel":
        return self  # tools are "bound" by the script itself


def call(name: str, call_id: str, **args: Any) -> AIMessage:
    """An AIMessage that asks for one tool call."""
    tool_call = {"name": name, "args": args, "id": call_id}
    return AIMessage(content="", tool_calls=[tool_call])
