"""Exponential-moving-average CPU burst prediction."""

import math
from numbers import Real
from typing import Sequence


def _positive_duration(value: Real, name: str = "burst duration") -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a real number")
    duration = float(value)
    if not math.isfinite(duration) or duration <= 0.0:
        raise ValueError(f"{name} must be finite and greater than zero")
    return duration


class BurstPredictor:
    """EMA predictor using ``next = alpha * actual + (1-alpha) * previous``."""

    def __init__(self, alpha: float = 0.5, initial_prediction: float = 10.0) -> None:
        if isinstance(alpha, bool) or not isinstance(alpha, Real):
            raise TypeError("alpha must be a real number")
        self.alpha = float(alpha)
        if not math.isfinite(self.alpha) or not 0.0 <= self.alpha <= 1.0:
            raise ValueError("alpha must be finite and between 0 and 1")
        self.initial_prediction = _positive_duration(
            initial_prediction, "initial_prediction"
        )
        self.prediction = self.initial_prediction

    def predict(self) -> float:
        """Return the current prediction."""
        return self.prediction

    def update(self, actual_burst: Real) -> float:
        """Incorporate one observed burst and return the updated prediction."""
        actual = _positive_duration(actual_burst)
        self.prediction = (
            self.alpha * actual + (1.0 - self.alpha) * self.prediction
        )
        return self.prediction

    def estimate(self, history: Sequence[Real]) -> float:
        """Return a fresh estimate from history without changing predictor state."""
        predictor = BurstPredictor(
            alpha=self.alpha,
            initial_prediction=self.initial_prediction,
        )
        for burst in history:
            predictor.update(burst)
        return predictor.predict()
