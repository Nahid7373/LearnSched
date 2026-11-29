import unittest

from simulator.synthetic import generate_synthetic_workload


class SyntheticWorkloadTests(unittest.TestCase):
    def test_same_seed_generates_identical_workload(self):
        first = generate_synthetic_workload(10, seed=7)
        second = generate_synthetic_workload(10, seed=7)

        self.assertEqual(
            [
                (process.pid, process.arrival_time, process.burst_time, process.priority)
                for process in first.processes
            ],
            [
                (process.pid, process.arrival_time, process.burst_time, process.priority)
                for process in second.processes
            ],
        )

    def test_generated_fields_respect_requested_ranges(self):
        workload = generate_synthetic_workload(
            20,
            seed=10,
            max_arrival_time=3,
            min_burst_time=4,
            max_burst_time=8,
            max_priority=2,
        )

        self.assertEqual(len(workload.processes), 20)
        self.assertEqual(len({process.pid for process in workload.processes}), 20)
        for process in workload.processes:
            self.assertLessEqual(process.arrival_time, 3)
            self.assertGreaterEqual(process.burst_time, 4)
            self.assertLessEqual(process.burst_time, 8)
            self.assertLessEqual(process.priority, 2)

    def test_zero_processes_is_an_empty_workload(self):
        self.assertEqual(generate_synthetic_workload(0).processes, ())

    def test_rejects_invalid_counts_ranges_and_seed(self):
        for arguments in (
            {"process_count": -1},
            {"process_count": 1.5},
            {"process_count": 1, "min_burst_time": 0},
            {"process_count": 1, "min_burst_time": 4, "max_burst_time": 3},
            {"process_count": 1, "max_priority": -1},
        ):
            with self.subTest(arguments=arguments), self.assertRaises((ValueError, TypeError)):
                generate_synthetic_workload(**arguments)


if __name__ == "__main__":
    unittest.main()
