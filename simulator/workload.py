"""Validated collections of processes for scheduler runs."""

from dataclasses import dataclass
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
