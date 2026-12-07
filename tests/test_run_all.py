import csv
import tempfile
import unittest
from pathlib import Path

from scripts.run_all import load_perf_burst_sequences, run_all


class RunAllTests(unittest.TestCase):
    def test_perf_loader_orders_converts_and_anonymizes_task_histories(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bursts.csv"
            with path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["tid", "seq_no", "burst_us"])
                writer.writerows(
                    [
                        ["T000002", 2, 3000],
                        ["T000001", 2, 2000],
                        ["T000001", 1, 1000],
                        ["T000002", 1, 4000],
                    ]
                )

            sequences = load_perf_burst_sequences(path)

        self.assertEqual(
            sequences,
            {"P0001": [1.0, 2.0], "P0002": [4.0, 3.0]},
        )
        self.assertNotIn("T000001", sequences)

    def test_run_all_creates_scheduler_and_prediction_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            project_root = Path(directory)
            input_dir = project_root / "data/processed/perf_sched_workloads"
            input_dir.mkdir(parents=True)
            for name in ("cpu_active", "interactive"):
                with (input_dir / f"{name}.csv").open(
                    "w", newline="", encoding="utf-8"
                ) as file:
                    writer = csv.writer(file)
                    writer.writerow(["tid", "seq_no", "burst_us"])
                    for task in range(4):
                        for sequence in range(4):
                            writer.writerow(
                                [
                                    f"T{task:06d}",
                                    sequence,
                                    (task + sequence + 1) * 1000,
                                ]
                            )

            output_dir = run_all(project_root)

            expected_files = {
                "synthetic_scheduler_workload.csv",
                "scheduler_metrics.csv",
                "cpu_active_prediction_metrics.csv",
                "interactive_prediction_metrics.csv",
            }
            self.assertEqual(
                {path.name for path in output_dir.iterdir()},
                expected_files,
            )
            with (output_dir / "scheduler_metrics.csv").open(
                newline="", encoding="utf-8"
            ) as file:
                self.assertEqual(len(list(csv.DictReader(file))), 5)
            for name in ("cpu_active", "interactive"):
                with (output_dir / f"{name}_prediction_metrics.csv").open(
                    newline="", encoding="utf-8"
                ) as file:
                    rows = list(csv.DictReader(file))
                self.assertEqual(len(rows), 5)
                self.assertNotIn("T000000", str(rows))


if __name__ == "__main__":
    unittest.main()
