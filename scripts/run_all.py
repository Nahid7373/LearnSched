"""Run the reproducible scheduler and burst-prediction demonstrations."""

import argparse
import csv
import math
from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.axes import Axes

from scripts.compare_predictive_schedulers import (
    compare_workload as compare_predictive_workload,
    write_rows as write_scheduler_rows,
)
from scripts.evaluate_bursts import load_burst_csv, write_report
from scripts.generate_workload import write_workload_csv
from scripts.predictive_sjf_with_history import (
    compare_predictive_sjf_with_history,
    print_history_comparison,
)
from simulator.evaluation import EvaluationReport, evaluate_burst_sequences
from simulator.synthetic import generate_synthetic_workload


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PERF_DATASETS = {
    "cpu_active": Path("data/processed/perf_sched_workloads/cpu_active.csv"),
    "interactive": Path("data/processed/perf_sched_workloads/interactive.csv"),
}


def format_model_name(model: str) -> str:
    if model.startswith("ema_alpha_"):
        return f"EMA (alpha {model.rsplit('_', 1)[1]})"
    return model.replace("_", " ").title()


def draw_bar_chart(
    axis: Axes,
    labels: Sequence[str],
    values: Sequence[float],
    colors: Sequence[str],
    title: str,
    xlabel: str,
) -> None:
    palette = dict(zip(labels, colors))
    sns.barplot(
        x=values,
        y=labels,
        hue=labels,
        order=labels,
        hue_order=labels,
        palette=palette,
        dodge=False,
        legend=False,
        ax=axis,
    )
    axis.set_title(title, fontsize=11, fontweight="bold")
    axis.set_xlabel(xlabel)
    axis.set_ylabel("")
    axis.grid(axis="x", linestyle="--", alpha=0.25)
    axis.set_axisbelow(True)
    maximum = max(values, default=0.0)
    axis.set_xlim(0.0, maximum * 1.25 if maximum > 0.0 else 1.0)
    for container in axis.containers:
        axis.bar_label(container, fmt="%.2f", padding=4, fontsize=8)


