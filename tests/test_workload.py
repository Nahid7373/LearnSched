import unittest
import tempfile
from pathlib import Path

from simulator.process import Process
from simulator.workload import Workload, load_workload_csv


class WorkloadTests(unittest.TestCase):
    def test_builds_from_iterable_and_preserves_order(self):
        first = Process("P1", arrival_time=0, burst_time=3)
        second = Process("P2", arrival_time=1, burst_time=2)

        workload = Workload.from_processes(process for process in (first, second))

        self.assertEqual(workload.processes, (first, second))

    def test_rejects_duplicate_ids_and_non_process_entries(self):
        with self.assertRaises(ValueError):
            Workload.from_processes(
                [Process("P1", 0, 3), Process("P1", 1, 2)]
            )
        with self.assertRaises(TypeError):
            Workload.from_processes([Process("P1", 0, 3), "P2"])

    def test_fresh_processes_are_independent(self):
        original = Process("P1", arrival_time=0, burst_time=3)
        workload = Workload.from_processes([original])

        first_run = workload.fresh_processes()
        second_run = workload.fresh_processes()
        first_run[0].remaining_time = 0
        first_run[0].completion_time = 3

        self.assertEqual(second_run[0].remaining_time, 3)
        self.assertIsNone(second_run[0].completion_time)
        self.assertEqual(original.remaining_time, 3)

    def test_csv_loader_accepts_bom_and_optional_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "workload.csv"
            path.write_text(
                "\ufeffprocess_id,arrival_ms,burst_ms,priority\nP1,0,5,2\nP2,3,1,\n",
                encoding="utf-8",
            )

            workload = load_workload_csv(path)

        self.assertEqual(
            [
                (process.pid, process.arrival_time, process.burst_time, process.priority)
                for process in workload.processes
            ],
            [("P1", 0, 5, 2), ("P2", 3, 1, 0)],
        )

    def test_csv_loader_validates_required_columns_and_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "workload.csv"
            path.write_text("process_id,burst_ms\nP1,5\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must include"):
                load_workload_csv(path)

            path.write_text(
                "process_id,arrival_ms,burst_ms\nP1,1.5,5\n", encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "must be an integer"):
                load_workload_csv(path)

            path.write_text(
                "process_id,arrival_ms,burst_ms\nP1,0,0\n", encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                load_workload_csv(path)


if __name__ == "__main__":
    unittest.main()
