"""Unit tests for calibration binning and empirical reliability."""

import unittest

from scripts.calibration import compute_top_label_calibration


class TestCalibration(unittest.TestCase):
    def test_calibrated_bin(self):
        report = compute_top_label_calibration([0.75] * 4, [True, True, True, False])
        self.assertAlmostEqual(report["expected_calibration_error"], 0.0)
        self.assertAlmostEqual(report["mean_confidence"], 0.75)
        self.assertAlmostEqual(report["accuracy"], 0.75)

    def test_weighted_error_and_bin_boundaries(self):
        report = compute_top_label_calibration([0.0, 0.5, 0.5, 1.0], [False, True, False, False], 2)
        self.assertEqual([b["count"] for b in report["bins"]], [1, 3])
        self.assertAlmostEqual(report["expected_calibration_error"], 0.25)
        self.assertAlmostEqual(report["confidence_minus_accuracy"], 0.25)
        decimal = compute_top_label_calibration([0.3], [True])
        self.assertEqual(decimal["bins"][3]["count"], 1)

    def test_empty_bins_are_not_zero_accuracy(self):
        report = compute_top_label_calibration([1.0], [True])
        self.assertEqual(report["bins"][-1]["count"], 1)
        self.assertIsNone(report["bins"][0]["accuracy"])
        self.assertIsNone(report["bins"][0]["mean_confidence"])
        self.assertEqual(report["expected_calibration_error"], 0.0)

    def test_invalid_inputs(self):
        for p, correct in [([], []), ([0.5], []), ([float("nan")], [True]),
                           ([1.1], [True]), ([0.5], [2])]:
            with self.subTest(p=p, correct=correct), self.assertRaises(ValueError):
                compute_top_label_calibration(p, correct)
