"""Chronological model selection and one-time held-out burst evaluation."""

from dataclasses import dataclass
import math
from statistics import fmean
from typing import Mapping, Sequence

from simulator.baselines import ExponentialBurstBaseline
from simulator.benchmark import PredictionBenchmarkRow
from simulator.features import _validated_number
from simulator.ml_predictor import MLBurstPredictor


ML_MODEL_TYPES = ("linear_regression", "random_forest")
EMA_ALPHA_CANDIDATES = tuple(index / 10 for index in range(1, 11))


@dataclass(frozen=True)
class SequenceSplits:
    train: dict[str, list[float]]
    validation: dict[str, list[float]]
    test: dict[str, list[float]]
    excluded_task_count: int


@dataclass(frozen=True)
class EvaluationReport:
    rows: tuple[PredictionBenchmarkRow, ...]
    selected_ml_model: str
    selected_ema_alpha: float
    eligible_task_count: int
    excluded_task_count: int


def split_burst_sequences(
    sequences: Mapping[str, Sequence[float]],
) -> SequenceSplits:
    """Split each eligible task chronologically into 60/20/20 segments."""
    train: dict[str, list[float]] = {}
    validation: dict[str, list[float]] = {}
    test: dict[str, list[float]] = {}
    excluded = 0

    for task_id, sequence in sequences.items():
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task IDs must be non-empty strings")
        values = [
            _validated_number("burst duration", value, minimum=0.0)
            for value in sequence
        ]
        if any(value == 0.0 for value in values):
            raise ValueError("burst durations must be greater than zero")
        if len(values) < 4:
            excluded += 1
            continue

        train_end = int(len(values) * 0.6)
        validation_end = int(len(values) * 0.8)
        if train_end < 2 or validation_end <= train_end or validation_end >= len(values):
            excluded += 1
            continue
        train[task_id] = values[:train_end]
        validation[task_id] = values[train_end:validation_end]
        test[task_id] = values[validation_end:]

    if not train:
        raise ValueError("at least one task with four or more bursts is required")
    return SequenceSplits(train, validation, test, excluded)


def _score_sequential(
    predictor: object,
    initial_histories: Mapping[str, Sequence[float]],
    targets_by_task: Mapping[str, Sequence[float]],
) -> tuple[float, float, int]:
    actual_values: list[float] = []
    predicted_values: list[float] = []
    if set(initial_histories) != set(targets_by_task):
        raise ValueError("initial histories and target tasks must match")

    for task_id, targets in targets_by_task.items():
        history = list(initial_histories[task_id])
        for target in targets:
            actual = _validated_number("target burst", target, minimum=0.0)
            if actual == 0.0:
                raise ValueError("target burst must be greater than zero")
            prediction = float(predictor.predict(history))
            if not math.isfinite(prediction) or prediction <= 0.0:
                raise ValueError("predictor must return a finite positive duration")
            actual_values.append(actual)
            predicted_values.append(prediction)
            history.append(actual)

    if not actual_values:
        raise ValueError("evaluation requires at least one held-out burst")
    mae = fmean(abs(actual - predicted) for actual, predicted in zip(actual_values, predicted_values))
    rmse = math.sqrt(
        fmean((actual - predicted) ** 2 for actual, predicted in zip(actual_values, predicted_values))
    )
    return mae, rmse, len(actual_values)


def evaluate_burst_sequences(
    sequences: Mapping[str, Sequence[float]],
    *,
    workload_id: str = "input",
) -> EvaluationReport:
    """Select ML family and EMA alpha on validation, then test selected methods."""
    if not isinstance(workload_id, str) or not workload_id.strip():
        raise ValueError("workload_id must be a non-empty string")
    splits = split_burst_sequences(sequences)
    validation_rows: list[PredictionBenchmarkRow] = []
    fitted_models: dict[str, MLBurstPredictor] = {}
    validation_mae_by_model: dict[str, float] = {}

    for model_type in ML_MODEL_TYPES:
        model = MLBurstPredictor(model_type=model_type)
        model.train(list(splits.train.values()))
        mae, rmse, count = _score_sequential(
            model, splits.train, splits.validation
        )
        fitted_models[model_type] = model
        validation_mae_by_model[model_type] = mae
        validation_rows.append(
            PredictionBenchmarkRow(
                workload_id,
                model_type,
                "validation",
                count,
                mae,
                rmse,
            )
        )

    initial_prediction = fmean(
        sequence[0] for sequence in splits.train.values()
    )
    selected_ema: ExponentialBurstBaseline | None = None
    selected_ema_alpha = EMA_ALPHA_CANDIDATES[0]
    selected_ema_mae = math.inf
    selected_ema_rmse = math.inf
    validation_count = 0
    for alpha in EMA_ALPHA_CANDIDATES:
        candidate = ExponentialBurstBaseline(
            alpha=alpha, initial_prediction=initial_prediction
        )
        mae, rmse, count = _score_sequential(
            candidate, splits.train, splits.validation
        )
        if mae < selected_ema_mae:
            selected_ema = candidate
            selected_ema_alpha = alpha
            selected_ema_mae = mae
            selected_ema_rmse = rmse
            validation_count = count
    if selected_ema is None:
        raise RuntimeError("EMA validation did not select a candidate")

    validation_rows.append(
        PredictionBenchmarkRow(
            workload_id,
            f"ema_alpha_{selected_ema_alpha:.1f}",
            "validation",
            validation_count,
            selected_ema_mae,
            selected_ema_rmse,
        )
    )

    selected_ml_model = min(
        ML_MODEL_TYPES, key=lambda model_type: validation_mae_by_model[model_type]
    )
    test_histories = {
        task_id: splits.train[task_id] + splits.validation[task_id]
        for task_id in splits.train
    }
    test_rows: list[PredictionBenchmarkRow] = []
    for model_type, predictor in (
        (selected_ml_model, fitted_models[selected_ml_model]),
        (f"ema_alpha_{selected_ema_alpha:.1f}", selected_ema),
    ):
        mae, rmse, count = _score_sequential(
            predictor, test_histories, splits.test
        )
        test_rows.append(
            PredictionBenchmarkRow(
                workload_id, model_type, "test", count, mae, rmse
            )
        )

    return EvaluationReport(
        rows=tuple(validation_rows + test_rows),
        selected_ml_model=selected_ml_model,
        selected_ema_alpha=selected_ema_alpha,
        eligible_task_count=len(splits.train),
        excluded_task_count=splits.excluded_task_count,
    )
