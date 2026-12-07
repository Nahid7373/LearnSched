"""Run the reproducible scheduler and burst-prediction demonstrations."""

import argparse
import csv
import math
from pathlib import Path

from scripts.compare_schedulers import compare_workload, write_rows
from scripts.evaluate_bursts import write_report
from scripts.generate_workload import write_workload_csv
from simulator.evaluation import evaluate_burst_sequences
from simulator.synthetic import generate_synthetic_workload


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PERF_DATASETS = {
    "cpu_active": Path("data/processed/perf_sched_workloads/cpu_active.csv"),
    "interactive": Path("data/processed/perf_sched_workloads/interactive.csv"),
}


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
    scheduler_rows = compare_workload(
        workload, round_robin_quantum=4, workload_id="synthetic_seed_42"
    )
    scheduler_path = output_dir / "scheduler_metrics.csv"
    write_rows(scheduler_path, scheduler_rows)
    print(f"Scheduler comparison: {len(scheduler_rows)} algorithms -> {scheduler_path}")

    for workload_id, relative_path in PERF_DATASETS.items():
        input_path = project_root / relative_path
        sequences = load_perf_burst_sequences(input_path)
        report = evaluate_burst_sequences(
            sequences, workload_id=f"linux-perf-{workload_id}"
        )
        report_path = output_dir / f"{workload_id}_prediction_metrics.csv"
        write_report(report_path, report.rows)
        print(
            f"{workload_id}: {report.eligible_task_count} eligible tasks "
            f"({report.excluded_task_count} excluded), selected "
            f"{report.selected_ml_model} and EMA alpha="
            f"{report.selected_ema_alpha:.1f} -> {report_path}"
        )

    print(f"All experiment outputs are in {output_dir}")
    return output_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    run_all()


if __name__ == "__main__":
    main()
