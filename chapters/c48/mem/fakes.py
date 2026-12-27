"""A fake chat model whose reply is computed by a plain Python function."""

from collections.abc import Callable
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class RuleChatModel(BaseChatModel):
    responder: Callable[[list[BaseMessage]], str]
    calls: int = 0

    @property
    def _llm_type(self) -> str:
        return "rule-fake"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: Any = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        self.calls += 1
        reply = AIMessage(content=self.responder(messages))
        return ChatResult(generations=[ChatGeneration(message=reply)])
