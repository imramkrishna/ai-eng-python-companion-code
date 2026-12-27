from dataclasses import dataclass
from enum import Enum


class Mode(Enum):
    AUTO = "auto"  # read-only: run without asking
    APPROVE = "approve"  # side effect: a human approves each call
    DENY = "deny"


@dataclass(frozen=True)
class ToolPolicy:
    mode: Mode
    roles: frozenset[str]  # Atlas roles allowed to trigger the tool at all


POLICIES: dict[str, ToolPolicy] = {
    "search_documents": ToolPolicy(
        Mode.AUTO, frozenset({"viewer", "analyst", "admin"})
    ),
    "run_sql": ToolPolicy(Mode.AUTO, frozenset({"analyst", "admin"})),
    "save_report": ToolPolicy(Mode.APPROVE, frozenset({"analyst", "admin"})),
    "send_email": ToolPolicy(Mode.APPROVE, frozenset({"admin"})),
}


def decide(tool: str, role: str) -> Mode:
    """Allowlist: unknown tools and unauthorized roles are denied."""
    policy = POLICIES.get(tool)
    if policy is None or role not in policy.roles:
        return Mode.DENY
    return policy.mode
