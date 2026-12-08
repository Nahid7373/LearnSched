"""Compare Predictive SJF using independently generated prior-burst history."""

import math
import random
from dataclasses import dataclass
from statistics import fmean

from simulator.predictive_scheduler import PredictiveSJF
from simulator.predictor import BurstPredictor
from simulator.workload import Workload


@dataclass(frozen=True)
class ProcessBurstPrediction:
    process_id: str
    predicted_burst_ms: float
    actual_burst_ms: int


@dataclass(frozen=True)
class HistoryComparison:
    average_waiting_ms: float
    average_turnaround_ms: float
    average_response_ms: float
    prediction_mae_ms: float
    prediction_rmse_ms: float
    process_predictions: tuple[ProcessBurstPrediction, ...]


def generate_independent_histories(
    workload: Workload, *, seed: int = 4242
) -> dict[str, list[float]]:
    """Create 5-8 earlier bursts per process, independently of current bursts."""
    rng = random.Random(seed)
    histories: dict[str, list[float]] = {}
    for process in workload.processes:
        # This separate random stream defines a prior burst pattern without reading
        # the process's current burst, so changing that target cannot change history.
        typical_burst = rng.uniform(1.0, 20.0)
        history_length = rng.randint(5, 8)
        histories[process.pid] = [
            round(typical_burst * rng.uniform(0.8, 1.2), 2)
            for _ in range(history_length)
        ]
    return histories


def compare_predictive_sjf_with_history(
    workload: Workload,
    *,
    seed: int = 4242,
    alpha: float = 0.5,
    initial_prediction: float = 10.0,
) -> HistoryComparison:
    """Evaluate the same current jobs with separate synthetic burst histories."""
    histories = generate_independent_histories(workload, seed=seed)
    predictor = BurstPredictor(
        alpha=alpha, initial_prediction=initial_prediction
    )
    process_predictions = tuple(
        ProcessBurstPrediction(
            process_id=process.pid,
            predicted_burst_ms=predictor.estimate(histories[process.pid]),
            actual_burst_ms=process.burst_time,
        )
        for process in workload.processes
    )
    errors = [
        prediction.predicted_burst_ms - prediction.actual_burst_ms
        for prediction in process_predictions
    ]
    result = PredictiveSJF(
        alpha=alpha, initial_prediction=initial_prediction
    ).schedule(workload, histories)

    return HistoryComparison(
        average_waiting_ms=result.average_waiting_time,
        average_turnaround_ms=result.average_turnaround_time,
        average_response_ms=result.average_response_time,
        prediction_mae_ms=fmean(abs(error) for error in errors),
        prediction_rmse_ms=math.sqrt(fmean(error**2 for error in errors)),
        process_predictions=process_predictions,
    )


def print_history_comparison(comparison: HistoryComparison) -> None:
    """Print the additional scheduler row and its per-process predictions."""
    print("\nADDITIONAL SCHEDULER ROW - Predictive SJF (with history)")
    print(
        f"{'Algorithm':<34} | {'Waiting':>10} | {'Turnaround':>12} | "
        f"{'Response':>10} | {'Pred MAE':>10} | {'Pred RMSE':>10}"
    )
    print("-" * 108)
    print(
        f"{'Predictive SJF (with history)':<34} | "
        f"{comparison.average_waiting_ms:>10.2f} | "
        f"{comparison.average_turnaround_ms:>12.2f} | "
        f"{comparison.average_response_ms:>10.2f} | "
        f"{comparison.prediction_mae_ms:>10.2f} | "
        f"{comparison.prediction_rmse_ms:>10.2f}"
    )
    print("\nPer-process predicted vs actual burst (ms)")
    print(f"{'Process':<10} | {'Predicted':>10} | {'Actual':>10}")
    print("-" * 38)
    for prediction in comparison.process_predictions:
        print(
            f"{prediction.process_id:<10} | "
            f"{prediction.predicted_burst_ms:>10.2f} | "
            f"{prediction.actual_burst_ms:>10}"
        )
