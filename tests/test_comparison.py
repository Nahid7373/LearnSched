import unittest

from scripts.compare_schedulers import compare_workload
from simulator.process import Process
from simulator.workload import Workload


class SchedulerComparisonTests(unittest.TestCase):
    def test_anchor_workload_is_compared_by_all_five_algorithms(self):
        workload = Workload.from_processes(
            [
                Process("P1", 0, 24),
                Process("P2", 0, 3),
                Process("P3", 0, 3),
            ]
        )

        rows = compare_workload(workload, round_robin_quantum=4)

        self.assertEqual(
            {row["algorithm"] for row in rows},
            {"fcfs", "sjf", "srtf", "round_robin", "priority"},
        )
        fcfs = next(row for row in rows if row["algorithm"] == "fcfs")
        self.assertEqual(fcfs["average_waiting_ms"], 17)
        self.assertEqual(fcfs["average_turnaround_ms"], 27)
        self.assertEqual(fcfs["average_response_ms"], 17)

    def test_empty_workload_has_missing_average_metrics(self):
        rows = compare_workload(Workload.from_processes([]))

        self.assertEqual(len(rows), 5)
        for row in rows:
            self.assertEqual(row["process_count"], 0)
            self.assertIsNone(row["average_waiting_ms"])


if __name__ == "__main__":
    unittest.main()
