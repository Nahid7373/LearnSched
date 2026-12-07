"""Classic CPU scheduling algorithms and their results."""

from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from typing import Callable, Iterable

from simulator.process import Process
from simulator.workload import Workload


@dataclass(frozen=True)
class Segment:
    """A continuous interval during which one process uses the CPU."""

    pid: str
    start_time: int
    end_time: int

    @property
    def duration(self) -> int:
        return self.end_time - self.start_time


@dataclass(frozen=True)
class ScheduleResult:
    """Completed process copies and the CPU timeline for one scheduler run."""

    processes: tuple[Process, ...]
    segments: tuple[Segment, ...]

    @property
    def average_waiting_time(self) -> float | None:
        return _mean(process.waiting_time for process in self.processes)

    @property
    def average_turnaround_time(self) -> float | None:
        return _mean(process.turnaround_time for process in self.processes)

    @property
    def average_response_time(self) -> float | None:
        return _mean(process.response_time for process in self.processes)


def _mean(values: Iterable[int]) -> float | None:
    values = tuple(values)
    if not values:
        return None
    return sum(values) / len(values)


def format_gantt_chart(result: ScheduleResult) -> str:
    """Render schedule segments as labeled intervals, including idle gaps."""
    intervals: list[tuple[str, int, int]] = []
    current_time = 0
    for segment in result.segments:
        if segment.start_time < current_time or segment.end_time <= segment.start_time:
            raise ValueError("schedule segments must be ordered with positive duration")
        if segment.start_time > current_time:
            intervals.append(("IDLE", current_time, segment.start_time))
        intervals.append((segment.pid, segment.start_time, segment.end_time))
        current_time = segment.end_time

    if not intervals:
        return "(empty schedule)"
    return " ".join(
        f"[{start_time}, {end_time}) {pid}"
        for pid, start_time, end_time in intervals
    )


def format_schedule_report(result: ScheduleResult) -> str:
    """Render the Gantt chart and per-process metrics as readable text."""
    lines = [format_gantt_chart(result), "PID | Waiting | Turnaround | Response"]
    for process in result.processes:
        lines.append(
            f"{process.pid} | {process.waiting_time} | "
            f"{process.turnaround_time} | {process.response_time}"
        )
    lines.extend(
        [
            "Average | "
            f"{_format_average(result.average_waiting_time)} | "
            f"{_format_average(result.average_turnaround_time)} | "
            f"{_format_average(result.average_response_time)}"
        ]
    )
    return "\n".join(lines)


