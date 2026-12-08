import csv
import tempfile
import unittest
from pathlib import Path

from scripts.compare_predictive_schedulers import (
    COMPARISON_COLUMNS,
    compare_workload,
    write_rows,
)
from scripts.predictive_sjf_with_history import (
    compare_predictive_sjf_with_history,
    generate_independent_histories,
)
from simulator.process import Process
from simulator.synthetic import generate_synthetic_workload
from simulator.workload import Workload


class PredictiveSchedulerComparisonTests(unittest.TestCase):
    def test_synthetic_histories_are_independent_of_current_bursts(self):
        workload = generate_synthetic_workload(10, seed=42)
        original_bursts = [
            process.burst_time for process in workload.processes
        ]
        original_histories = generate_independent_histories(workload, seed=4242)
        changed_workload = Workload.from_processes(
            [
                Process(
                    process.pid,
                    process.arrival_time,
                    process.burst_time + 100,
                    process.priority,
                )
                for process in workload.processes
            ]
        )

        changed_histories = generate_independent_histories(
            changed_workload, seed=4242
        )
        comparison = compare_predictive_sjf_with_history(workload, seed=4242)

        self.assertEqual(original_histories, changed_histories)
        self.assertEqual(len(comparison.process_predictions), 10)
        self.assertTrue(
            all(
                5 <= len(history) <= 8
                for history in original_histories.values()
            )
        )
        self.assertEqual(
            [
                prediction.actual_burst_ms
                for prediction in comparison.process_predictions
            ],
            [process.burst_time for process in workload.processes],
        )
        self.assertEqual(
            original_bursts,
            [process.burst_time for process in workload.processes],
        )

    def test_compares_classic_algorithms_with_predictive_sjf_and_error(self):
        workload = Workload.from_processes(
            [
                Process("P1", 0, 24),
                Process("P2", 0, 3),
                Process("P3", 0, 3),
            ]
        )

        rows, results = compare_workload(
            workload,
            histories={"P1": [24], "P2": [3], "P3": [3]},
            alpha=1.0,
            workload_id="anchor",
        )

        self.assertEqual(
            {row["algorithm"] for row in rows},
            {
                "fcfs",
                "sjf",
                "srtf",
                "round_robin",
                "priority",
                "predictive_sjf",
            },
        )
        predictive = next(row for row in rows if row["algorithm"] == "predictive_sjf")
        self.assertEqual(predictive["prediction_mae_ms"], 0.0)
        self.assertEqual(predictive["prediction_rmse_ms"], 0.0)
        self.assertEqual(results["predictive_sjf"].average_waiting_time, 3)
        self.assertEqual(results["sjf"].average_waiting_time, 3)
        self.assertIsNone(
            next(row for row in rows if row["algorithm"] == "fcfs")[
                "prediction_mae_ms"
            ]
        )

    def test_report_csv_has_metrics_without_process_identifiers(self):
        workload = Workload.from_processes(
            [Process("private-id-1", 0, 3), Process("private-id-2", 0, 1)]
        )
        rows, _ = compare_workload(workload, workload_id="fixture")

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "comparison.csv"
            write_rows(path, rows)
            content = path.read_text(encoding="utf-8")
            with path.open(newline="", encoding="utf-8") as file:
                report_rows = list(csv.DictReader(file))

        self.assertEqual(len(report_rows), 6)
        self.assertEqual(tuple(report_rows[0].keys()), COMPARISON_COLUMNS)
        self.assertNotIn("private-id", content)
        predictive = next(
            row for row in report_rows if row["algorithm"] == "predictive_sjf"
        )
        self.assertTrue(predictive["prediction_mae_ms"])


if __name__ == "__main__":
    unittest.main()
