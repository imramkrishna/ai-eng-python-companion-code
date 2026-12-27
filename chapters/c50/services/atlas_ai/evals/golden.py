"""Load and validate the Atlas golden set."""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, model_validator

QuestionType = Literal["factual", "multi_doc", "unanswerable"]


class GoldenExample(BaseModel):
    id: str
    question: str
    expected_doc: str | list[str] | None
    must_include: list[str] = []
    reference_answer: str
    type: QuestionType

    @model_validator(mode="after")
    def docs_match_type(self) -> "GoldenExample":
        if self.type == "unanswerable" and self.expected_doc is not None:
            raise ValueError(f"{self.id}: unanswerable must have expected_doc null")
        if self.type == "multi_doc" and not isinstance(self.expected_doc, list):
            raise ValueError(f"{self.id}: multi_doc needs a list of docs")
        return self

    @property
    def relevant_docs(self) -> set[str]:
        """Expected documents as a set, whatever shape the JSON used."""
        if self.expected_doc is None:
            return set()
        if isinstance(self.expected_doc, str):
            return {self.expected_doc}
        return set(self.expected_doc)


def load_golden(path: Path, docs_dir: Path | None = None) -> list[GoldenExample]:
    examples: list[GoldenExample] = []
    for line_no, line in enumerate(path.read_text("utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            examples.append(GoldenExample.model_validate_json(line))
        except ValueError as exc:
            raise ValueError(f"{path.name}:{line_no}: {exc}") from exc
    ids = [ex.id for ex in examples]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate ids in golden set")
    if docs_dir is not None:  # every expected doc must exist on disk
        known = {p.name for p in docs_dir.glob("*.md")}
        for ex in examples:
            missing = ex.relevant_docs - known
            if missing:
                raise ValueError(f"{ex.id}: unknown docs {sorted(missing)}")
    return examples
