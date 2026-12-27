"""Load Pulse Labs markdown docs as LangChain Documents."""

from collections.abc import Iterator
from pathlib import Path

from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document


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
