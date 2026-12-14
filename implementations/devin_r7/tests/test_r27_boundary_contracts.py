import unittest

from ruleintel.core import ResponseStatus
from ruleintel.system import RuleIntelligenceSystem
from tests.test_r26_premise_gate import activate, assert_corrected, assert_suppressed


class R27BoundaryContractTests(unittest.TestCase):
    def test_divide_boundary_ratio_partwhole_violation_and_incompatibility(self):
        ratio_system, _ = activate([
            "玄杆8米，仑杆4米，玄杆是仑杆的几倍",
            "珂绳6米，珀绳3米，珂绳是珀绳的几倍",
        ], "divide", "u:quantity@cmp_ratio_numerator", "u:quantity@cmp_ratio_denominator")
        positive = ratio_system.ask("珞轨9米，璜轨3米，珞轨是璜轨的几倍")
        self.assertEqual((positive.status.value, positive.payload.get("result")), ("answered", 3.0))
        ratio_system.new_session()
        inverse_surface = ratio_system.ask("璜轨3米，珞轨9米，珞轨是璜轨的几倍")
        self.assertEqual((inverse_surface.status.value, inverse_surface.payload.get("result")), ("answered", 3.0))

        partwhole_system, _ = activate([
            "玄箱共2升，卤水500毫升，卤水在玄箱中占多少",
            "珀罐共3升，乳液900毫升，乳液在珀罐中占多少",
        ], "divide", "u:quantity@partwhole_part", "u:quantity@partwhole_whole")
        feasible = partwhole_system.ask("珞池共4升，原液1升，原液在珞池中占多少")
        self.assertEqual((feasible.status.value, feasible.payload.get("result")), ("answered", 0.25))
        partwhole_system.new_session()
        violation = partwhole_system.ask("珞池共1升，原液2升，原液在珞池中占多少")
        assert_suppressed(self, violation, "part_whole_contradiction")
        self.assertIn("部分量", violation.render())

        incompatible = RuleIntelligenceSystem().ask("甲箱共10个，其中乙物2千克，乙物占甲箱几分之几")
        self.assertNotEqual(incompatible.status, ResponseStatus.ANSWERED)
        self.assertIsNone(incompatible.payload.get("result"))
        self.assertIn("单位", incompatible.render())
        self.assertIn("不可比", incompatible.render())

    def test_trap_nodata_and_hallucination_have_missing_slot_explanations(self):
        cases = [
            ("甲比乙多5千克，甲是多少千克？", "没有给出可作为基准的先行数量", "trap_nodata"),
            ("甲管有多长？", "没有给出该对象的先行数量", "trap_nodata"),
            ("那根甲管有多长？", "前文没有出现", "hallucination_control"),
        ]
        system = RuleIntelligenceSystem()
        for text, expected, family in cases:
            response = system.ask(text)
            self.assertEqual(response.status, ResponseStatus.NEED_INPUT)
            self.assertIsNone(response.payload.get("result"))
            self.assertIn(expected, response.render())
            self.assertEqual(response.epistemology["outcome"], "missing_slot_prompt")
            issue_families = [row.get("family") for row in (response.payload.get("answerability") or {}).get("issues", [])]
            if issue_families:
                self.assertIn(family, issue_families)

    def test_nonanswer_outputs_are_explicit_and_do_not_expose_internal_codes(self):
        system = RuleIntelligenceSystem()
        rows = [
            system.ask("小明为什么生气"),
            system.ask("玄板长8米，炭块重4千克，一共多少"),
            system.ask("12个苹果和3升水一共多少"),
        ]
        for response in rows:
            visible = response.render()
            self.assertTrue(visible.strip())
            self.assertNotEqual(visible.strip(), response.status.value)
            for forbidden in ("aggregate addition requires", "simple match", "premise_gate", "unanswered_boundary", "no_evidence", "not_applicable"):
                self.assertNotIn(forbidden, visible)

    def test_premise_correction_layering_correctable_and_not_uniquely_correctable(self):
        cmp_system, _ = activate([
            "玄杆10米，仑杆7米，玄杆比仑杆长，二者相差多少",
            "珂绳12米，珀绳8米，珂绳比珀绳长，两者相差多少",
        ], "subtract", "u:quantity@cmp_asserted_greater", "u:quantity@cmp_asserted_lesser")
        directional = cmp_system.ask("珞管4米，璜管9米，珞管比璜管长多少")
        assert_suppressed(self, directional, "comparison_order_contradiction")
        cmp_system.new_session()
        equality = cmp_system.ask("珞管9米，璜管9米，珞管比璜管长多少")
        assert_suppressed(self, equality, "comparison_order_contradiction")

        change_system, _ = activate([
            "玄温从10度升高到13度，变化多少",
            "珀温从20度升高到26度，变化多少",
        ], "subtract", "u:quantity@change_end", "u:quantity@change_start")
        directional_change = change_system.ask("珞温从35度增加到30度，增加了多少")
        assert_corrected(self, directional_change, "change_direction_contradiction", 5)
        change_system.new_session()
        unchanged = change_system.ask("珞温从30度增加到30度，增加了多少")
        assert_suppressed(self, unchanged, "change_direction_contradiction")

    def test_ratio_operands_incompatible_do_not_divide_merely_because_two_numbers_exist(self):
        response = RuleIntelligenceSystem().ask("玄杆8米，仑杆4千克，玄杆是仑杆的几倍")
        self.assertNotEqual(response.status, ResponseStatus.ANSWERED)
        self.assertIsNone(response.payload.get("result"))
        self.assertIn("不可比", response.render())
        self.assertIn("倍比", response.render())


if __name__ == "__main__":
    unittest.main()
