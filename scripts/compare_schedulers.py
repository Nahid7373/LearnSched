"""Run all classic schedulers on one workload and write average metrics."""

import argparse
import csv
from pathlib import Path

from simulator.benchmark import SCHEDULER_BENCHMARK_COLUMNS
from simulator.scheduler import FCFS, Priority, RoundRobin, SJF, SRTF
from simulator.workload import load_workload_csv


ALGORITHMS = {
    "fcfs": lambda quantum: FCFS(),
    "sjf": lambda quantum: SJF(),
    "srtf": lambda quantum: SRTF(),
    "round_robin": lambda quantum: RoundRobin(quantum),
    "priority": lambda quantum: Priority(),
}


def compare_workload(
    workload, *, round_robin_quantum: int = 2, workload_id: str = "input"
):
    rows = []
    for name, factory in ALGORITHMS.items():
        result = factory(round_robin_quantum).schedule(workload)
        rows.append(
            {
                "workload_id": workload_id,
                "algorithm": name,
                "process_count": len(workload.processes),
                "average_waiting_ms": result.average_waiting_time,
                "average_turnaround_ms": result.average_turnaround_time,
                "average_response_ms": result.average_response_time,
            }
        )
    return rows


def write_rows(path: Path, rows) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=SCHEDULER_BENCHMARK_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("output_csv", type=Path)
    parser.add_argument("--round-robin-quantum", type=int, default=2)
    arguments = parser.parse_args()
    if arguments.round_robin_quantum <= 0:
        raise ValueError("round-robin quantum must be positive")

    workload = load_workload_csv(arguments.input_csv)
    rows = compare_workload(
        workload, round_robin_quantum=arguments.round_robin_quantum
    )
    write_rows(arguments.output_csv, rows)
    print(f"Wrote {len(rows)} scheduler rows to {arguments.output_csv}.")


if __name__ == "__main__":
    main()
