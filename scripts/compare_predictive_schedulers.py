"""Compare classic schedulers with EMA-predictive SJF on one workload."""

import argparse
import csv
import math
from pathlib import Path
from statistics import fmean
from typing import Mapping, Sequence

from scripts.compare_schedulers import ALGORITHMS
from scripts.evaluate_bursts import load_burst_csv
from simulator.benchmark import SCHEDULER_BENCHMARK_COLUMNS
from simulator.predictive_scheduler import PredictiveSJF
from simulator.predictor import BurstPredictor
from simulator.scheduler import ScheduleResult, format_schedule_report
from simulator.workload import Workload, load_workload_csv


COMPARISON_COLUMNS = SCHEDULER_BENCHMARK_COLUMNS + (
    "prediction_mae_ms",
    "prediction_rmse_ms",
)


def compare_workload(
    workload: Workload,
    *,
    histories: Mapping[str, Sequence[float]] | None = None,
    round_robin_quantum: int = 2,
    alpha: float = 0.5,
    initial_prediction: float = 10.0,
    workload_id: str = "input",
) -> tuple[list[dict[str, str | int | float | None]], dict[str, ScheduleResult]]:
    """Return scheduler metrics and prediction errors for a shared workload."""
    histories = {} if histories is None else histories
    results: dict[str, ScheduleResult] = {}
    for name, factory in ALGORITHMS.items():
        results[name] = factory(round_robin_quantum).schedule(workload)

    predictor = BurstPredictor(alpha=alpha, initial_prediction=initial_prediction)
    predictive_sjf = PredictiveSJF(
        alpha=alpha, initial_prediction=initial_prediction
    )
    results["predictive_sjf"] = predictive_sjf.schedule(workload, histories)

    errors = [
        predictor.estimate(histories.get(process.pid, ())) - process.burst_time
        for process in workload.processes
    ]
    prediction_mae = fmean(abs(error) for error in errors) if errors else None
    prediction_rmse = (
        math.sqrt(fmean(error**2 for error in errors)) if errors else None
    )

    rows = []
    for name, result in results.items():
        is_predictive = name == "predictive_sjf"
        rows.append(
            {
                "workload_id": workload_id,
                "algorithm": name,
                "process_count": len(workload.processes),
                "average_waiting_ms": result.average_waiting_time,
                "average_turnaround_ms": result.average_turnaround_time,
                "average_response_ms": result.average_response_time,
                "prediction_mae_ms": prediction_mae if is_predictive else None,
                "prediction_rmse_ms": prediction_rmse if is_predictive else None,
            }
        )
    return rows, results


def write_rows(path: Path, rows: Sequence[Mapping[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COMPARISON_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload_csv", type=Path)
    parser.add_argument("output_csv", type=Path)
    parser.add_argument(
        "--history-csv",
        type=Path,
        help="optional prior-burst CSV with process_id,burst_ms columns",
    )
    parser.add_argument("--round-robin-quantum", type=int, default=2)
    parser.add_argument("--alpha", type=float, default=0.5)
    parser.add_argument("--initial-prediction", type=float, default=10.0)
    parser.add_argument("--workload-id", default="input")
    arguments = parser.parse_args()

    workload = load_workload_csv(arguments.workload_csv)
    histories = (
        load_burst_csv(arguments.history_csv)
        if arguments.history_csv is not None
        else {}
    )
    rows, results = compare_workload(
        workload,
        histories=histories,
        round_robin_quantum=arguments.round_robin_quantum,
        alpha=arguments.alpha,
        initial_prediction=arguments.initial_prediction,
        workload_id=arguments.workload_id,
    )
    write_rows(arguments.output_csv, rows)

    print(
        "Algorithm | Avg waiting (ms) | Avg turnaround (ms) | "
        "Avg response (ms) | Prediction MAE (ms) | Prediction RMSE (ms)"
    )
    for row in rows:
        print(
            f"{row['algorithm']} | {row['average_waiting_ms']} | "
            f"{row['average_turnaround_ms']} | {row['average_response_ms']} | "
            f"{row['prediction_mae_ms']} | {row['prediction_rmse_ms']}"
        )
    for name, result in results.items():
        print(f"\n{name}:\n{format_schedule_report(result)}")
    print(f"\nWrote {len(rows)} comparison rows to {arguments.output_csv}.")


if __name__ == "__main__":
    main()
