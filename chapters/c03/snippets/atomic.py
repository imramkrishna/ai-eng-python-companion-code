"""Write a file so readers never see a half-finished version."""

import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TextIO


@contextmanager
def atomic_write(path: Path, encoding: str = "utf-8") -> Iterator[TextIO]:
    """Yield a temp file next to `path`; replace `path` only if the block succeeds."""
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding=encoding) as f:
            yield f  # the body of the `with` block runs here
        tmp.replace(path)  # atomic rename on POSIX and Windows
    except BaseException:
        tmp.unlink(missing_ok=True)  # failed: discard the partial file
        raise
