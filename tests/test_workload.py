import unittest

from simulator.process import Process
from simulator.workload import Workload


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


if __name__ == "__main__":
    unittest.main()
