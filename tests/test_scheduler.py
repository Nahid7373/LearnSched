import unittest

from simulator.process import Process
from simulator.scheduler import FCFS, Priority, RoundRobin, SJF, SRTF
from simulator.workload import Workload


def metrics_by_pid(result):
    return {
        process.pid: (
            process.waiting_time,
            process.turnaround_time,
            process.response_time,
        )
        for process in result.processes
    }


class NonPreemptiveSchedulerTests(unittest.TestCase):
    def test_fcfs_matches_anchor_textbook_example(self):
        workload = Workload.from_processes(
            [
                Process("P1", 0, 24),
                Process("P2", 0, 3),
                Process("P3", 0, 3),
            ]
        )

        result = FCFS().schedule(workload)

        self.assertEqual([segment.pid for segment in result.segments], ["P1", "P2", "P3"])
        self.assertEqual(result.average_waiting_time, 17)
        self.assertEqual(result.average_turnaround_time, 27)
        self.assertEqual(result.average_response_time, 17)
        self.assertEqual(
            metrics_by_pid(result),
            {"P1": (0, 24, 0), "P2": (24, 27, 24), "P3": (27, 30, 27)},
        )

    def test_sjf_runs_shortest_ready_job_and_preserves_input_order_for_ties(self):
        workload = Workload.from_processes(
            [
                Process("P1", 0, 24),
                Process("P2", 0, 3),
                Process("P3", 0, 3),
            ]
        )

        result = SJF().schedule(workload)

        self.assertEqual([segment.pid for segment in result.segments], ["P2", "P3", "P1"])
        self.assertEqual(result.average_waiting_time, 3)
        self.assertEqual(result.average_turnaround_time, 13)

    def test_non_preemptive_schedulers_respect_arrivals_and_idle_gaps(self):
        workload = Workload.from_processes(
            [Process("P1", 2, 2), Process("P2", 7, 1)]
        )

        result = FCFS().schedule(workload)

        self.assertEqual(
            [(segment.pid, segment.start_time, segment.end_time) for segment in result.segments],
            [("P1", 2, 4), ("P2", 7, 8)],
        )

    def test_sjf_does_not_preempt_a_long_job_for_a_later_short_job(self):
        workload = Workload.from_processes(
            [Process("P1", 0, 7), Process("P2", 1, 1)]
        )

        result = SJF().schedule(workload)

        self.assertEqual(
            [(segment.pid, segment.start_time, segment.end_time) for segment in result.segments],
            [("P1", 0, 7), ("P2", 7, 8)],
        )

    def test_priority_uses_lower_number_first_and_is_non_preemptive(self):
        workload = Workload.from_processes(
            [
                Process("P1", 0, 4, priority=2),
                Process("P2", 0, 2, priority=0),
                Process("P3", 0, 1, priority=1),
            ]
        )

        result = Priority().schedule(workload)

        self.assertEqual([segment.pid for segment in result.segments], ["P2", "P3", "P1"])
        self.assertEqual(
            metrics_by_pid(result),
            {"P1": (3, 7, 3), "P2": (0, 2, 0), "P3": (2, 3, 2)},
        )


class PreemptiveSchedulerTests(unittest.TestCase):
    def test_srtf_preempts_when_a_shorter_job_arrives(self):
        workload = Workload.from_processes(
            [
                Process("P1", 0, 8),
                Process("P2", 1, 4),
                Process("P3", 2, 2),
            ]
        )

        result = SRTF().schedule(workload)

        self.assertEqual(
            [
                (segment.pid, segment.start_time, segment.end_time)
                for segment in result.segments
            ],
            [
                ("P1", 0, 1),
                ("P2", 1, 2),
                ("P3", 2, 4),
                ("P2", 4, 7),
                ("P1", 7, 14),
            ],
        )
        self.assertEqual(
            metrics_by_pid(result),
            {"P1": (6, 14, 0), "P2": (2, 6, 0), "P3": (0, 2, 0)},
        )

    def test_round_robin_respects_quantum_and_fifo_arrivals(self):
        workload = Workload.from_processes(
            [Process("P1", 0, 5), Process("P2", 0, 3), Process("P3", 0, 1)]
        )

        result = RoundRobin(quantum=2).schedule(workload)

        self.assertEqual(
            [
                (segment.pid, segment.start_time, segment.end_time)
                for segment in result.segments
            ],
            [
                ("P1", 0, 2),
                ("P2", 2, 4),
                ("P3", 4, 5),
                ("P1", 5, 7),
                ("P2", 7, 8),
                ("P1", 8, 9),
            ],
        )
        self.assertEqual(
            metrics_by_pid(result),
            {"P1": (4, 9, 0), "P2": (5, 8, 2), "P3": (4, 5, 4)},
        )

    def test_round_robin_enqueues_new_arrivals_before_requeued_process(self):
        workload = Workload.from_processes(
            [Process("P1", 0, 3), Process("P2", 1, 1)]
        )

        result = RoundRobin(quantum=2).schedule(workload)

        self.assertEqual(
            [segment.pid for segment in result.segments],
            ["P1", "P2", "P1"],
        )
        self.assertEqual(result.segments[1].start_time, 2)

    def test_round_robin_rejects_invalid_quantum(self):
        for quantum in (0, -1):
            with self.subTest(quantum=quantum), self.assertRaises(ValueError):
                RoundRobin(quantum)
        for quantum in (1.5, True):
            with self.subTest(quantum=quantum), self.assertRaises(TypeError):
                RoundRobin(quantum)

    def test_schedulers_return_fresh_processes_and_handle_empty_workload(self):
        original = Process("P1", 0, 2)
        workload = Workload.from_processes([original])
        result = SRTF().schedule(workload)
        empty_result = FCFS().schedule(Workload.from_processes([]))

        self.assertIsNot(result.processes[0], original)
        self.assertIsNone(original.completion_time)
        self.assertEqual(empty_result.processes, ())
        self.assertEqual(empty_result.segments, ())
        self.assertIsNone(empty_result.average_waiting_time)

    def test_scheduler_rejects_non_workload_input(self):
        with self.assertRaises(TypeError):
            FCFS().schedule([])


if __name__ == "__main__":
    unittest.main()
