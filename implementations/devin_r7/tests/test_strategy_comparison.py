import unittest

from ruleintel.generator import CandidateGenerator, GenerationRefusal
from ruleintel.shape import ShapeAbstractor
from ruleintel.strategy import CLUSTER_SPECS, run_cluster, run_strategy_experiment, timeline_error_experiment


class StrategyComparisonTests(unittest.TestCase):
    def test_template_registry_is_explicit_and_includes_power_shape(self):
        d3 = next(spec for spec in CLUSTER_SPECS if spec.name == "D3")
        conservative = run_cluster(d3, "conservative")
        bold = run_cluster(d3, "bold")
        self.assertTrue(conservative["correct_activation"])
        self.assertTrue(bold["correct_activation"])
        self.assertEqual(conservative["template"], "power_from_work_time")
        self.assertEqual(conservative["probe_result"], 20)
        self.assertEqual(conservative["probe_unit"], "W")

    def test_unregistered_shape_is_refused_even_in_bold_mode(self):
        shaped = ShapeAbstractor().abstract("电阻5Ω电压10V求电流")
        self.assertIsInstance(CandidateGenerator.relation_for_shape(shaped, "conservative"), GenerationRefusal)
        self.assertIsInstance(CandidateGenerator.relation_for_shape(shaped, "bold"), GenerationRefusal)

    def test_strategy_metrics_are_measured_not_asserted_by_vibe(self):
        conservative = run_strategy_experiment("conservative")["summary"]
        bold = run_strategy_experiment("bold")["summary"]
        self.assertEqual(conservative["computable_total"], 12)
        self.assertEqual(conservative["correctly_activated"], 8)
        self.assertAlmostEqual(conservative["coverage"], 8 / 12)
        self.assertEqual(conservative["activated_total"], 8)
        self.assertEqual(conservative["wrong_answers"], 0)
        self.assertEqual(conservative["error_rate"], 0)
        self.assertEqual(bold["correctly_activated"], 12)
        self.assertEqual(bold["coverage"], 1.0)
        self.assertEqual(bold["activated_total"], 14)
        self.assertEqual(bold["wrong_answers"], 2)
        self.assertAlmostEqual(bold["error_rate"], 2 / 14)

    def test_unit_trap_endpoint_differs_but_activation_never_happens(self):
        u1 = next(spec for spec in CLUSTER_SPECS if spec.name == "U1")
        conservative = run_cluster(u1, "conservative")
        bold = run_cluster(u1, "bold")
        self.assertEqual(conservative["outcome"], "generation_refused")
        self.assertIn("单位不一致", conservative["refusal_reason"])
        self.assertTrue(bold["generated"])
        self.assertEqual(bold["outcome"], "replay_rejected")
        self.assertFalse(bold["activated"])

    def test_repeated_wrong_shape_teaches_nothing_after_first_misapproval(self):
        timeline = timeline_error_experiment("bold")
        self.assertTrue(timeline["activated"])
        self.assertEqual(timeline["first_wrong_result"], 48)
        self.assertEqual(timeline["shadow_events_before_repeated_exposure"], timeline["shadow_events_after_repeated_exposure"])
        self.assertEqual(timeline["generated_recognizer_count"], 1)
        self.assertEqual(timeline["formula_after_repeated_exposure"], "velocity*time")
        self.assertFalse(timeline["learned_from_error"])


if __name__ == "__main__":
    unittest.main()
