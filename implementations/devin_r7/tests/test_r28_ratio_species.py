import unittest

from ruleintel.core import ResponseStatus
from ruleintel.hypothesis_induction import structural_relation_analysis
from ruleintel.system import RuleIntelligenceSystem
from tests.test_r26_premise_gate import activate, assert_suppressed


def activate_ratio(train):
    return activate(train, "divide", "u:quantity@cmp_ratio_numerator", "u:quantity@cmp_ratio_denominator")


class R28RatioSpeciesTests(unittest.TestCase):
    def test_anaphoric_surface_forward_reverse_and_noise_variants(self):
        forward_system, _ = activate_ratio([
            "玄杆8米，仑杆4米，前者相当于后者的几倍",
            "珂绳6米，珀绳3米，前者相当于后者的几倍",
        ])
        cases = [
            ("珞轨9米，璜轨3米，前者相当于后者的几倍", 3.0),
            ("璜轨3米，珞轨9米，前者相当于后者的几倍", 1 / 3),
            ("珞轨9米，璜轨3米，前者不是和后者的差，而是相当于后者的几倍", 3.0),
        ]
        for text, expected in cases:
            response = forward_system.ask(text)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertAlmostEqual(response.payload["result"], expected)
            self.assertIsNone((response.payload.get("output_protocol") or {}).get("latent_capability_surfacing_failure"))
            forward_system.new_session()

        reverse_system, _ = activate_ratio([
            "玄杆8米，仑杆4米，后者相当于前者的几倍",
            "珂绳6米，珀绳3米，后者相当于前者的几倍",
        ])
        reverse_cases = [
            ("珞轨9米，璜轨3米，后者相当于前者的几倍", 1 / 3),
            ("璜轨3米，珞轨9米，后者相当于前者的几倍", 3.0),
        ]
        for text, expected in reverse_cases:
            response = reverse_system.ask(text)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertAlmostEqual(response.payload["result"], expected)
            reverse_system.new_session()

    def test_explicit_relative_and_quotient_surface_inverse_binding(self):
        relative_system, _ = activate_ratio([
            "玄杆8米，仑杆4米，玄杆相对于仑杆是多少倍",
            "珂绳6米，珀绳3米，珂绳相对于珀绳是多少倍",
        ])
        for text, expected in [
            ("珞轨9米，璜轨3米，珞轨相对于璜轨是多少倍", 3.0),
            ("璜轨3米，珞轨9米，珞轨相对于璜轨是多少倍", 3.0),
        ]:
            response = relative_system.ask(text)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertAlmostEqual(response.payload["result"], expected)
            self.assertEqual((response.payload.get("structural_activation") or {}).get("role_map", {}).get("u:quantity@cmp_ratio_numerator"), "u:米@珞轨")
            relative_system.new_session()

        inverse_system, _ = activate_ratio([
            "玄杆8米，仑杆4米，仑杆相对于玄杆是多少倍",
            "珂绳6米，珀绳3米，珀绳相对于珂绳是多少倍",
        ])
        inverse = inverse_system.ask("珞轨9米，璜轨3米，璜轨相对于珞轨是多少倍")
        self.assertEqual(inverse.status, ResponseStatus.ANSWERED)
        self.assertAlmostEqual(inverse.payload["result"], 1 / 3)

        quotient_system, _ = activate_ratio([
            "玄杆8米，仑杆4米，玄杆与仑杆的比值是多少",
            "珂绳6米，珀绳3米，珂绳与珀绳的比值是多少",
        ])
        quotient = quotient_system.ask("珞轨9米，璜轨3米，珞轨与璜轨的比值是多少")
        self.assertEqual(quotient.status, ResponseStatus.ANSWERED)
        self.assertEqual(quotient.payload["result"], 3.0)

    def test_anaphoric_extra_quantity_is_ambiguous_but_explicit_binding_ignores_distractor(self):
        system, _ = activate_ratio([
            "玄杆8米，仑杆4米，前者相当于后者的几倍",
            "珂绳6米，珀绳3米，前者相当于后者的几倍",
        ])
        ambiguous = system.ask("珞轨9米，璜轨3米，丙轨7米，前者相当于后者的几倍")
        self.assertNotEqual(ambiguous.status, ResponseStatus.ANSWERED)
        self.assertIsNone(ambiguous.payload.get("result"))

        explicit, _ = activate_ratio([
            "玄杆8米，仑杆4米，玄杆相对于仑杆是多少倍",
            "珂绳6米，珀绳3米，珂绳相对于珀绳是多少倍",
        ])
        bound = explicit.ask("珞轨9米，璜轨3米，丙轨7米，珞轨相对于璜轨是多少倍")
        self.assertEqual(bound.status, ResponseStatus.ANSWERED)
        self.assertEqual(bound.payload.get("result"), 3.0)

    def test_cross_unit_pure_ratio_is_normalized_not_rejected(self):
        system, _ = activate_ratio([
            "玄杆8米，仑杆4米，前者相当于后者的几倍",
            "珂绳6米，珀绳3米，前者相当于后者的几倍",
        ])
        response = system.ask("珞轨200厘米，璜轨4米，前者相当于后者的几倍")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 0.5)
        self.assertTrue(response.payload["unit_normalization"])
        self.assertNotIn("0.51", response.render())

    def test_four_cell_structural_species_are_distinct(self):
        pure = structural_relation_analysis("玄杆8米，仑杆4米，前者相当于后者的几倍")
        partwhole = structural_relation_analysis("玄箱共8升，卤水4升，卤水占玄箱的几分之几")
        violation = structural_relation_analysis("玄箱共4升，卤水8升，卤水占玄箱的几分之几")
        incompatible = structural_relation_analysis("玄杆8米，仑杆4千克，前者相当于后者的几倍")
        self.assertEqual(pure["evidence"]["semantic_species"], "pure_ratio")
        self.assertEqual(partwhole["evidence"]["semantic_species"], "partwhole_ratio")
        self.assertEqual(violation["evidence"]["semantic_species"], "partwhole_violation")
        self.assertEqual(incompatible["evidence"]["semantic_species"], "incompatible_dimensions_or_roles")

    def test_partwhole_kept_and_violation_or_incompatible_do_not_fabricate(self):
        partwhole_system, _ = activate([
            "玄箱共2升，卤水500毫升，卤水在玄箱中占多少",
            "珀罐共3升，乳液900毫升，乳液在珀罐中占多少",
        ], "divide", "u:quantity@partwhole_part", "u:quantity@partwhole_whole")
        feasible = partwhole_system.ask("珞池共4升，原液1升，原液在珞池中占多少")
        self.assertEqual((feasible.status.value, feasible.payload.get("result")), ("answered", 0.25))
        partwhole_system.new_session()
        violation = partwhole_system.ask("珞池共1升，原液2升，原液在珞池中占多少")
        assert_suppressed(self, violation, "part_whole_contradiction")
        self.assertFalse((violation.payload.get("output_protocol") or {}).get("latent_final_answer_in_nonanswer"))

        incompatible = RuleIntelligenceSystem().ask("玄杆8米，仑杆4千克，前者相当于后者的几倍")
        self.assertNotEqual(incompatible.status, ResponseStatus.ANSWERED)
        self.assertIsNone(incompatible.payload.get("result"))
        issues = (incompatible.payload.get("answerability") or {}).get("issues", [])
        self.assertIn("incompat", {row.get("family") for row in issues})
        self.assertIn("不可比", incompatible.render())

    def test_diff_and_sum_capabilities_are_not_collateral_damage(self):
        diff_system, _ = activate([
            "玄杆8米，仑杆5米，两者相差多少米",
            "珂绳7米，珀绳4米，二者相差多少米",
        ], "absdiff")
        diff = diff_system.ask("珞轨11米，璜轨6米，两者相差多少米")
        self.assertEqual((diff.status.value, diff.payload.get("result")), ("answered", 5))

        sum_system, _ = activate([
            "玄杆8米，仑杆5米，一共多少米",
            "珂绳7米，珀绳4米，一共多少米",
        ], "add_n", "u:quantity@aggregate_operand_pos1", "u:quantity@aggregate_operand_pos2")
        total = sum_system.ask("珞轨11米，璜轨6米，一共多少米")
        self.assertEqual((total.status.value, total.payload.get("result")), ("answered", 17.0))


if __name__ == "__main__":
    unittest.main()
