import csv
import tempfile
import unittest
from pathlib import Path

from scripts.evaluate_bursts import load_burst_csv, write_report
from simulator.evaluation import evaluate_burst_sequences, split_burst_sequences


class BurstEvaluationTests(unittest.TestCase):
    def test_split_is_chronological_and_excludes_short_tasks(self):
        sequences = {
            "task-a": [float(value) for value in range(1, 11)],
            "task-short": [1.0, 2.0, 3.0],
        }

        split = split_burst_sequences(sequences)

        self.assertEqual(split.train["task-a"], [1, 2, 3, 4, 5, 6])
        self.assertEqual(split.validation["task-a"], [7, 8])
        self.assertEqual(split.test["task-a"], [9, 10])
        self.assertEqual(split.excluded_task_count, 1)

    def test_validation_selects_models_and_test_scores_only_selected_methods(self):
        sequences = {
            f"task-{index}": [
                float(10 + index + step * (index + 1))
                for step in range(10)
            ]
            for index in range(5)
        }

        report = evaluate_burst_sequences(sequences, workload_id="fixture")

        self.assertEqual(report.eligible_task_count, 5)
        self.assertEqual(report.excluded_task_count, 0)
        self.assertIn(report.selected_ml_model, {"linear_regression", "random_forest"})
        validation = [row for row in report.rows if row.split == "validation"]
        test = [row for row in report.rows if row.split == "test"]
        self.assertEqual(len(validation), 3)
        self.assertEqual(len(test), 2)
        self.assertEqual(
            {row.model for row in test},
            {report.selected_ml_model, f"ema_alpha_{report.selected_ema_alpha:.1f}"},
        )
        self.assertTrue(all(row.sample_count == 10 for row in test))

    def test_test_values_do_not_change_validation_model_selection(self):
        sequences = {
            f"task-{index}": [float(5 + step + index) for step in range(10)]
            for index in range(4)
        }
        changed_test = {
            task_id: values[:8] + [values[8] + 20.0, values[9] + 30.0]
            for task_id, values in sequences.items()
        }

        original_report = evaluate_burst_sequences(sequences)
        changed_report = evaluate_burst_sequences(changed_test)

        self.assertEqual(original_report.selected_ml_model, changed_report.selected_ml_model)
        self.assertEqual(original_report.selected_ema_alpha, changed_report.selected_ema_alpha)

    def test_csv_runner_keeps_process_ids_out_of_aggregate_output(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "bursts.csv"
            output_path = Path(directory) / "metrics.csv"
            with input_path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["process_id", "burst_ms"])
                for task_index in range(4):
                    for burst_index in range(10):
                        writer.writerow(
                            [f"anonymous-{task_index}", 10 + task_index + burst_index]
                        )

            sequences = load_burst_csv(input_path)
            report = evaluate_burst_sequences(sequences, workload_id="fixture")
            write_report(output_path, report.rows)
            output_text = output_path.read_text(encoding="utf-8")

            self.assertNotIn("anonymous-", output_text)
            with output_path.open(newline="", encoding="utf-8") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["split"], "validation")
            self.assertEqual(rows[-1]["split"], "test")

    def test_rejects_input_with_no_eligible_tasks_and_bad_bursts(self):
        with self.assertRaises(ValueError):
            evaluate_burst_sequences({"short": [1.0, 2.0, 3.0]})
        with self.assertRaises(ValueError):
            split_burst_sequences({"invalid": [1.0, 0.0, 2.0, 3.0]})


if __name__ == "__main__":
    unittest.main()
