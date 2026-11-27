"""Generate a deterministic synthetic CPU-scheduling workload CSV."""

import argparse
import csv
from pathlib import Path

from simulator.synthetic import generate_synthetic_workload


def write_workload_csv(path: Path, workload) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=("process_id", "arrival_ms", "burst_ms", "priority"),
        )
        writer.writeheader()
        for process in workload.processes:
            writer.writerow(
                {
                    "process_id": process.pid,
                    "arrival_ms": process.arrival_time,
                    "burst_ms": process.burst_time,
                    "priority": process.priority,
                }
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_csv", type=Path)
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-arrival-time", type=int, default=20)
    parser.add_argument("--min-burst-time", type=int, default=1)
    parser.add_argument("--max-burst-time", type=int, default=20)
    parser.add_argument("--max-priority", type=int, default=4)
    arguments = parser.parse_args()

    workload = generate_synthetic_workload(
        arguments.count,
        seed=arguments.seed,
        max_arrival_time=arguments.max_arrival_time,
        min_burst_time=arguments.min_burst_time,
        max_burst_time=arguments.max_burst_time,
        max_priority=arguments.max_priority,
    )
    write_workload_csv(arguments.output_csv, workload)
    print(
        f"Wrote {len(workload.processes)} synthetic processes "
        f"to {arguments.output_csv} (seed={arguments.seed})."
    )


if __name__ == "__main__":
    main()
