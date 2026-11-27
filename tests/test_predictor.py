import unittest

from simulator.predictor import BurstPredictor


class BurstPredictorTests(unittest.TestCase):
    def test_ema_updates_match_hand_calculation(self):
        predictor = BurstPredictor(alpha=0.5, initial_prediction=8)

        self.assertEqual(predictor.predict(), 8)
        self.assertEqual(predictor.update(4), 6)
        self.assertEqual(predictor.update(2), 4)

    def test_estimate_replays_history_without_mutating_current_state(self):
        predictor = BurstPredictor(alpha=0.5, initial_prediction=8)

        self.assertEqual(predictor.estimate([4, 2]), 4)
        self.assertEqual(predictor.predict(), 8)

    def test_alpha_endpoints_and_empty_history(self):
        ignore_history = BurstPredictor(alpha=0, initial_prediction=6)
        follow_last = BurstPredictor(alpha=1, initial_prediction=6)

        self.assertEqual(ignore_history.estimate([2, 4]), 6)
        self.assertEqual(follow_last.estimate([2, 4]), 4)
        self.assertEqual(follow_last.estimate([]), 6)

    def test_rejects_invalid_alpha_and_burst_durations(self):
        for alpha in (-0.1, 1.1, float("nan"), float("inf")):
            with self.subTest(alpha=alpha), self.assertRaises(ValueError):
                BurstPredictor(alpha=alpha)
        for duration in (0, -1, float("nan"), float("inf")):
            predictor = BurstPredictor()
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                predictor.update(duration)


if __name__ == "__main__":
    unittest.main()
