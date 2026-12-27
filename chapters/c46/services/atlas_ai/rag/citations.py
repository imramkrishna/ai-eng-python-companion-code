"""Inline citations: check every claim, renumber for display, render footnotes."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from .bm25 import analyze
from .retrieve import RetrievedChunk

MARKER = re.compile(r"\[(\d+)\]")
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")


@dataclass(frozen=True)
class Claim:
    text: str  # the sentence without its markers
    cites: tuple[int, ...]  # source numbers as written, e.g. (1, 3)


@dataclass
class CitationReport:
    claims: list[Claim]
    uncited: list[str] = field(default_factory=list)
    invalid: list[int] = field(default_factory=list)  # numbers with no source
    unsupported: list[tuple[str, int]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not (self.uncited or self.invalid or self.unsupported)


def strip_markers(sentence: str) -> str:
    """'Leave is 18 days [1].' -> 'Leave is 18 days.'"""
    return re.sub(r"\s+(?=[.,;:!?])", "", MARKER.sub("", sentence)).strip()


def split_claims(answer: str) -> list[Claim]:
    claims = []
    for sentence in SENTENCE.split(answer.strip()):
        cites = tuple(int(n) for n in MARKER.findall(sentence))
        text = strip_markers(sentence)
        if text:
            claims.append(Claim(text, cites))
    return claims


def support(claim: str, chunk: RetrievedChunk) -> float:
    """Share of the claim's content words found in the cited chunk (0..1)."""
    words = set(analyze(claim))
    return len(words & set(analyze(chunk.content))) / len(words) if words else 1.0


def check_citations(
    answer: str, chunks: Sequence[RetrievedChunk], min_support: float = 0.6
) -> CitationReport:
    """Every sentence must cite a real source that shares most of its words."""
    report = CitationReport(split_claims(answer))
    for claim in report.claims:
        if not claim.cites:
            report.uncited.append(claim.text)
        for n in claim.cites:
            if not 1 <= n <= len(chunks):
                report.invalid.append(n)
            elif support(claim.text, chunks[n - 1]) < min_support:
                report.unsupported.append((claim.text, n))
    return report


def renumber(
    answer: str, chunks: Sequence[RetrievedChunk]
) -> tuple[str, list[RetrievedChunk]]:
    """Number sources 1, 2, 3 in order of first citation; drop uncited and invalid."""
    order: dict[int, int] = {}  # old number -> new number
    for n in (int(m) for m in MARKER.findall(answer)):
        if 1 <= n <= len(chunks) and n not in order:
            order[n] = len(order) + 1

    def swap(match: re.Match[str]) -> str:
        new = order.get(int(match.group(1)))
        return f"[{new}]" if new else ""  # an invalid marker is removed

    text = MARKER.sub(swap, answer)
    text = re.sub(r" +(?=[.,;:])", "", text)  # tidy the gap a removed marker left
    return text, [chunks[old - 1] for old in order]


def render_markdown(answer: str, cited: Sequence[RetrievedChunk]) -> str:
    """Answer text plus a numbered source list linking to document and chunk."""
    lines = [answer, ""]
    for n, c in enumerate(cited, start=1):
        section = c.metadata.get("section") or c.content.split("\n")[0].split(" > ")[-1]
        link = f"/documents/{c.document_id}#chunk-{c.chunk_index}"
        lines.append(f"[{n}] [{c.metadata.get('source')} > {section}]({link})")
    return "\n".join(lines)
