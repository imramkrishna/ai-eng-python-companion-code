from langchain_core.messages import AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import Runnable, RunnableLambda

from tests.fakes import scripted


class ProviderOverloaded(Exception):
    """Stand-in for openai.RateLimitError or a 529 from Anthropic."""


def flaky(name: str, failures: int) -> Runnable:
    """A fake model that fails `failures` times before answering."""
    calls = 0

    def call(prompt: str) -> AIMessage:
        nonlocal calls
        calls += 1
        if calls <= failures:
            print(f"  {name} attempt {calls}: overloaded")
            raise ProviderOverloaded("529 overloaded")
        print(f"  {name} attempt {calls}: ok")
        return AIMessage(f"Answer from {name}.")

    return RunnableLambda(call, name=name)


def with_policy(model: Runnable) -> Runnable:
    return model.with_retry(
        retry_if_exception_type=(ProviderOverloaded,),
        stop_after_attempt=3,
        wait_exponential_jitter=False,  # keep the demo fast; leave True in prod
    )


print("Case 1: transient failure, retry succeeds")
print((with_policy(flaky("primary", 2)) | StrOutputParser()).invoke("hi"))

print("Case 2: primary is down, fall back to a second provider")
resilient = with_policy(flaky("primary", 99)).with_fallbacks(
    [scripted("Answer from backup.")],
    exceptions_to_handle=(ProviderOverloaded,),
)
print((resilient | StrOutputParser()).invoke("hi"))
