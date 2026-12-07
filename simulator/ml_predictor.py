"""Linear-regression and random-forest CPU burst predictors."""

import math
from numbers import Real
from typing import Sequence

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

from simulator.features import BurstFeatureExtractor


class MLBurstPredictor:
    """Train on log burst durations and return predictions in input units."""

    def __init__(self, model_type: str = "linear_regression") -> None:
        if model_type == "linear_regression":
            self.model = LinearRegression()
            self.model_type = model_type
        elif model_type == "random_forest":
            self.model = RandomForestRegressor(
                n_estimators=100, random_state=42, n_jobs=1
            )
            self.model_type = model_type
        else:
            raise ValueError(
                "model_type must be 'linear_regression' or 'random_forest'"
            )
        self.extractor = BurstFeatureExtractor()
        self.is_trained = False
        self.log_target_bounds: tuple[float, float] | None = None
        self.target_duration_bounds: tuple[float, float] | None = None

    def train(
        self,
        sequences: Sequence[Sequence[Real]],
        nice_values: Sequence[Real] | None = None,
    ) -> None:
        """Fit examples whose features contain only bursts before the target."""
        if nice_values is not None and len(nice_values) != len(sequences):
            raise ValueError("nice_values must contain one value per sequence")

        features: list[list[float]] = []
        targets: list[float] = []
        target_durations: list[float] = []
        for sequence_index, sequence in enumerate(sequences):
            nice = nice_values[sequence_index] if nice_values is not None else 0
            history: list[float] = []
            for burst in sequence:
                target = self._positive_burst(burst)
                if history:
                    features.append(self.extractor.feature_vector(history, nice=nice))
                    targets.append(math.log(target))
                    target_durations.append(target)
                history.append(target)

        if not features:
            raise ValueError("training requires at least one sequence with two bursts")

        self.model.fit(np.asarray(features, dtype=float), np.asarray(targets, dtype=float))
        self.log_target_bounds = (min(targets), max(targets))
        self.target_duration_bounds = (
            min(target_durations),
            max(target_durations),
        )
        self.is_trained = True

    def predict(self, history: Sequence[Real], nice: Real = 0) -> float:
        if not self.is_trained:
            raise RuntimeError("predictor must be trained before prediction")
        feature_vector = self.extractor.feature_vector(history, nice=nice)
        predicted_log_burst = float(
            self.model.predict(np.asarray([feature_vector], dtype=float))[0]
        )
        if not math.isfinite(predicted_log_burst):
            raise ValueError("model returned a non-finite log burst prediction")
        if self.model_type == "linear_regression":
            if self.log_target_bounds is None:
                raise RuntimeError("linear predictor is missing its training target bounds")
            lower_bound, upper_bound = self.log_target_bounds
            predicted_log_burst = min(
                max(predicted_log_burst, lower_bound), upper_bound
            )
        try:
            prediction = math.exp(predicted_log_burst)
        except OverflowError as error:
            raise ValueError("predicted burst is too large to represent") from error
        if self.model_type == "linear_regression":
            if self.target_duration_bounds is None:
                raise RuntimeError("linear predictor is missing its training duration bounds")
            lower_bound, upper_bound = self.target_duration_bounds
            prediction = min(max(prediction, lower_bound), upper_bound)
        if not math.isfinite(prediction) or prediction <= 0.0:
            raise ValueError("model returned an invalid burst prediction")
        return prediction

    @staticmethod
    def _positive_burst(value: Real) -> float:
        if isinstance(value, bool) or not isinstance(value, Real):
            raise TypeError("burst durations must be real numbers")
        burst = float(value)
        if not math.isfinite(burst) or burst <= 0.0:
            raise ValueError("burst durations must be finite and greater than zero")
        return burst
