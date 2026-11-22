import unittest

from simulator.process import Process


class ProcessTests(unittest.TestCase):
    def test_metrics_match_a_hand_calculation(self):
        process = Process("P1", arrival_time=3, burst_time=5)
        process.first_start_time = 21
        process.completion_time = 26

        self.assertEqual(process.turnaround_time, 23)
        self.assertEqual(process.waiting_time, 18)
        self.assertEqual(process.response_time, 18)

    def test_remaining_time_starts_at_burst_time(self):
        self.assertEqual(Process("P1", arrival_time=0, burst_time=7).remaining_time, 7)

    def test_metrics_are_undefined_until_process_finishes(self):
        process = Process("P1", arrival_time=0, burst_time=7)

        for metric in ("turnaround_time", "waiting_time", "response_time"):
            with self.subTest(metric=metric), self.assertRaises(ValueError):
                getattr(process, metric)

    def test_rejects_invalid_process_fields(self):
        with self.assertRaises(ValueError):
            Process("", arrival_time=0, burst_time=1)
        with self.assertRaises(ValueError):
            Process("P1", arrival_time=-1, burst_time=1)
        with self.assertRaises(ValueError):
            Process("P1", arrival_time=0, burst_time=0)
        with self.assertRaises(TypeError):
            Process("P1", arrival_time=0.5, burst_time=1)
        with self.assertRaises(TypeError):
            Process("P1", arrival_time=0, burst_time=1, priority=1.5)

    def test_fresh_copy_resets_scheduling_state(self):
        process = Process("P1", arrival_time=1, burst_time=4, priority=2)
        process.remaining_time = 0
        process.first_start_time = 5
        process.completion_time = 9

        fresh = process.fresh_copy()

        self.assertEqual(
            (fresh.pid, fresh.arrival_time, fresh.burst_time, fresh.priority),
            ("P1", 1, 4, 2),
        )
        self.assertEqual(fresh.remaining_time, 4)
        self.assertIsNone(fresh.first_start_time)
        self.assertIsNone(fresh.completion_time)


if __name__ == "__main__":
    unittest.main()
