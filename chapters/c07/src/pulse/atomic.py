"""Crash-safe file writes: write to a temporary file, then rename over the target."""

import os
import stat
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO


@contextmanager
def atomic_path(target: str | Path) -> Iterator[Path]:
    """Yield a temporary path next to `target`; move it into place on success.

    Use it with libraries that want a path, e.g. ``df.to_parquet(tmp)``.
    """
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Same directory => same file system, which is what makes os.replace atomic
    fd, tmp_name = tempfile.mkstemp(
        dir=target.parent, prefix=f".{target.name}.", suffix=".tmp"
    )
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        yield tmp
        with tmp.open("rb") as f:
            os.fsync(f.fileno())  # force the bytes to disk, not just the OS cache
        # mkstemp creates owner-only (0600) files; keep the old file's permissions
        mode = target.stat().st_mode if target.exists() else 0o644
        tmp.chmod(stat.S_IMODE(mode))
        os.replace(tmp, target)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


@contextmanager
def atomic_write(
    target: str | Path,
    mode: str = "w",
    encoding: str | None = "utf-8",
    newline: str | None = None,
) -> Iterator[IO]:
    """Open a file for writing; readers see the old or the new file, never half."""
    if "w" not in mode:
        raise ValueError(
            f"atomic_write needs a write mode like 'w' or 'wb', not {mode!r}"
        )
    if "b" in mode:
        encoding = None
    with (
        atomic_path(target) as tmp,
        tmp.open(mode, encoding=encoding, newline=newline) as f,
    ):
        yield f
