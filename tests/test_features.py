import unittest

from simulator.features import BurstFeatureExtractor, FEATURE_NAMES


class BurstFeatureExtractorTests(unittest.TestCase):
    def test_features_use_recent_history_and_fixed_order(self):
        extractor = BurstFeatureExtractor(window_size=3)
        features = extractor.extract_features([10, 20, 30], nice=-2)

        self.assertEqual(features["last_burst"], 30.0)
        self.assertEqual(features["previous_burst"], 20.0)
        self.assertEqual(features["third_last_burst"], 10.0)
        self.assertEqual(features["fourth_last_burst"], 0.0)
        self.assertEqual(features["exp_avg"], 21.25)
        self.assertAlmostEqual(features["variance"], 200 / 3)
        self.assertEqual(features["nice"], -2.0)
        self.assertEqual(len(extractor.feature_vector([10, 20, 30])), len(FEATURE_NAMES))

    def test_empty_history_has_explicit_zero_history_features(self):
        features = BurstFeatureExtractor().extract_features([])

        self.assertEqual(features["last_burst"], 0.0)
        self.assertEqual(features["variance"], 0.0)
        self.assertEqual(features["exp_avg"], 0.0)

    def test_rejects_bad_window_and_burst_values(self):
        with self.assertRaises(ValueError):
            BurstFeatureExtractor(window_size=0)
        with self.assertRaises(ValueError):
            BurstFeatureExtractor().extract_features([1, 0])
        with self.assertRaises(ValueError):
            BurstFeatureExtractor().extract_features([float("inf")])


if __name__ == "__main__":
    unittest.main()
