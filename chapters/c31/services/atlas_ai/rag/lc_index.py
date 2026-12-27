"""Load, split and index Pulse Labs docs with LangChain components."""

from collections.abc import Iterator
from pathlib import Path

from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore, VectorStore
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)


class MarkdownDirectoryLoader(BaseLoader):
    """Yield one Document per markdown file in a directory."""

    def __init__(self, directory: Path | str, pattern: str = "*.md") -> None:
        self.directory = Path(directory)
        self.pattern = pattern

    def lazy_load(self) -> Iterator[Document]:
        for path in sorted(self.directory.glob(self.pattern)):
            text = path.read_text(encoding="utf-8")
            title = text.splitlines()[0].lstrip("# ").strip() if text else path.stem
            yield Document(
                page_content=text,
                metadata={"source": path.name, "title": title},
            )


def split_markdown(
    docs: list[Document], chunk_size: int = 800, chunk_overlap: int = 100
) -> list[Document]:
    """Split on headings first, then by size; number chunks per document."""
    by_heading = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "h1"), ("##", "h2")], strip_headers=False
    )
    by_size = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )
    chunks: list[Document] = []
    for doc in docs:
        sections = by_heading.split_text(doc.page_content)
        for section in sections:
            section.metadata |= doc.metadata
        pieces = by_size.split_documents(sections)
        for index, piece in enumerate(pieces):
            piece.metadata["chunk_index"] = index
            piece.id = f"{doc.metadata['source']}:{index}"
        chunks.extend(pieces)
    return chunks


def build_memory_store(chunks: list[Document], embeddings: Embeddings) -> VectorStore:
    """An in-process vector store: perfect for tests and notebooks."""
    store = InMemoryVectorStore(embedding=embeddings)
    store.add_documents(chunks)
    return store
