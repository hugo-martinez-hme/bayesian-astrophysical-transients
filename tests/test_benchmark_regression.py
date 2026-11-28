"""Reproduce both frozen benchmarks without modifying repository artifacts."""

import json
import os
from pathlib import Path
import tempfile
import unittest

from scripts.evaluate_batch import run_evaluation


ROOT = Path(__file__).resolve().parents[1]


class TestBenchmarkRegression(unittest.TestCase):
    def test_frozen_catalogs(self):
        cases = [
            ("validation_set.csv", False, 300, 5.89, 0.7767, 0.7830, 0.3552,
             [[54, 19, 0, 2], [5, 68, 0, 2], [3, 26, 46, 0], [3, 7, 0, 65]]),
            ("real_ztf_catalog.csv", True, 185, 2.93, 0.5946, 0.5263, 0.5175,
             [[47, 3, 0, 0], [24, 26, 0, 0], [0, 0, 35, 0], [0, 0, 48, 2]]),
        ]
        for filename, partial, n, observed, accuracy, f1, brier, matrix in cases:
            with self.subTest(dataset=filename), tempfile.TemporaryDirectory() as tmp:
                dataset = ROOT / "data" / filename
                self.assertTrue(dataset.is_file(), f"Frozen benchmark missing: {dataset}")
                previous = Path.cwd()
                try:
                    os.chdir(tmp)
                    report = run_evaluation(
                        dataset_path=dataset, config_path=ROOT / "config.json",
                        allow_missing_sensors=partial, output_suffix="_real" if partial else "",
                    )
                    suffix = "_real" if partial else ""
                    calibration = json.loads(
                        Path(f"reports/calibration_metrics{suffix}.json").read_text(encoding="utf-8")
                    )
                    self.assertTrue(Path(f"docs/figures/calibration_reliability{suffix}.png").is_file())
                finally:
                    os.chdir(previous)
                self.assertEqual(report["n_evaluated"], n)
                self.assertEqual(report["mean_observed_sensors"], observed)
                self.assertAlmostEqual(report["global_accuracy"], accuracy, places=4)
                self.assertAlmostEqual(report["classification_metrics"]["macro_avg"]["f1_score"], f1, places=4)
                self.assertAlmostEqual(report["multiclass_brier_score"], brier, places=4)
                self.assertEqual(report["confusion_matrix_raw"], matrix)
                self.assertEqual(calibration["n_evaluated"], n)
                self.assertEqual(sum(b["count"] for b in calibration["bins"]), n)
                self.assertAlmostEqual(calibration["accuracy"], accuracy, places=4)
                self.assertGreaterEqual(calibration["expected_calibration_error"], 0.0)
                self.assertLessEqual(calibration["expected_calibration_error"], 1.0)
