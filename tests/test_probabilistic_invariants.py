"""Regression tests for the probabilistic contract of the academic model."""

import math
import unittest

import numpy as np

from src.model.dtos import AstronomicalAlert, OBSERVABLE_NODES, VALID_STATES
from src.model.transient_model import TransientModel


TARGET = "Tipo_Transitorio"


class TestProbabilisticInvariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = TransientModel()

    def test_cpds_are_valid_probability_tables(self):
        self.assertTrue(self.model.red.check_model())
        self.assertEqual(len(self.model.red.get_cpds()), 12)
        for cpd in self.model.red.get_cpds():
            with self.subTest(node=cpd.variable):
                values = cpd.get_values()
                self.assertTrue(np.isfinite(values).all())
                self.assertTrue(((values >= 0) & (values <= 1)).all())
                np.testing.assert_allclose(values.sum(axis=0), 1.0, atol=1e-12, rtol=0)
                self.assertEqual(set(cpd.variables[1:]), set(self.model.red.get_parents(cpd.variable)))
                self.assertEqual(list(cpd.state_names[cpd.variable]), VALID_STATES[cpd.variable])

    def test_empty_evidence_recovers_design_prior(self):
        result = self.model.inferir(AstronomicalAlert())
        expected = {"SN_Ia": 0.3475, "SN_II": 0.325, "AGN": 0.1825, "Variable_Estelar": 0.145}
        for state, probability in expected.items():
            self.assertAlmostEqual(result.prob_transitorio[state], probability, places=12)
        self.assertEqual(set(result.ganancia_info_ig), set(OBSERVABLE_NODES))

    def test_information_gain_matches_conditional_mutual_information(self):
        alerts = [
            AstronomicalAlert(),
            AstronomicalAlert(galaxia="Espiral", ubicacion="Brazo_Espiral", color="Azul", magnitud="Brillante"),
            AstronomicalAlert(color="Rojo", magnitud="Debil", anchura_lineas="Anchas"),
        ]
        for alert in alerts:
            evidence = alert.to_evidence_dict()
            result = self.model.inferir(alert)
            with self.subTest(evidence=evidence):
                for distribution in [result.prob_transitorio, *result.fisica_latente.values()]:
                    self.assertTrue(all(math.isfinite(p) and 0 <= p <= 1 for p in distribution.values()))
                    self.assertAlmostEqual(sum(distribution.values()), 1.0, places=12)
                self.assertEqual(set(result.ganancia_info_ig), set(alert.obtener_faltantes()))
                gains = list(result.ganancia_info_ig.values())
                self.assertEqual(gains, sorted(gains, reverse=True))
                for observable, gain in result.ganancia_info_ig.items():
                    factor = self.model.motor_inferencia.query(
                        variables=[TARGET, observable], evidence=evidence, show_progress=False
                    )
                    # Named-state lookup avoids assumptions about factor axis order.
                    joint = np.array([
                        [factor.get_value(**{TARGET: t, observable: x}) for x in VALID_STATES[observable]]
                        for t in VALID_STATES[TARGET]
                    ])
                    independent = np.outer(joint.sum(axis=1), joint.sum(axis=0))
                    positive = joint > 0
                    mutual_information = float(np.sum(joint[positive] * np.log2(joint[positive] / independent[positive])))
                    self.assertGreaterEqual(gain, 0.0)
                    self.assertLessEqual(gain, result.entropia_shannon + 1e-4)
                    self.assertAlmostEqual(gain, mutual_information, delta=5.1e-5)

    def test_complete_evidence_requires_no_new_observation(self):
        alert = AstronomicalAlert(
            galaxia="Espiral", ubicacion="Brazo_Espiral", color="Azul", magnitud="Brillante",
            rayos_x="Nula", anchura_lineas="Anchas", curva_luz="Meseta",
        )
        self.assertEqual(alert.obtener_faltantes(), [])
        self.assertEqual(self.model.inferir(alert).ganancia_info_ig, {})
