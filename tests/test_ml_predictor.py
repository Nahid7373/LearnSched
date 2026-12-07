import math
import unittest
from unittest.mock import patch

from simulator.ml_predictor import MLBurstPredictor


class MLBurstPredictorTests(unittest.TestCase):
    def test_training_features_stop_before_each_target(self):
        predictor = MLBurstPredictor("linear_regression")
        observed_histories = []
        original = predictor.extractor.feature_vector

        def capture(history, nice=0):
            observed_histories.append(list(history))
            return original(history, nice=nice)

        with patch.object(predictor.extractor, "feature_vector", side_effect=capture):
            predictor.train([[10.0, 100.0, 1000.0]])

        self.assertEqual(observed_histories, [[10.0], [10.0, 100.0]])

    def test_linear_regression_inverts_log_target(self):
        predictor = MLBurstPredictor("linear_regression")
        predictor.train([[100.0, 100.0, 100.0]])

        self.assertAlmostEqual(predictor.predict([100.0]), 100.0)

    def test_linear_regression_bounds_extreme_predictions_to_training_range(self):
        sequences = {
            f"task-{task}": [
                float((task + 1) * (step % 7 + 1))
                for step in range(40)
            ]
            for task in range(4)
        }
        sequences["task-0"][23] = 10429.8
        training_sequences = [
            sequence[:24] for sequence in sequences.values()
        ]
        predictor = MLBurstPredictor("linear_regression")
        predictor.train(training_sequences)

        prediction = predictor.predict(sequences["task-0"][:24])
        training_durations = [
            burst
            for sequence in training_sequences
            for burst in sequence
        ]

        self.assertTrue(math.isfinite(prediction))
        self.assertGreaterEqual(prediction, min(training_durations))
        self.assertLessEqual(prediction, max(training_durations))

    def test_random_forest_is_deterministic_and_positive(self):
        sequences = [[10.0, 15.0, 20.0], [5.0, 8.0, 12.0]]
        first = MLBurstPredictor("random_forest")
        second = MLBurstPredictor("random_forest")
        first.train(sequences)
        second.train(sequences)

        prediction = first.predict([10.0, 15.0])
        self.assertGreater(prediction, 0)
        self.assertEqual(prediction, second.predict([10.0, 15.0]))

    def test_requires_training_and_rejects_invalid_sequences(self):
        predictor = MLBurstPredictor()
        with self.assertRaises(RuntimeError):
            predictor.predict([1.0])
        with self.assertRaises(ValueError):
            predictor.train([[1.0]])
        with self.assertRaises(ValueError):
            predictor.train([[1.0, 0.0]])
        with self.assertRaises(ValueError):
            MLBurstPredictor("unknown")

    def test_rejects_nice_values_with_wrong_sequence_count(self):
        with self.assertRaises(ValueError):
            MLBurstPredictor().train([[1.0, 2.0]], nice_values=[0, 1])


if __name__ == "__main__":
    unittest.main()
