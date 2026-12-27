"""Four ways to cut a document into retrievable chunks."""

import re
from dataclasses import dataclass, field

import numpy as np
from langchain_core.embeddings import Embeddings


@dataclass(frozen=True)
class Chunk:
    content: str
    chunk_index: int
    metadata: dict = field(default_factory=dict)


def fixed_size_chunks(text: str, size: int = 800, overlap: int = 100) -> list[Chunk]:
    """Slide a window of `size` characters, stepping `size - overlap`."""
    if not 0 <= overlap < size:
        raise ValueError("overlap must be in [0, size)")
    step = size - overlap
    pieces = [text[start : start + size] for start in range(0, len(text), step)]
    # Drop a final sliver that lies entirely inside the previous window.
    if len(pieces) > 1 and len(pieces[-1]) <= overlap:
        pieces.pop()
    return [Chunk(p.strip(), i) for i, p in enumerate(pieces) if p.strip()]


SEPARATORS = ("\n\n", "\n", ". ", " ")


def _split(text: str, size: int, separators: tuple[str, ...]) -> list[str]:
    """Split on the coarsest separator, recursing into pieces that are too big."""
    if len(text) <= size:
        return [text]
    if not separators:  # no boundary left: hard cut
        return [text[i : i + size] for i in range(0, len(text), size)]
    sep, finer = separators[0], separators[1:]
    pieces: list[str] = []
    for part in text.split(sep):
        if len(part) > size:
            pieces.extend(_split(part, size, finer))
        elif part:
            pieces.append(part + sep)  # keep the separator with its text
    return pieces


def _merge(pieces: list[str], size: int) -> list[str]:
    """Greedily pack small pieces into chunks of at most `size` characters."""
    chunks, current = [], ""
    for piece in pieces:
        if current and len(current) + len(piece) > size:
            chunks.append(current.strip())
            current = ""
        current += piece
    if current.strip():
        chunks.append(current.strip())
    return chunks


def recursive_chunks(text: str, size: int = 800) -> list[Chunk]:
    """Respect paragraphs, then lines, then sentences, then words."""
    merged = _merge(_split(text, size, SEPARATORS), size)
    return [Chunk(c, i) for i, c in enumerate(merged)]


HEADING = re.compile(r"^(#{1,3})\s+(.+?)\s*$")


def markdown_chunks(text: str, max_size: int = 1200) -> list[Chunk]:
    """One chunk per heading section, prefixed with its heading path."""
    sections: list[tuple[list[str], list[str]]] = []
    path: list[str] = []
    lines: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence  # '# comment' inside code is not a heading
        match = None if in_fence else HEADING.match(line)
        if match:
            if lines:
                sections.append((path.copy(), lines))
            level = len(match.group(1))
            path = path[: level - 1] + [match.group(2)]
            lines = []
        else:
            lines.append(line)
    if lines:
        sections.append((path.copy(), lines))

    chunks: list[Chunk] = []
    for heading_path, body_lines in sections:
        body = "\n".join(body_lines).strip()
        if not body:
            continue
        breadcrumb = " > ".join(heading_path)
        for part in _merge(_split(body, max_size, SEPARATORS), max_size):
            chunks.append(
                Chunk(
                    f"{breadcrumb}\n\n{part}",
                    len(chunks),
                    {"headings": heading_path},
                )
            )
    return chunks


SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n{2,}")


def semantic_chunks(
    text: str,
    embeddings: Embeddings,
    percentile: float = 20,
    max_size: int = 1000,
    *,
    window: int = 0,
    min_size: int = 0,
) -> list[Chunk]:
    """Start a new chunk where adjacent sentences are least similar.

    window > 0 embeds each sentence together with `window` neighbors on each
    side, which smooths the similarity curve; min_size stops tiny fragments.
    """
    sentences = [s.strip() for s in SENTENCE_END.split(text) if s.strip()]
    if len(sentences) < 2:
        return [Chunk(text.strip(), 0)]
    groups = [
        " ".join(sentences[max(0, i - window) : i + window + 1])
        for i in range(len(sentences))
    ]
    vectors = np.array(embeddings.embed_documents(groups))
    similarity = np.sum(vectors[:-1] * vectors[1:], axis=1)  # unit vectors
    threshold = np.percentile(similarity, percentile)

    chunks, current = [], sentences[0]
    for sentence, sim in zip(sentences[1:], similarity):
        topic_shift = sim < threshold and len(current) >= min_size
        if topic_shift or len(current) + len(sentence) > max_size:
            chunks.append(current)
            current = sentence
        else:
            current += " " + sentence
    chunks.append(current)
    return [Chunk(c, i) for i, c in enumerate(chunks)]
