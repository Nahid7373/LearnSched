"""Evaluate EMA and ML burst predictors from an anonymized per-task CSV."""

import argparse
import csv
import math
from pathlib import Path

from simulator.benchmark import PREDICTION_BENCHMARK_COLUMNS
from simulator.evaluation import evaluate_burst_sequences


def load_burst_csv(path: Path) -> dict[str, list[float]]:
    sequences: dict[str, list[float]] = {}
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        required_columns = {"process_id", "burst_ms"}
        if reader.fieldnames is None or not required_columns.issubset(reader.fieldnames):
            raise ValueError("input CSV must contain process_id and burst_ms columns")
        for row_number, row in enumerate(reader, start=2):
            process_id = row["process_id"]
            if process_id is None or not process_id.strip():
                raise ValueError(f"row {row_number}: process_id must be non-empty")
            try:
                burst = float(row["burst_ms"])
            except (TypeError, ValueError) as error:
                raise ValueError(f"row {row_number}: burst_ms must be numeric") from error
            if not math.isfinite(burst) or burst <= 0:
                raise ValueError(
                    f"row {row_number}: burst_ms must be finite and greater than zero"
                )
            sequences.setdefault(process_id, []).append(burst)
    if not sequences:
        raise ValueError("input CSV contains no burst rows")
    return sequences


def write_report(path: Path, rows: tuple) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=PREDICTION_BENCHMARK_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row.to_csv_row())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", type=Path, help="CSV with process_id,burst_ms rows")
    parser.add_argument("output_csv", type=Path, help="destination benchmark CSV")
    parser.add_argument(
        "--workload-id",
        default="input",
        help="non-sensitive label for this workload (default: input)",
    )
    arguments = parser.parse_args()

    sequences = load_burst_csv(arguments.input_csv)
    report = evaluate_burst_sequences(
        sequences, workload_id=arguments.workload_id
    )
    write_report(arguments.output_csv, report.rows)
    print(
        f"Evaluated {report.eligible_task_count} eligible tasks "
        f"({report.excluded_task_count} excluded); selected "
        f"{report.selected_ml_model} and EMA alpha={report.selected_ema_alpha:.1f}. "
        f"Wrote {len(report.rows)} aggregate rows to {arguments.output_csv}."
    )


if __name__ == "__main__":
    main()