def _format_average(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def _append_segment(
    segments: list[Segment], pid: str, start_time: int, end_time: int
) -> None:
    if segments and segments[-1].pid == pid and segments[-1].end_time == start_time:
        previous = segments[-1]
        segments[-1] = Segment(pid, previous.start_time, end_time)
    else:
        segments.append(Segment(pid, start_time, end_time))


def _prepare(workload: Workload) -> list[Process]:
    if not isinstance(workload, Workload):
        raise TypeError("schedule expects a Workload")
    return workload.fresh_processes()


def _result(processes: list[Process], segments: list[Segment]) -> ScheduleResult:
    return ScheduleResult(tuple(processes), tuple(segments))


def _run_non_preemptive(
    workload: Workload, key: Callable[[Process], tuple[int, ...]]
) -> ScheduleResult:
    processes = _prepare(workload)
    input_order = {process.pid: index for index, process in enumerate(processes)}
    pending = processes.copy()
    segments: list[Segment] = []
    time = 0

    while pending:
        ready = [process for process in pending if process.arrival_time <= time]
        if not ready:
            time = min(process.arrival_time for process in pending)
            ready = [process for process in pending if process.arrival_time <= time]

        process = min(
            ready,
            key=lambda candidate: (key(candidate), input_order[candidate.pid]),
        )
        process.first_start_time = time
        end_time = time + process.burst_time
        process.remaining_time = 0
        process.completion_time = end_time
        _append_segment(segments, process.pid, time, end_time)
        time = end_time
        pending.remove(process)

    return _result(processes, segments)


class Scheduler(ABC):
    """Interface shared by classic scheduling algorithms."""

    @abstractmethod
    def schedule(self, workload: Workload) -> ScheduleResult:
        """Run this algorithm on fresh copies of the workload's processes."""


class FCFS(Scheduler):
    """First-come, first-served non-preemptive scheduling."""

    def schedule(self, workload: Workload) -> ScheduleResult:
        return _run_non_preemptive(
            workload, key=lambda process: (process.arrival_time,)
        )


class SJF(Scheduler):
    """Shortest-job-first non-preemptive scheduling."""

    def schedule(self, workload: Workload) -> ScheduleResult:
        return _run_non_preemptive(
            workload,
            key=lambda process: (process.burst_time, process.arrival_time),
        )


class Priority(Scheduler):
    """Non-preemptive priority scheduling; lower values mean higher priority."""

    def schedule(self, workload: Workload) -> ScheduleResult:
        return _run_non_preemptive(
            workload,
            key=lambda process: (process.priority, process.arrival_time),
        )


class SRTF(Scheduler):
    """Preemptive shortest-remaining-time-first scheduling."""

    def schedule(self, workload: Workload) -> ScheduleResult:
        processes = _prepare(workload)
        input_order = {process.pid: index for index, process in enumerate(processes)}
        segments: list[Segment] = []
        time = 0
        completed = 0

        while completed < len(processes):
            ready = [
                process
                for process in processes
                if process.remaining_time > 0 and process.arrival_time <= time
            ]
            if not ready:
                time = min(
                    process.arrival_time
                    for process in processes
                    if process.remaining_time > 0
                )
                ready = [
                    process
                    for process in processes
                    if process.remaining_time > 0 and process.arrival_time <= time
                ]

            process = min(
                ready,
                key=lambda candidate: (
                    candidate.remaining_time,
                    candidate.arrival_time,
                    input_order[candidate.pid],
                ),
            )
            if process.first_start_time is None:
                process.first_start_time = time

            future_arrivals = [
                candidate.arrival_time
                for candidate in processes
                if candidate.remaining_time > 0 and candidate.arrival_time > time
            ]
            run_time = process.remaining_time
            if future_arrivals:
                run_time = min(run_time, min(future_arrivals) - time)

            end_time = time + run_time
            process.remaining_time -= run_time
            _append_segment(segments, process.pid, time, end_time)
            time = end_time
            if process.remaining_time == 0:
                process.completion_time = time
                completed += 1

        return _result(processes, segments)


class RoundRobin(Scheduler):
    """Preemptive round-robin scheduling with a positive time quantum."""

    def __init__(self, quantum: int) -> None:
        if isinstance(quantum, bool) or not isinstance(quantum, int):
            raise TypeError("quantum must be an integer")
        if quantum <= 0:
            raise ValueError("quantum must be positive")
        self.quantum = quantum

    def schedule(self, workload: Workload) -> ScheduleResult:
        processes = _prepare(workload)
        arrival_order = sorted(
            range(len(processes)),
            key=lambda index: (processes[index].arrival_time, index),
        )
        ready: deque[Process] = deque()
        segments: list[Segment] = []
        next_arrival = 0
        completed = 0
        time = 0

        while completed < len(processes):
            while (
                next_arrival < len(arrival_order)
                and processes[arrival_order[next_arrival]].arrival_time <= time
            ):
                ready.append(processes[arrival_order[next_arrival]])
                next_arrival += 1

            if not ready:
                time = processes[arrival_order[next_arrival]].arrival_time
                continue

            process = ready.popleft()
            if process.first_start_time is None:
                process.first_start_time = time

            run_time = min(self.quantum, process.remaining_time)
            end_time = time + run_time
            process.remaining_time -= run_time
            _append_segment(segments, process.pid, time, end_time)
            time = end_time

            while (
                next_arrival < len(arrival_order)
                and processes[arrival_order[next_arrival]].arrival_time <= time
            ):
                ready.append(processes[arrival_order[next_arrival]])
                next_arrival += 1

            if process.remaining_time == 0:
                process.completion_time = time
                completed += 1
            else:
                ready.append(process)

        return _result(processes, segments)
