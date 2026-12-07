"""Run the reproducible scheduler and burst-prediction demonstrations."""

import argparse
import csv
import math
from pathlib import Path

from scripts.compare_predictive_schedulers import (
    compare_workload as compare_predictive_workload,
    write_rows as write_scheduler_rows,
)
from scripts.evaluate_bursts import load_burst_csv, write_report
from scripts.generate_workload import write_workload_csv
from simulator.evaluation import EvaluationReport, evaluate_burst_sequences
from simulator.synthetic import generate_synthetic_workload


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PERF_DATASETS = {
    "cpu_active": Path("data/processed/perf_sched_workloads/cpu_active.csv"),
    "interactive": Path("data/processed/perf_sched_workloads/interactive.csv"),
}


def print_prediction_report(
    workload_id: str, report: EvaluationReport, output_path: Path
) -> None:
    display_workload = (
        workload_id.replace("linux-perf-", "")
        .replace("fresh-proc-capture", "fresh procfs capture")
        .replace("_", " ")
        .upper()
    )
    print(
        f"\nPREDICTION EVALUATION - {display_workload} "
        f"({report.eligible_task_count} eligible, "
        f"{report.excluded_task_count} excluded tasks)"
    )
    print(
        f"Validation selected {report.selected_ml_model.replace('_', ' ')} "
        f"and EMA alpha={report.selected_ema_alpha:.1f}."
    )
    print(
        f"{'Model':<23} | {'Split':<10} | {'Bursts':>6} | "
        f"{'MAE (ms)':>10} | {'RMSE (ms)':>10}"
    )
    print("-" * 75)
    for row in report.rows:
        if row.model.startswith("ema_alpha_"):
            model = f"EMA (alpha {row.model.rsplit('_', 1)[1]})"
        else:
            model = row.model.replace("_", " ").title()
        print(
            f"{model:<23} | {row.split:<10} | {row.sample_count:>6} | "
            f"{row.mae_ms:>10.3f} | {row.rmse_ms:>10.3f}"
        )
    print(f"CSV: {output_path}")


def load_perf_burst_sequences(path: Path) -> dict[str, list[float]]:
    """Load anonymized perf-sched bursts, ordered per task and converted to ms."""
    task_bursts: dict[str, list[tuple[int, float]]] = {}
    required_columns = {"tid", "seq_no", "burst_us"}

    with path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None or not required_columns.issubset(reader.fieldnames):
            raise ValueError(
                f"{path} must contain tid, seq_no, and burst_us columns"
            )

        for row_number, row in enumerate(reader, start=2):
            task_id = row["tid"]
            if task_id is None or not task_id.strip():
                raise ValueError(f"{path}, row {row_number}: tid must be non-empty")
            try:
                sequence_number = int(row["seq_no"])
                burst_us = float(row["burst_us"])
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"{path}, row {row_number}: seq_no and burst_us must be numeric"
                ) from error
            if sequence_number < 0:
                raise ValueError(
                    f"{path}, row {row_number}: seq_no must be non-negative"
                )
            if not math.isfinite(burst_us) or burst_us <= 0.0:
                raise ValueError(
                    f"{path}, row {row_number}: burst_us must be finite and positive"
                )
            task_bursts.setdefault(task_id, []).append(
                (sequence_number, burst_us / 1000.0)
            )

    if not task_bursts:
        raise ValueError(f"{path} contains no burst rows")

    sequences: dict[str, list[float]] = {}
    for index, task_id in enumerate(sorted(task_bursts), start=1):
        bursts = task_bursts[task_id]
        sequence_numbers = [sequence for sequence, _ in bursts]
        if len(sequence_numbers) != len(set(sequence_numbers)):
            raise ValueError(f"{path}: duplicate seq_no for task {task_id}")
        sequences[f"P{index:04d}"] = [
            burst_ms for _, burst_ms in sorted(bursts)
        ]
    return sequences


def run_all(project_root: Path = PROJECT_ROOT) -> Path:
    """Generate scheduler and prediction reports from bundled inputs."""
    output_dir = project_root / "results" / "run_all"
    output_dir.mkdir(parents=True, exist_ok=True)

    workload = generate_synthetic_workload(10, seed=42)
    workload_path = output_dir / "synthetic_scheduler_workload.csv"
    write_workload_csv(workload_path, workload)
    scheduler_rows, _ = compare_predictive_workload(
        workload, round_robin_quantum=4, workload_id="synthetic_seed_42"
    )
    scheduler_path = output_dir / "scheduler_metrics.csv"
    write_scheduler_rows(scheduler_path, scheduler_rows)

    algorithm_labels = {
        "fcfs": "FCFS",
        "sjf": "SJF",
        "srtf": "SRTF",
        "round_robin": "Round Robin",
        "priority": "Priority",
        "predictive_sjf": "Predictive SJF",
    }
    print("=" * 88)
    print("LEARNSCHED - COMPLETE DEMO")
    print("=" * 88)
    print(f"\n1. SCHEDULER COMPARISON - 10 synthetic processes (seed 42)")
    print("All scheduler metrics are in milliseconds.")
    print(
        f"{'Algorithm':<16} | {'Waiting':>10} | {'Turnaround':>12} | "
        f"{'Response':>10} | {'Pred MAE':>10} | {'Pred RMSE':>10}"
    )
    print("-" * 88)
    for row in scheduler_rows:
        algorithm = algorithm_labels[row["algorithm"]]
        prediction_mae = row["prediction_mae_ms"]
        prediction_rmse = row["prediction_rmse_ms"]
        mae_text = f"{prediction_mae:.2f}" if prediction_mae is not None else "-"
        rmse_text = f"{prediction_rmse:.2f}" if prediction_rmse is not None else "-"
        print(
            f"{algorithm:<16} | {row['average_waiting_ms']:>10.2f} | "
            f"{row['average_turnaround_ms']:>12.2f} | "
            f"{row['average_response_ms']:>10.2f} | "
            f"{mae_text:>10} | {rmse_text:>10}"
        )
    print(f"Scheduler CSV: {scheduler_path}")

    for workload_id, relative_path in PERF_DATASETS.items():
        input_path = project_root / relative_path
        sequences = load_perf_burst_sequences(input_path)
        report = evaluate_burst_sequences(
            sequences, workload_id=f"linux-perf-{workload_id}"
        )
        report_path = output_dir / f"{workload_id}_prediction_metrics.csv"
        write_report(report_path, report.rows)
        print_prediction_report(f"linux-perf-{workload_id}", report, report_path)

    proc_trace_path = project_root / "data/processed/proc_bursts.csv"
    proc_sequences = load_burst_csv(proc_trace_path)
    proc_report = evaluate_burst_sequences(
        proc_sequences, workload_id="fresh-proc-capture"
    )
    proc_report_path = output_dir / "proc_capture_prediction_metrics.csv"
    write_report(proc_report_path, proc_report.rows)
    print_prediction_report("fresh-proc-capture", proc_report, proc_report_path)

    print(f"\nAll experiment outputs are in {output_dir}")
    return output_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    run_all()


if __name__ == "__main__":
    main()
