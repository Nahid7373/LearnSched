import unittest

from simulator.predictive_scheduler import PredictiveSJF, PredictiveSRTF
from simulator.process import Process
from simulator.workload import Workload


class PredictiveSchedulerTests(unittest.TestCase):
    def test_predictive_sjf_orders_by_ema_estimates_not_actual_bursts(self):
        workload = Workload.from_processes(
            [Process("P1", 0, 3), Process("P2", 0, 8)]
        )
        histories = {"P1": [20], "P2": [2]}

        result = PredictiveSJF(alpha=1, initial_prediction=10).schedule(
            workload, histories
        )

        self.assertEqual([segment.pid for segment in result.segments], ["P2", "P1"])
        self.assertEqual(result.average_waiting_time, 4)
        self.assertIsNone(workload.processes[0].completion_time)

    def test_predictive_srtf_uses_predicted_remaining_time_and_arrivals(self):
        workload = Workload.from_processes(
            [Process("P1", 0, 3), Process("P2", 0, 4)]
        )
        histories = {"P1": [8], "P2": [2]}

        result = PredictiveSRTF(alpha=1).schedule(workload, histories)

        self.assertEqual(
            [(segment.pid, segment.start_time, segment.end_time) for segment in result.segments],
            [("P2", 0, 4), ("P1", 4, 7)],
        )
        self.assertEqual(result.average_turnaround_time, 5.5)

    def test_predictive_srtf_preempts_for_a_new_short_prediction(self):
        workload = Workload.from_processes(
            [Process("P1", 0, 6), Process("P2", 2, 2)]
        )
        histories = {"P1": [8], "P2": [1]}

        result = PredictiveSRTF(alpha=1).schedule(workload, histories)

        self.assertEqual(
            [(segment.pid, segment.start_time, segment.end_time) for segment in result.segments],
            [("P1", 0, 2), ("P2", 2, 4), ("P1", 4, 8)],
        )

    def test_missing_history_uses_cold_start_and_unknown_ids_are_rejected(self):
        workload = Workload.from_processes([Process("P1", 0, 2)])

        cold_start = PredictiveSJF(initial_prediction=3).schedule(workload)
        self.assertEqual(cold_start.segments[0].pid, "P1")
        with self.assertRaises(ValueError):
            PredictiveSJF().schedule(workload, {"P2": [1]})

    def test_empty_workload_is_supported(self):
        result = PredictiveSRTF().schedule(Workload.from_processes([]))

        self.assertEqual(result.processes, ())
        self.assertEqual(result.segments, ())


if __name__ == "__main__":
    unittest.main()
