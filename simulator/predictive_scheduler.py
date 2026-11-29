"""EMA-informed SJF and SRTF scheduling simulations."""

import math
from typing import Mapping, Sequence

from simulator.predictor import BurstPredictor
from simulator.process import Process
from simulator.scheduler import (
    ScheduleResult,
    Segment,
    _append_segment,
    _prepare,
    _result,
    _run_non_preemptive,
)
from simulator.workload import Workload


def _estimates(
    workload: Workload,
    histories: Mapping[str, Sequence[float]] | None,
    predictor: BurstPredictor,
) -> dict[str, int]:
    processes = _prepare(workload)
    if histories is None:
        histories = {}
    unknown_ids = set(histories).difference(process.pid for process in processes)
    if unknown_ids:
        unknown_labels = sorted((str(pid) for pid in unknown_ids))
        raise ValueError(f"histories contain unknown process IDs: {unknown_labels}")

    estimates: dict[str, int] = {}
    for process in processes:
        estimate = predictor.estimate(histories.get(process.pid, ()))
        if not math.isfinite(estimate) or estimate <= 0:
            raise ValueError(f"invalid burst estimate for {process.pid}")
        estimates[process.pid] = max(1, int(estimate))
    return estimates


class PredictiveSJF:
    """Non-preemptive SJF using EMA predictions to choose job order."""

    def __init__(
        self, alpha: float = 0.5, initial_prediction: float = 10.0
    ) -> None:
        self.predictor = BurstPredictor(alpha, initial_prediction)

    def schedule(
        self,
        workload: Workload,
        histories: Mapping[str, Sequence[float]] | None = None,
    ) -> ScheduleResult:
        estimates = _estimates(workload, histories, self.predictor)
        return _run_non_preemptive(
            workload,
            key=lambda process: (
                estimates[process.pid],
                process.arrival_time,
            ),
        )


class PredictiveSRTF:
    """Preemptive scheduling by EMA-predicted remaining burst time."""

    def __init__(
        self, alpha: float = 0.5, initial_prediction: float = 10.0
    ) -> None:
        self.predictor = BurstPredictor(alpha, initial_prediction)

    def schedule(
        self,
        workload: Workload,
        histories: Mapping[str, Sequence[float]] | None = None,
    ) -> ScheduleResult:
        processes = _prepare(workload)
        estimates = _estimates(workload, histories, self.predictor)
        input_order = {process.pid: index for index, process in enumerate(processes)}
        predicted_remaining = estimates.copy()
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
                    predicted_remaining[candidate.pid],
                    candidate.arrival_time,
                    input_order[candidate.pid],
                ),
            )
            if process.first_start_time is None:
                process.first_start_time = time

            predicted_left = predicted_remaining[process.pid]
            if predicted_left:
                run_time = min(process.remaining_time, predicted_left)
            else:
                run_time = process.remaining_time
            future_arrivals = [
                candidate.arrival_time
                for candidate in processes
                if candidate.remaining_time > 0 and candidate.arrival_time > time
            ]
            if future_arrivals:
                run_time = min(run_time, min(future_arrivals) - time)

            end_time = time + run_time
            process.remaining_time -= run_time
            predicted_remaining[process.pid] = max(0, predicted_left - run_time)
            _append_segment(segments, process.pid, time, end_time)
            time = end_time
            if process.remaining_time == 0:
                process.completion_time = time
                completed += 1

        return _result(processes, segments)
