"""Typed row contracts for scheduler and burst-prediction benchmarks."""

from dataclasses import dataclass
import math


SCHEDULER_BENCHMARK_COLUMNS = (
    "workload_id",
    "algorithm",
    "process_count",
    "average_waiting_ms",
    "average_turnaround_ms",
    "average_response_ms",
)

PREDICTION_BENCHMARK_COLUMNS = (
    "workload_id",
    "model",
    "split",
    "sample_count",
    "mae_ms",
    "rmse_ms",
)

PREDICTION_SPLITS = frozenset({"validation", "test"})


def _validate_label(name: str, value: str) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    if not value.strip():
        raise ValueError(f"{name} must be non-empty")


def _validate_count(name: str, value: int, *, allow_zero: bool) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    minimum = 0 if allow_zero else 1
    if value < minimum:
        requirement = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{name} must be {requirement}")


def _validate_metric(name: str, value: float | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number or None")
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return result


@dataclass(frozen=True)
class SchedulerBenchmarkRow:
    """One algorithm's average scheduling metrics on one workload."""

    workload_id: str
    algorithm: str
    process_count: int
    average_waiting_ms: float | None
    average_turnaround_ms: float | None
    average_response_ms: float | None

    def __post_init__(self) -> None:
        _validate_label("workload_id", self.workload_id)
        _validate_label("algorithm", self.algorithm)
        _validate_count("process_count", self.process_count, allow_zero=True)

        metric_names = (
            "average_waiting_ms",
            "average_turnaround_ms",
            "average_response_ms",
        )
        for name in metric_names:
            object.__setattr__(self, name, _validate_metric(name, getattr(self, name)))

        metrics = tuple(getattr(self, name) for name in metric_names)
        if self.process_count == 0 and any(metric is not None for metric in metrics):
            raise ValueError("empty workloads must have None for all average metrics")
        if self.process_count > 0 and any(metric is None for metric in metrics):
            raise ValueError("non-empty workloads require all average metrics")

    def to_csv_row(self) -> dict[str, str | int | float | None]:
        return {
            "workload_id": self.workload_id,
            "algorithm": self.algorithm,
            "process_count": self.process_count,
            "average_waiting_ms": self.average_waiting_ms,
            "average_turnaround_ms": self.average_turnaround_ms,
            "average_response_ms": self.average_response_ms,
        }


@dataclass(frozen=True)
class PredictionBenchmarkRow:
    """One model's prediction errors on one workload and evaluation split."""

    workload_id: str
    model: str
    split: str
    sample_count: int
    mae_ms: float
    rmse_ms: float

    def __post_init__(self) -> None:
        _validate_label("workload_id", self.workload_id)
        _validate_label("model", self.model)
        _validate_label("split", self.split)
        if self.split not in PREDICTION_SPLITS:
            raise ValueError("split must be 'validation' or 'test'")
        _validate_count("sample_count", self.sample_count, allow_zero=False)

        mae = _validate_metric("mae_ms", self.mae_ms)
        rmse = _validate_metric("rmse_ms", self.rmse_ms)
        if mae is None or rmse is None:
            raise ValueError("MAE and RMSE are required")
        object.__setattr__(self, "mae_ms", mae)
        object.__setattr__(self, "rmse_ms", rmse)

    def to_csv_row(self) -> dict[str, str | int | float | None]:
        return {
            "workload_id": self.workload_id,
            "model": self.model,
            "split": self.split,
            "sample_count": self.sample_count,
            "mae_ms": self.mae_ms,
            "rmse_ms": self.rmse_ms,
        }
