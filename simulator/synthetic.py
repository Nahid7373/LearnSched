"""Deterministic synthetic workload generation."""

import random

from simulator.process import Process
from simulator.workload import Workload


def generate_synthetic_workload(
    process_count: int,
    *,
    seed: int = 42,
    max_arrival_time: int = 20,
    min_burst_time: int = 1,
    max_burst_time: int = 20,
    max_priority: int = 4,
) -> Workload:
    """Generate a reproducible workload using a local seeded random generator."""
    _require_integer("process_count", process_count, minimum=0)
    _require_integer("seed", seed, minimum=0)
    _require_integer("max_arrival_time", max_arrival_time, minimum=0)
    _require_integer("min_burst_time", min_burst_time, minimum=1)
    _require_integer("max_burst_time", max_burst_time, minimum=1)
    _require_integer("max_priority", max_priority, minimum=0)
    if min_burst_time > max_burst_time:
        raise ValueError("min_burst_time cannot exceed max_burst_time")

    rng = random.Random(seed)
    processes = [
        Process(
            pid=f"P{index + 1:04d}",
            arrival_time=rng.randint(0, max_arrival_time),
            burst_time=rng.randint(min_burst_time, max_burst_time),
            priority=rng.randint(0, max_priority),
        )
        for index in range(process_count)
    ]
    return Workload.from_processes(processes)


def _require_integer(name: str, value: int, *, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
