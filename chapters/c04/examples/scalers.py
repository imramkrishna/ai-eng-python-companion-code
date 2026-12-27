import statistics
from collections.abc import Sequence
from typing import Self


class Scaler:
    """Learn parameters with fit(), apply them with transform()."""

    def __init__(self) -> None:
        self.fitted = False

    def fit(self, values: Sequence[float]) -> Self:
        raise NotImplementedError

    def transform(self, values: Sequence[float]) -> list[float]:
        raise NotImplementedError

    def fit_transform(self, values: Sequence[float]) -> list[float]:
        # shared behavior: written once, inherited by every subclass
        return self.fit(values).transform(values)

    def _check_fitted(self) -> None:
        if not self.fitted:
            raise RuntimeError(f"{type(self).__name__} is not fitted; call fit()")


class MinMaxScaler(Scaler):
    def __init__(self, low: float = 0.0, high: float = 1.0) -> None:
        super().__init__()  # let the base class set up its own state
        self.low, self.high = low, high

    def fit(self, values: Sequence[float]) -> Self:
        self.min_, self.max_ = min(values), max(values)
        self.fitted = True
        return self

    def transform(self, values: Sequence[float]) -> list[float]:
        self._check_fitted()
        span = (self.max_ - self.min_) or 1.0  # constant input: avoid division by 0
        scale = (self.high - self.low) / span
        return [self.low + (v - self.min_) * scale for v in values]


class ZScoreScaler(Scaler):
    def fit(self, values: Sequence[float]) -> Self:
        self.mean_ = statistics.fmean(values)
        self.std_ = statistics.pstdev(values) or 1.0
        self.fitted = True
        return self

    def transform(self, values: Sequence[float]) -> list[float]:
        self._check_fitted()
        return [(v - self.mean_) / self.std_ for v in values]
