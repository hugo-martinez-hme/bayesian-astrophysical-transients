"""Regression tests for optional numeric observations and partial evidence."""

from pathlib import Path
import tempfile
import unittest

from src.controller.real_data_loader import RealDataLoader
from src.model.dtos import ValidationError


class TestOptionalNumericValidation(unittest.TestCase):
    def test_missing_optional_observations_are_not_imputed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "partial.csv"
            path.write_text(
                "object_id,apparent_magnitude,redshift_z,velocity_km_s,x_ray_flux,"
                "dust_extinction_ebv,r_kpc,g_minus_r\nA,18,,,,0.1,,\n",
                encoding="utf-8",
            )
            record, = RealDataLoader().load_dataset_csv(
                path, drop_invalid=False, allow_missing_sensors=True
            )
            self.assertEqual(record.alert.to_evidence_dict(), {"Magnitud_Aparente": "Intermedia"})

    def test_present_nonfinite_optional_observations_are_rejected(self):
        for column in ("r_kpc", "g_minus_r"):
            for value in ("inf", "-inf", "invalid"):
                with self.subTest(column=column, value=value), tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "invalid.csv"
                    path.write_text(
                        "object_id,apparent_magnitude,redshift_z,velocity_km_s,x_ray_flux,"
                        f"dust_extinction_ebv,{column}\nA,18,,,,0.1,{value}\n",
                        encoding="utf-8",
                    )
                    with self.assertRaises(ValidationError):
                        RealDataLoader().load_dataset_csv(
                            path, drop_invalid=False, allow_missing_sensors=True
                        )
