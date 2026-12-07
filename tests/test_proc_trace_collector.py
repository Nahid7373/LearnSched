import csv
import tempfile
import unittest
from pathlib import Path

from scripts.collect_proc_traces import (
    ProcCpuSample,
    observed_burst_rows,
    parse_proc_stat,
    read_proc_snapshot,
)


def proc_stat_line(
    pid: int,
    *,
    command: str = "sample process",
    user_ticks: int = 100,
    system_ticks: int = 25,
    start_ticks: int = 5000,
) -> str:
    fields = ["S"] + ["0"] * 19
    fields[11] = str(user_ticks)
    fields[12] = str(system_ticks)
    fields[19] = str(start_ticks)
    return f"{pid} ({command}) {' '.join(fields)}"


class ProcTraceCollectorTests(unittest.TestCase):
    def test_parser_handles_parentheses_in_command_and_extracts_counters(self):
        sample = parse_proc_stat(
            proc_stat_line(
                123,
                command="worker (background)",
                user_ticks=40,
                system_ticks=7,
                start_ticks=9876,
            )
        )

        self.assertEqual(
            sample,
            ProcCpuSample(pid=123, start_ticks=9876, cpu_ticks=47),
        )

    def test_snapshot_uses_pid_and_start_time_as_process_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            proc_root = Path(directory)
            process_dir = proc_root / "123"
            process_dir.mkdir()
            (process_dir / "stat").write_text(
                proc_stat_line(123, start_ticks=77), encoding="ascii"
            )

            samples, skipped = read_proc_snapshot(proc_root)

        self.assertEqual(skipped, 0)
        self.assertEqual(list(samples), [(123, 77)])

    def test_deltas_are_positive_anonymous_and_separate_pid_reuse(self):
        old_identity = (123, 1000)
        reused_identity = (123, 2000)
        previous = {old_identity: ProcCpuSample(123, 1000, 100)}
        current = {old_identity: ProcCpuSample(123, 1000, 104)}
        labels: dict[tuple[int, int], str] = {}

        rows = observed_burst_rows(previous, current, labels, 100)
        next_snapshot = {reused_identity: ProcCpuSample(123, 2000, 5)}
        first_reused_rows = observed_burst_rows(
            current, next_snapshot, labels, 100
        )
        after_reuse = {reused_identity: ProcCpuSample(123, 2000, 7)}
        reused_rows = observed_burst_rows(
            next_snapshot, after_reuse, labels, 100
        )

        self.assertEqual(rows, [("P0001", 40.0)])
        self.assertEqual(first_reused_rows, [])
        self.assertEqual(reused_rows, [("P0002", 20.0)])
        self.assertNotEqual(labels[old_identity], labels[reused_identity])
        self.assertNotIn("123", str(rows + reused_rows))

    def test_snapshot_rows_match_evaluator_csv_schema(self):
        previous = {(7, 11): ProcCpuSample(7, 11, 10)}
        current = {(7, 11): ProcCpuSample(7, 11, 12)}
        labels: dict[tuple[int, int], str] = {}
        rows = observed_burst_rows(previous, current, labels, 100)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.csv"
            with path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(("process_id", "burst_ms"))
                writer.writerows(rows)
            with path.open(newline="", encoding="utf-8") as file:
                saved_rows = list(csv.DictReader(file))

        self.assertEqual(saved_rows, [{"process_id": "P0001", "burst_ms": "20.0"}])


if __name__ == "__main__":
    unittest.main()
