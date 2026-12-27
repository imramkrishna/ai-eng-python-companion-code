import time
from types import TracebackType
from typing import Self


class Stopwatch:
    """Time a block of code: `with Stopwatch("load") as sw: ...`."""

    def __init__(self, label: str) -> None:
        self.label = label
        self.elapsed: float | None = None

    def __enter__(self) -> Self:
        self._start = time.perf_counter()
        return self  # this is what `as sw` binds to

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> bool:
        self.elapsed = time.perf_counter() - self._start
        status = "failed" if exc_type else "ok"
        print(f"[{self.label}] {status} in {self.elapsed * 1000:.1f} ms")
        return False  # never swallow the exception
