"""A deterministic stand-in for a listwise LLM reranker, for offline evals."""

import json
import re
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from services.atlas_ai.rag.bm25 import analyze

PASSAGE = re.compile(r"^\[(\d+)\] (.*?)(?=^\[\d+\] |\Z)", re.M | re.S)


class HeuristicJudgeChatModel(BaseChatModel):
    """Reads the rerank prompt and answers with a JSON ranking.

    It scores each passage by how many distinct question terms it covers, and
    counts a term found in the passage's heading line double: a crude imitation
    of "how much of the question does this passage address?".
    Every `fail_every`-th call returns chatty prose instead of JSON.
    """

    fail_every: int = 0
    calls: int = 0

    @property
    def _llm_type(self) -> str:
        return "heuristic-judge"

    def _generate(
        self, messages: list[BaseMessage], stop: Any = None, **kwargs: Any
    ) -> ChatResult:
        self.calls += 1
        if self.fail_every and self.calls % self.fail_every == 0:
            reply = "Passage 2 looks like the best match!"
        else:
            reply = json.dumps({"ranking": self._rank(str(messages[-1].content))})
        return ChatResult(generations=[ChatGeneration(message=AIMessage(reply))])

    def _rank(self, prompt: str) -> list[int]:
        question = re.search(r"^Question: (.+)$", prompt, re.M).group(1)
        passages = {int(n): body for n, body in PASSAGE.findall(prompt)}
        terms = set(analyze(question))
        scores = {}
        for n, body in passages.items():
            words, heading = set(analyze(body)), set(analyze(body.split("\n")[0]))
            scores[n] = sum(1 + (t in heading) for t in terms if t in words)
        ranked = sorted(scores, key=lambda n: (-scores[n], n))
        return [n for n in ranked if scores[n] > 0]