def create_results_dashboard(
    scheduler_rows: Sequence[dict[str, str | int | float | None]],
    algorithm_labels: dict[str, str],
    prediction_reports: Sequence[tuple[str, EvaluationReport]],
    output_path: Path,
    show_plots: bool,
) -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    figure = plt.figure(figsize=(18, 18), layout="constrained")
    grid = figure.add_gridspec(4, 8)

    scheduler_metrics = (
        ("average_waiting_ms", "Average waiting time"),
        ("average_turnaround_ms", "Average turnaround time"),
        ("average_response_ms", "Average response time"),
    )
    scheduler_axes = (
        figure.add_subplot(grid[0, 0:2]),
        figure.add_subplot(grid[0, 2:4]),
        figure.add_subplot(grid[0, 4:6]),
        figure.add_subplot(grid[0, 6:8]),
    )
    scheduler_colors = sns.color_palette(
        "deep", n_colors=len(scheduler_rows)
    ).as_hex()
    for axis, (metric, title) in zip(scheduler_axes[:3], scheduler_metrics):
        labels: list[str] = []
        values: list[float] = []
        for row in scheduler_rows:
            algorithm = row["algorithm"]
            value = row[metric]
            if not isinstance(algorithm, str) or not isinstance(
                value, (int, float)
            ):
                raise ValueError(f"Invalid scheduler chart row for {metric}")
            labels.append(algorithm_labels[algorithm])
            values.append(float(value))
        draw_bar_chart(
            axis,
            labels,
            values,
            scheduler_colors,
            title,
            "Milliseconds",
        )

    predictive_row = next(
        row for row in scheduler_rows if row["algorithm"] == "predictive_sjf"
    )
    prediction_mae = predictive_row["prediction_mae_ms"]
    prediction_rmse = predictive_row["prediction_rmse_ms"]
    if not isinstance(prediction_mae, (int, float)) or not isinstance(
        prediction_rmse, (int, float)
    ):
        raise ValueError("Predictive SJF must include prediction error metrics")
    draw_bar_chart(
        scheduler_axes[3],
        ["MAE", "RMSE"],
        [float(prediction_mae), float(prediction_rmse)],
        ["#4C78A8", "#F58518"],
        "Predictive SJF prediction error",
        "Milliseconds",
    )

    split_colors = {"validation": "#4C78A8", "test": "#F58518"}
    for row_index, (workload_id, report) in enumerate(
        prediction_reports, start=1
    ):
        display_workload = (
            workload_id.replace("linux-perf-", "")
            .replace("fresh-proc-capture", "fresh procfs capture")
            .replace("_", " ")
            .title()
        )
        labels = [
            f"{format_model_name(row.model)} - {row.split.title()}"
            for row in report.rows
        ]
        colors = [split_colors[row.split] for row in report.rows]
        for metric_index, (title, values) in enumerate(
            (
                ("MAE", [row.mae_ms for row in report.rows]),
                ("RMSE", [row.rmse_ms for row in report.rows]),
            )
        ):
            axis = figure.add_subplot(
                grid[row_index, 0:4]
                if metric_index == 0
                else grid[row_index, 4:8]
            )
            draw_bar_chart(
                axis,
                labels,
                values,
                colors,
                f"{display_workload} - {title}",
                f"{title} (milliseconds)",
            )
    figure.suptitle(
        "LearnSched - Scheduler and Burst Prediction Results",
        fontsize=18,
        fontweight="bold",
    )
    figure.savefig(output_path, dpi=180, facecolor="white")
    if show_plots:
        plt.show()
    plt.close(figure)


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
        print(
            f"{format_model_name(row.model):<23} | {row.split:<10} | "
            f"{row.sample_count:>6} | "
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


def run_all(
    project_root: Path = PROJECT_ROOT, *, show_plots: bool = False
) -> Path:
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

    history_comparison = compare_predictive_sjf_with_history(
        workload, alpha=0.5, initial_prediction=10.0
    )
    print(
        "History: seed=4242; 5-8 prior bursts per process; "
        "typical burst scaled by 0.8-1.2; EMA alpha=0.5."
    )
    print_history_comparison(history_comparison)

    prediction_reports: list[tuple[str, EvaluationReport]] = []
    for workload_id, relative_path in PERF_DATASETS.items():
        input_path = project_root / relative_path
        sequences = load_perf_burst_sequences(input_path)
        report = evaluate_burst_sequences(
            sequences, workload_id=f"linux-perf-{workload_id}"
        )
        report_path = output_dir / f"{workload_id}_prediction_metrics.csv"
        write_report(report_path, report.rows)
        print_prediction_report(f"linux-perf-{workload_id}", report, report_path)
        prediction_reports.append((f"linux-perf-{workload_id}", report))

    proc_trace_path = project_root / "data/processed/proc_bursts.csv"
    proc_sequences = load_burst_csv(proc_trace_path)
    proc_report = evaluate_burst_sequences(
        proc_sequences, workload_id="fresh-proc-capture"
    )
    proc_report_path = output_dir / "proc_capture_prediction_metrics.csv"
    write_report(proc_report_path, proc_report.rows)
    print_prediction_report("fresh-proc-capture", proc_report, proc_report_path)
    prediction_reports.append(("fresh-proc-capture", proc_report))

    dashboard_path = output_dir / "results_dashboard.png"
    create_results_dashboard(
        scheduler_rows,
        algorithm_labels,
        prediction_reports,
        dashboard_path,
        show_plots,
    )
    print(f"\nVisual dashboard: {dashboard_path}")

    print(f"\nAll experiment outputs are in {output_dir}")
    return output_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--show-plots",
        action="store_true",
        help="open the generated results dashboard after saving it",
    )
    arguments = parser.parse_args()
    run_all(show_plots=arguments.show_plots)


if __name__ == "__main__":
    main()
