"""Load Pulse Labs docs for owner 1 and an analyst's upload for owner 2."""

import re
from pathlib import Path

from services.atlas_ai.security.tenancy import tenant_connection

INSERT = """INSERT INTO chunks (document_id, owner_id, chunk_index, content, metadata)
VALUES (%s, %s, %s, %s, %s::jsonb)
ON CONFLICT (document_id, chunk_index) DO NOTHING"""


def sections(text: str) -> list[str]:
    """Split a markdown file on '## ' headings (Chapter 30 uses smarter chunks)."""
    return [s.strip() for s in re.split(r"\n(?=## )", text) if s.strip()]


def load(owner_id: int, files: list[Path], first_doc_id: int) -> int:
    count = 0
    with tenant_connection(owner_id) as conn:
        for doc_id, path in enumerate(files, start=first_doc_id):
            for i, chunk in enumerate(sections(path.read_text())):
                meta = f'{{"source": "{path.name}"}}'
                conn.execute(INSERT, (doc_id, owner_id, i, chunk, meta))
                count += 1
        conn.commit()
    return count


if __name__ == "__main__":
    docs = sorted(Path("data/docs").glob("*.md"))
    print("owner 1:", load(1, docs, first_doc_id=1), "chunks")
    upload = [Path("data/uploads/aq9-sensor-datasheet.md")]
    print("owner 2:", load(2, upload, first_doc_id=100), "chunks")
