import csv
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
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
            proc_path = project_root / "data/processed/proc_bursts.csv"
            with proc_path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["process_id", "burst_ms"])
                for task in range(4):
                    for sequence in range(4):
                        writer.writerow(
                            [f"P{task:04d}", (task + sequence + 1) * 2.0]
                        )

            console = StringIO()
            with redirect_stdout(console):
                output_dir = run_all(project_root)
            output = console.getvalue()

            expected_files = {
                "synthetic_scheduler_workload.csv",
                "scheduler_metrics.csv",
                "cpu_active_prediction_metrics.csv",
                "interactive_prediction_metrics.csv",
                "proc_capture_prediction_metrics.csv",
                "results_dashboard.png",
            }
            self.assertEqual(
                {path.name for path in output_dir.iterdir()},
                expected_files,
            )
            with (output_dir / "scheduler_metrics.csv").open(
                newline="", encoding="utf-8"
            ) as file:
                scheduler_rows = list(csv.DictReader(file))
            self.assertEqual(len(scheduler_rows), 6)
            self.assertEqual(scheduler_rows[-1]["algorithm"], "predictive_sjf")
            for name in ("cpu_active", "interactive", "proc_capture"):
                with (output_dir / f"{name}_prediction_metrics.csv").open(
                    newline="", encoding="utf-8"
                ) as file:
                    rows = list(csv.DictReader(file))
                self.assertEqual(len(rows), 5)
                self.assertNotIn("T000000", str(rows))
            dashboard = (output_dir / "results_dashboard.png").read_bytes()
            self.assertTrue(dashboard.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertGreater(len(dashboard), 10_000)
            self.assertIn("LEARNSCHED - COMPLETE DEMO", output)
            self.assertIn("Waiting", output)
            self.assertIn("Turnaround", output)
            self.assertIn("Response", output)
            self.assertIn("Predictive SJF", output)
            additional_row = output.index(
                "ADDITIONAL SCHEDULER ROW - Predictive SJF (with history)"
            )
            self.assertLess(output.index("Scheduler CSV:"), additional_row)
            self.assertLess(
                additional_row,
                output.index("PREDICTION EVALUATION - CPU ACTIVE"),
            )
            self.assertRegex(
                output,
                r"(?m)^Predictive SJF\s+\|\s+34\.30\s+\|\s+42\.20\s+\|"
                r"\s+34\.30\s+\|\s+6\.50\s+\|\s+7\.02$",
            )
            self.assertIn("seed=4242; 5-8 prior bursts", output)
            self.assertIn("Per-process predicted vs actual burst (ms)", output)
            for process_number in range(1, 11):
                self.assertRegex(
                    output,
                    rf"(?m)^P{process_number:04d}\s+\|",
                )
            self.assertIn("PREDICTION EVALUATION - CPU ACTIVE", output)
            self.assertIn("PREDICTION EVALUATION - INTERACTIVE", output)
            self.assertIn("PREDICTION EVALUATION - FRESH PROCFS CAPTURE", output)
            self.assertIn("MAE (ms)", output)
            self.assertIn("RMSE (ms)", output)
            self.assertIn("Visual dashboard:", output)
            self.assertIn("All experiment outputs are in", output)


if __name__ == "__main__":
    unittest.main()
