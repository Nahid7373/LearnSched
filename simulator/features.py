"""Leakage-safe features extracted only from previously observed bursts."""

import math
from numbers import Real
from typing import Sequence


FEATURE_NAMES = (
    "last_burst",
    "previous_burst",
    "third_last_burst",
    "fourth_last_burst",
    "exp_avg",
    "variance",
    "nice",
)


def _validated_number(name: str, value: Real, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a real number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    if minimum is not None and result < minimum:
        raise ValueError(f"{name} must be greater than or equal to {minimum}")
    return result


class BurstFeatureExtractor:
    """Create a stable feature vector from the latest observed history."""

    def __init__(self, window_size: int = 5, alpha: float = 0.5) -> None:
        if isinstance(window_size, bool) or not isinstance(window_size, int):
            raise TypeError("window_size must be an integer")
        if window_size <= 0:
            raise ValueError("window_size must be positive")
        self.window_size = window_size
        self.alpha = _validated_number("alpha", alpha, minimum=0.0)
        if self.alpha > 1.0:
            raise ValueError("alpha must be at most 1.0")

    def extract_features(
        self, history: Sequence[Real], nice: Real = 0
    ) -> dict[str, float]:
        values = [
            _validated_number("burst duration", value, minimum=0.0)
            for value in history
        ]
        if any(value == 0.0 for value in values):
            raise ValueError("burst durations must be greater than zero")
        priority_hint = _validated_number("nice", nice)
        window = values[-self.window_size :]

        recent = list(reversed(window[-4:]))
        recent.extend([0.0] * (4 - len(recent)))
        exponential_average = 0.0
        for value in window:
            exponential_average = (
                self.alpha * value + (1.0 - self.alpha) * exponential_average
            )
        mean = sum(window) / len(window) if window else 0.0
        variance = sum((value - mean) ** 2 for value in window) / len(window) if len(window) > 1 else 0.0
        return {
            "last_burst": recent[0],
            "previous_burst": recent[1],
            "third_last_burst": recent[2],
            "fourth_last_burst": recent[3],
            "exp_avg": exponential_average,
            "variance": variance,
            "nice": priority_hint,
        }

    def feature_vector(self, history: Sequence[Real], nice: Real = 0) -> list[float]:
        """Return features in the public, fixed ``FEATURE_NAMES`` order."""
        features = self.extract_features(history, nice=nice)
        return [features[name] for name in FEATURE_NAMES]
