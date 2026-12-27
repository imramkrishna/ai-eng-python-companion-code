"""Scripted replies standing in for a real model in the memory demos."""

import json
import re

DURABLE = re.compile(r"\b(I work|I prefer|always give|remember)\b", re.I)
VERBS = {"i work": "Works", "i prefer": "Prefers", "always give": "Prefers"}


def third_person(match: re.Match) -> str:
    return VERBS.get(match.group(0).lower(), match.group(0))


def responder(messages):
    system, last = str(messages[0].content), str(messages[-1].content)
    if system.startswith("EXTRACT"):
        found = [s for s in re.split(r"(?<=[.!])\s+", last) if DURABLE.search(s)]
        return json.dumps([{"text": DURABLE.sub(third_person, s)} for s in found])
    if system.startswith("SUMMARIZE"):
        n = sum(line.startswith(("human:", "ai:")) for line in last.splitlines())
        return f"Summary of {n} earlier messages about Dharan air."
    known = system.split("\n- ")[1:]
    return f"(reply with {len(known)} memories: {'; '.join(known) or 'none'})"
