"""LLM-as-judge for groundedness: rubric prompt in, structured verdict out."""

from typing import Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from pydantic import BaseModel, Field

JUDGE_SYSTEM = """\
You grade answers from Atlas, an assistant for Pulse Labs internal documents.
Decide whether every factual claim in <answer> is supported by <context>.

Rubric:
- grounded: every claim is stated in, or directly follows from, the context.
- partial: the main claim is supported, but at least one detail is not.
- ungrounded: the main claim is missing from or contradicts the context.
An answer that says it does not know is grounded if the context lacks the answer.
Judge support only, not style or length. A longer answer is not a better answer.
First list unsupported claims, then give the label."""

JUDGE_USER = """\
<question>{question}</question>
<context>
{context}
</context>
<answer>{answer}</answer>"""

Label = Literal["grounded", "partial", "ungrounded"]


class Verdict(BaseModel):
    unsupported_claims: list[str] = Field(
        description="Claims in the answer that the context does not support"
    )
    reasoning: str = Field(description="One or two sentences explaining the label")
    label: Label


PROMPT = ChatPromptTemplate.from_messages(
    [("system", JUDGE_SYSTEM), ("human", JUDGE_USER)]
)


def make_judge(model: BaseChatModel) -> Runnable:
    """prompt -> model -> Verdict. Use temperature 0 and a pinned model id."""
    return PROMPT | model.with_structured_output(Verdict, method="json_schema")


def judge_groundedness(
    judge: Runnable, question: str, context: str, answer: str
) -> Verdict:
    return judge.invoke({"question": question, "context": context, "answer": answer})
