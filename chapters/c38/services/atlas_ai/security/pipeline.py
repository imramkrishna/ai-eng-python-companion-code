"""Atlas's answer path with every guard in place."""

import secrets
from collections.abc import Callable
from dataclasses import dataclass, field

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from .audit import audit, fingerprint
from .budget import Budget
from .guards import check_output, scan_for_injection
from .pii import redact
from .render import render_answer
from .spotlight import normalize_untrusted, spotlight, system_rules

REFUSAL = "I can't help with that request."
Retriever = Callable[[str, int], list[str]]  # (question, owner_id) -> chunks


@dataclass
class GuardedAnswer:
    text: str
    html: str
    blocked: bool = False
    flags: list[str] = field(default_factory=list)


def guarded_answer(
    question: str,
    owner_id: int,
    *,
    retriever: Retriever,
    model: BaseChatModel,
    budget: Budget | None = None,
) -> GuardedAnswer:
    if budget is not None:
        budget.check_request(owner_id)  # raises BudgetExceeded -> HTTP 429
    flags: list[str] = []

    # 1. Direct injection: the user's own message
    verdict = scan_for_injection(question)
    if not verdict.allowed:
        audit("input_blocked", user_id=owner_id, reasons=verdict.reasons,
              prompt=fingerprint(question))  # fmt: skip
        return GuardedAnswer(REFUSAL, render_answer(REFUSAL), True, verdict.reasons)
    question, kinds = redact(question)  # PII never reaches the provider
    flags += [f"input_redacted:{k}" for k in kinds]

    # 2. Indirect injection: quarantine suspicious retrieved chunks
    sources = []
    for chunk in retriever(question, owner_id):
        clean = normalize_untrusted(chunk)
        if clean != chunk:
            flags.append("hidden_content_removed")
        check = scan_for_injection(clean)
        if check.allowed:
            sources.append(clean)
        else:
            flags += [f"quarantined:{r}" for r in check.reasons]

    # 3. Spotlighted prompt with a canary to detect system prompt leaks
    canary = f"canary-{secrets.token_hex(6)}"
    block, boundary = spotlight(sources)
    messages = [
        SystemMessage(system_rules(boundary, canary)),
        HumanMessage(f"Sources:\n{block}\n\nQuestion: {question}"),
    ]
    reply = model.invoke(messages)
    if budget is not None:
        usage = reply.usage_metadata or {}
        budget.record_tokens(owner_id, usage.get("total_tokens", 0))

    # 4. Output guard, then sanitizing renderer
    out = check_output(str(reply.content), canary)
    flags += out.reasons
    text = out.text if out.allowed else REFUSAL
    audit("answer", user_id=owner_id, prompt=fingerprint(question),
          sources=len(sources), blocked=not out.allowed, flags=flags)  # fmt: skip
    return GuardedAnswer(text, render_answer(text), not out.allowed, flags)
