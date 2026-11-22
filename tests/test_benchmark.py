import math
import unittest

from simulator.benchmark import (
    PREDICTION_BENCHMARK_COLUMNS,
    SCHEDULER_BENCHMARK_COLUMNS,
    PredictionBenchmarkRow,
    SchedulerBenchmarkRow,
)


class SchedulerBenchmarkRowTests(unittest.TestCase):
    def test_row_has_stable_columns_and_millisecond_metrics(self):
        row = SchedulerBenchmarkRow(
            workload_id="textbook",
            algorithm="FCFS",
            process_count=3,
            average_waiting_ms=17,
            average_turnaround_ms=27,
            average_response_ms=17,
        )

        self.assertEqual(tuple(row.to_csv_row()), SCHEDULER_BENCHMARK_COLUMNS)
        self.assertEqual(
            row.to_csv_row(),
            {
                "workload_id": "textbook",
                "algorithm": "FCFS",
                "process_count": 3,
                "average_waiting_ms": 17.0,
                "average_turnaround_ms": 27.0,
                "average_response_ms": 17.0,
            },
        )

    def test_empty_workload_uses_missing_averages(self):
        row = SchedulerBenchmarkRow("empty", "FCFS", 0, None, None, None)

        self.assertIsNone(row.average_waiting_ms)
        self.assertEqual(row.to_csv_row()["process_count"], 0)

    def test_rejects_incomplete_or_invalid_scheduler_metrics(self):
        with self.assertRaises(ValueError):
            SchedulerBenchmarkRow("work", "FCFS", 1, None, 2, 1)
        with self.assertRaises(ValueError):
            SchedulerBenchmarkRow("work", "FCFS", 0, 0, 0, 0)
        with self.assertRaises(ValueError):
            SchedulerBenchmarkRow("work", "FCFS", 1, -1, 2, 1)
        with self.assertRaises(ValueError):
            SchedulerBenchmarkRow("work", "FCFS", 1, math.inf, 2, 1)
        with self.assertRaises(TypeError):
            SchedulerBenchmarkRow("work", "FCFS", True, 1, 2, 1)


class PredictionBenchmarkRowTests(unittest.TestCase):
    def test_row_has_stable_columns_and_split_metadata(self):
        row = PredictionBenchmarkRow(
            workload_id="desktop",
            model="linear_regression",
            split="validation",
            sample_count=20,
            mae_ms=1.25,
            rmse_ms=2.5,
        )

        self.assertEqual(tuple(row.to_csv_row()), PREDICTION_BENCHMARK_COLUMNS)
        self.assertEqual(row.to_csv_row()["split"], "validation")
        self.assertEqual(row.to_csv_row()["sample_count"], 20)
        self.assertEqual(row.to_csv_row()["mae_ms"], 1.25)
        self.assertEqual(row.to_csv_row()["rmse_ms"], 2.5)

    def test_test_split_is_supported(self):
        row = PredictionBenchmarkRow("synthetic", "EMA", "test", 4, 0, 0)

        self.assertEqual(row.split, "test")

    def test_rejects_training_split_and_invalid_scores(self):
        with self.assertRaises(ValueError):
            PredictionBenchmarkRow("work", "EMA", "train", 4, 1, 1)
        with self.assertRaises(ValueError):
            PredictionBenchmarkRow("work", "EMA", "test", 0, 1, 1)
        with self.assertRaises(ValueError):
            PredictionBenchmarkRow("work", "EMA", "test", 4, 1, math.nan)
        with self.assertRaises(ValueError):
            PredictionBenchmarkRow("work", "EMA", "test", 4, 1, -0.5)
        with self.assertRaises(TypeError):
            PredictionBenchmarkRow("work", "EMA", "test", True, 1, 1)


if __name__ == "__main__":
    unittest.main()
