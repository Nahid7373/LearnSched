"""Simple history-based CPU burst prediction baselines."""

import math
from numbers import Real
from typing import Sequence

from simulator.features import _validated_number


class ExponentialBurstBaseline:
    """Predict with exponential averaging over observed history."""

    def __init__(self, alpha: float = 0.5, initial_prediction: float = 10.0) -> None:
        self.alpha = _validated_number("alpha", alpha, minimum=0.0)
        if self.alpha > 1.0:
            raise ValueError("alpha must be at most 1.0")
        self.initial_prediction = _validated_number(
            "initial_prediction", initial_prediction, minimum=0.0
        )
        if self.initial_prediction == 0.0:
            raise ValueError("initial_prediction must be greater than zero")

    def predict(self, history: Sequence[Real], nice: Real = 0) -> float:
        prediction = self.initial_prediction
        for burst in history:
            actual = _validated_number("burst duration", burst, minimum=0.0)
            if actual == 0.0:
                raise ValueError("burst durations must be greater than zero")
            prediction = self.alpha * actual + (1.0 - self.alpha) * prediction
        if not math.isfinite(prediction) or prediction <= 0:
            raise ValueError("EMA produced an invalid burst prediction")
        return prediction
