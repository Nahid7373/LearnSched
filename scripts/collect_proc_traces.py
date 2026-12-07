"""Collect anonymized CPU-time deltas from Linux procfs as burst histories."""

import argparse
import csv
import math
import os
from dataclasses import dataclass
from numbers import Real
from pathlib import Path
import time
from typing import Mapping


@dataclass(frozen=True)
class ProcCpuSample:
    pid: int
    start_ticks: int
    cpu_ticks: int


def parse_proc_stat(contents: str) -> ProcCpuSample:
    """Parse CPU counters and process start time from one proc stat record."""
    opening_paren = contents.find("(")
    closing_paren = contents.rfind(")")
    if opening_paren <= 0 or closing_paren <= opening_paren:
        raise ValueError("malformed proc stat record")

    try:
        pid = int(contents[:opening_paren].strip())
    except ValueError as error:
        raise ValueError("proc stat record contains an invalid PID") from error
    fields = contents[closing_paren + 1 :].split()
    if len(fields) < 20:
        raise ValueError("proc stat record is missing required fields")
    try:
        user_ticks = int(fields[11])
        system_ticks = int(fields[12])
        start_ticks = int(fields[19])
    except ValueError as error:
        raise ValueError("proc stat record contains invalid numeric fields") from error

    if pid <= 0 or user_ticks < 0 or system_ticks < 0 or start_ticks < 0:
        raise ValueError("proc stat record contains out-of-range values")
    return ProcCpuSample(
        pid=pid,
        start_ticks=start_ticks,
        cpu_ticks=user_ticks + system_ticks,
    )


def read_proc_snapshot(
    proc_root: Path = Path("/proc"),
) -> tuple[dict[tuple[int, int], ProcCpuSample], int]:
    """Read visible process counters, skipping entries that vanish or deny access."""
    samples: dict[tuple[int, int], ProcCpuSample] = {}
    skipped_processes = 0
    for entry in proc_root.iterdir():
        if not entry.name.isdecimal():
            continue
        try:
            sample = parse_proc_stat((entry / "stat").read_text(encoding="ascii"))
        except (FileNotFoundError, PermissionError):
            skipped_processes += 1
            continue
        if sample.pid != int(entry.name):
            raise ValueError(f"{entry}/stat PID does not match its proc directory")
        samples[(sample.pid, sample.start_ticks)] = sample
    return samples, skipped_processes


def observed_burst_rows(
    previous: Mapping[tuple[int, int], ProcCpuSample],
    current: Mapping[tuple[int, int], ProcCpuSample],
    process_labels: dict[tuple[int, int], str],
    ticks_per_second: int,
) -> list[tuple[str, float]]:
    """Convert positive CPU counter deltas to anonymous millisecond samples."""
    if isinstance(ticks_per_second, bool) or not isinstance(ticks_per_second, int):
        raise TypeError("ticks_per_second must be an integer")
    if ticks_per_second <= 0:
        raise ValueError("ticks_per_second must be positive")

    rows = []
    for process_key, sample in sorted(current.items()):
        previous_sample = previous.get(process_key)
        if previous_sample is None:
            continue
        delta_ticks = sample.cpu_ticks - previous_sample.cpu_ticks
        if delta_ticks < 0:
            raise ValueError("process CPU-time counter decreased between samples")
        if delta_ticks == 0:
            continue
        label = process_labels.get(process_key)
        if label is None:
            label = f"P{len(process_labels) + 1:04d}"
            process_labels[process_key] = label
        rows.append((label, delta_ticks * 1000.0 / ticks_per_second))
    return rows


def collect_proc_trace(
    output_csv: Path,
    *,
    duration_seconds: float = 60.0,
    interval_ms: int = 100,
) -> tuple[int, int]:
    """Sample procfs and write positive anonymized per-process CPU-time deltas."""
    if isinstance(duration_seconds, bool) or not isinstance(duration_seconds, Real):
        raise TypeError("duration_seconds must be a real number")
    duration_seconds = float(duration_seconds)
    if not math.isfinite(duration_seconds) or duration_seconds <= 0.0:
        raise ValueError("duration_seconds must be finite and positive")
    if isinstance(interval_ms, bool) or not isinstance(interval_ms, int):
        raise TypeError("interval_ms must be an integer")
    if interval_ms <= 0:
        raise ValueError("interval_ms must be positive")

    ticks_per_second = int(os.sysconf("SC_CLK_TCK"))
    if ticks_per_second <= 0:
        raise RuntimeError("could not determine Linux clock ticks per second")

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    interval_seconds = interval_ms / 1000.0
    process_labels: dict[tuple[int, int], str] = {}
    burst_count = 0
    sample_count = 0
    skipped_processes = 0

    start_time = time.monotonic()
    deadline = start_time + duration_seconds
    previous, skipped = read_proc_snapshot()
    skipped_processes += skipped

    with output_csv.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("process_id", "burst_ms"))
        file.flush()
        next_sample = start_time + interval_seconds

        while next_sample < deadline:
            time.sleep(max(0.0, next_sample - time.monotonic()))
            if time.monotonic() >= deadline:
                break
            current, skipped = read_proc_snapshot()
            skipped_processes += skipped
            rows = observed_burst_rows(
                previous, current, process_labels, ticks_per_second
            )
            writer.writerows(rows)
            file.flush()
            burst_count += len(rows)
            sample_count += 1
            previous = current
            next_sample += interval_seconds
            if next_sample <= time.monotonic():
                next_sample = time.monotonic() + interval_seconds

    print(
        f"Captured {burst_count} positive CPU-time deltas across "
        f"{len(process_labels)} anonymous processes in {sample_count} samples. "
        f"Skipped {skipped_processes} inaccessible or vanished proc reads. "
        f"Wrote {output_csv}."
    )
    return burst_count, len(process_labels)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_csv", type=Path)
    parser.add_argument("--duration-seconds", type=float, default=60.0)
    parser.add_argument("--interval-ms", type=int, default=100)
    arguments = parser.parse_args()
    collect_proc_trace(
        arguments.output_csv,
        duration_seconds=arguments.duration_seconds,
        interval_ms=arguments.interval_ms,
    )


if __name__ == "__main__":
    main()
