"""Validated collections of processes for scheduler runs."""

from dataclasses import dataclass
import csv
from pathlib import Path
from typing import Iterable

from simulator.process import Process


@dataclass(frozen=True)
class Workload:
    """An ordered collection of uniquely identified processes."""

    processes: tuple[Process, ...]

    def __post_init__(self) -> None:
        processes = tuple(self.processes)
        if any(not isinstance(process, Process) for process in processes):
            raise TypeError("every workload entry must be a Process")
        pids = [process.pid for process in processes]
        if len(pids) != len(set(pids)):
            raise ValueError("process pids must be unique within a workload")
        object.__setattr__(self, "processes", processes)

    @classmethod
    def from_processes(cls, processes: Iterable[Process]) -> "Workload":
        """Build a workload from an iterable while preserving its order."""
        return cls(tuple(processes))

    def fresh_processes(self) -> list[Process]:
        """Return independent process copies for one scheduler run."""
        return [process.fresh_copy() for process in self.processes]


def load_workload_csv(path: str | Path) -> Workload:
    """Read an integer-millisecond workload CSV with process_id,arrival_ms,burst_ms."""
    csv_path = Path(path)
    with csv_path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        required = {"process_id", "arrival_ms", "burst_ms"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(
                "workload CSV must include process_id, arrival_ms, and burst_ms columns"
            )

        processes = []
        for row_number, row in enumerate(reader, start=2):
            process_id = row["process_id"]
            if process_id is None or not process_id.strip():
                raise ValueError(f"row {row_number}: process_id must be non-empty")
            arrival_time = _parse_integer(row["arrival_ms"], "arrival_ms", row_number)
            burst_time = _parse_integer(row["burst_ms"], "burst_ms", row_number)
            priority_value = row.get("priority")
            priority = (
                0
                if priority_value is None or not priority_value.strip()
                else _parse_integer(priority_value, "priority", row_number)
            )
            processes.append(
                Process(
                    process_id,
                    arrival_time=arrival_time,
                    burst_time=burst_time,
                    priority=priority,
                )
            )
    return Workload.from_processes(processes)


def _parse_integer(value: str | None, column: str, row_number: int) -> int:
    if value is None:
        raise ValueError(f"row {row_number}: {column} is required")
    try:
        return int(value)
    except ValueError as error:
        raise ValueError(f"row {row_number}: {column} must be an integer") from error
