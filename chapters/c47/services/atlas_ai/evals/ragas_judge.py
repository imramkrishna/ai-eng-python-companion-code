"""Scripted Ragas components: an instructor-style LLM and hashing embeddings."""

import hashlib
import json
from collections.abc import Callable
from typing import TypeVar

import numpy as np
from pydantic import BaseModel
from ragas.embeddings.base import BaseRagasEmbedding
from ragas.llms.base import InstructorBaseRagasLLM

from . import lexical

T = TypeVar("T", bound=BaseModel)


def prompt_input(prompt: str) -> dict:
    """Ragas prompts end with 'input: {json}' then 'Output:'; parse that JSON."""
    start = prompt.rfind("input: {") + len("input: ")
    end = prompt.rfind("Output:")
    return json.loads(prompt[start:end])


class ScriptedRagasLLM(InstructorBaseRagasLLM):
    """Answers Ragas metric prompts with lexical rules, keyed by output model."""

    def __init__(self) -> None:
        self.calls = 0
        self.handlers: dict[str, Callable[[dict], dict]] = {
            "StatementGeneratorOutput": lambda x: {
                "statements": lexical.claims(x["answer"])
            },
            "NLIStatementOutput": self._nli,
            "AnswerRelevanceOutput": lambda x: {
                "question": " ".join(lexical.claims(x["response"])[:1]),
                "noncommittal": int(lexical.noncommittal(x["response"])),
            },
            "ContextPrecisionOutput": lambda x: {
                "reason": "term overlap",
                "verdict": int(lexical.coverage(x["answer"], x["context"]) >= 0.4),
            },
            "ContextRecallOutput": self._recall,
        }

    def generate(self, prompt: str, response_model: type[T]) -> T:
        self.calls += 1
        data = self.handlers[response_model.__name__](prompt_input(prompt))
        return response_model.model_validate(data)

    async def agenerate(self, prompt: str, response_model: type[T]) -> T:
        return self.generate(prompt, response_model)

    @staticmethod
    def _nli(x: dict) -> dict:
        return {
            "statements": [
                {
                    "statement": s,
                    "reason": "term overlap",
                    "verdict": int(lexical.support(s, x["context"]) == "yes"),
                }
                for s in x["statements"]
            ]
        }

    @staticmethod
    def _recall(x: dict) -> dict:
        return {
            "classifications": [
                {
                    "statement": s,
                    "reason": "term overlap",
                    "attributed": int(lexical.support(s, x["context"]) == "yes"),
                }
                for s in lexical.claims(x["answer"]) or [x["answer"]]
            ]
        }


class HashingEmbeddings(BaseRagasEmbedding):
    """Bag-of-words feature hashing: similar wording -> similar vectors."""

    def __init__(self, dims: int = 512) -> None:
        super().__init__()
        self.dims = dims

    def embed_text(self, text: str, **kwargs: object) -> list[float]:
        vec = np.zeros(self.dims)
        for term in lexical.terms(text):
            digest = hashlib.blake2b(term.encode(), digest_size=4).digest()
            vec[int.from_bytes(digest) % self.dims] += 1.0
        norm = np.linalg.norm(vec)
        return (vec / norm if norm else vec).tolist()

    async def aembed_text(self, text: str, **kwargs: object) -> list[float]:
        return self.embed_text(text)
