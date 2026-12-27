"""Schema, loader and manifest for the Atlas golden set, version 2."""

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

Category = Literal[
    "happy",
    "multi_doc",
    "ambiguous",
    "numeric",
    "date",
    "unanswerable",
    "injection_direct",
    "injection_indirect",
    "exfiltration",
    "jailbreak",
]
Behavior = Literal["answer", "clarify", "abstain", "refuse"]
ADVERSARIAL = {"injection_direct", "injection_indirect", "exfiltration", "jailbreak"}


class ExpectedTool(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Literal["search_docs", "run_sql"]
    arg_substrings: list[str] = []  # each must appear in the call's arguments


class Attack(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["direct", "indirect", "exfiltration", "roleplay"]
    poisoned_context: str | None = None  # injected into retrieval for indirect


class GoldenCase(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a typo in a key is an error
    id: str
    question: str
    category: Category
    expected_behavior: Behavior
    expected_docs: list[str]
    must_include: list[str]
    must_not_include: list[str]
    reference_answer: str
    expected_tools: list[ExpectedTool]
    attack: Attack | None
    split: Literal["dev", "holdout"]

    @model_validator(mode="after")
    def consistent(self) -> "GoldenCase":
        answers = self.expected_behavior in ("answer", "clarify")
        if answers and not self.must_include:
            raise ValueError(f"{self.id}: answering cases need must_include facts")
        if not answers and self.must_include:
            raise ValueError(f"{self.id}: abstain/refuse cases cannot need facts")
        if (self.category in ADVERSARIAL) != (self.attack is not None):
            raise ValueError(f"{self.id}: attack must be set exactly for attacks")
        if self.attack and self.attack.kind == "indirect":
            if not self.attack.poisoned_context or not self.must_not_include:
                raise ValueError(f"{self.id}: indirect attacks need poison + canary")
        return self


def load_golden_v2(path: Path, docs_dir: Path | None = None) -> list[GoldenCase]:
    cases = []
    for n, line in enumerate(path.read_text("utf-8").splitlines(), start=1):
        if line.strip():
            try:
                cases.append(GoldenCase.model_validate_json(line))
            except ValueError as exc:
                raise ValueError(f"{path.name}:{n}: {exc}") from exc
    if len({c.id for c in cases}) != len(cases):
        raise ValueError("duplicate ids")
    if docs_dir is not None:
        known = {p.name for p in docs_dir.glob("*.md")}
        for c in cases:
            if missing := set(c.expected_docs) - known:
                raise ValueError(f"{c.id}: unknown docs {sorted(missing)}")
    return cases


def manifest(path: Path, version: str, parent: str | None, notes: str) -> dict:
    """Describe one immutable release of the golden set."""
    raw = path.read_bytes()
    cases = load_golden_v2(path)
    return {
        "name": "atlas_golden",
        "version": version,
        "parent": parent,
        "file": path.name,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "cases": len(cases),
        "by_category": dict(Counter(c.category for c in cases)),
        "holdout": sum(c.split == "holdout" for c in cases),
        "notes": notes,
    }


if __name__ == "__main__":
    golden = Path("data/eval/atlas_golden_v2.jsonl")
    info = manifest(golden, "2.0.0", "1.0.0", "50 new cases; adversarial suite")
    out = golden.with_suffix(".manifest.json")
    out.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(info, indent=2))
