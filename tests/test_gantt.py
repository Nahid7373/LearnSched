import unittest

from simulator.process import Process
from simulator.scheduler import FCFS, format_gantt_chart, format_schedule_report
from simulator.workload import Workload


class GanttFormattingTests(unittest.TestCase):
    def test_chart_includes_leading_and_internal_idle_intervals(self):
        workload = Workload.from_processes(
            [Process("P1", 2, 2), Process("P2", 7, 1)]
        )
        result = FCFS().schedule(workload)

        self.assertEqual(
            format_gantt_chart(result),
            "[0, 2) IDLE [2, 4) P1 [4, 7) IDLE [7, 8) P2",
        )

    def test_empty_workload_has_readable_gantt_chart_and_metrics(self):
        result = FCFS().schedule(Workload.from_processes([]))

        self.assertEqual(format_gantt_chart(result), "(empty schedule)")
        self.assertIn("Average | n/a | n/a | n/a", format_schedule_report(result))

    def test_schedule_report_includes_each_process_and_average_metrics(self):
        result = FCFS().schedule(
            Workload.from_processes(
                [Process("P1", 0, 2), Process("P2", 0, 1)]
            )
        )

        report = format_schedule_report(result)

        self.assertIn("P1 | 0 | 2 | 0", report)
        self.assertIn("P2 | 2 | 3 | 2", report)
        self.assertIn("Average | 1.00 | 2.50 | 1.00", report)


if __name__ == "__main__":
    unittest.main()
