import unittest

from ruleintel.core import ResponseStatus
from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService
from ruleintel.system import RuleIntelligenceSystem


def role_for(proposal, abstract_role):
    if proposal.payload.get("role_binding_mode") == "structural_abstract":
        return abstract_role
    reverse = {abstract: legacy for legacy, abstract in proposal.payload.get("structural_legacy_role_aliases", {}).items()}
    return reverse.get(abstract_role, abstract_role)


def select_generated(proposal, gate, operation, left=None, right=None):
    matches = []
    for row in proposal.payload["hypothesis_space"]:
        if row["operation"] != operation or row.get("scale") != 1:
            continue
        if left is not None and row.get("left") != role_for(proposal, left):
            continue
        if right is not None and row.get("right") != role_for(proposal, right):
            continue
        matches.append(row)
    assert len(matches) == 1, (operation, left, right, len(matches), proposal.payload["structural_group_key"])
    OracleSelectionService(gate).select(proposal.proposal_id, matches[0]["hypothesis_id"], "r26合成探针oracle")


def activate(train, operation, left=None, right=None):
    system, gate, clusters, proposals = prepare_induction_from_texts(train)
    assert len(clusters) == 1, [(cluster.get("structural_group_key"), len(cluster["events"])) for cluster in clusters]
    select_generated(proposals[0], gate, operation, left, right)
    return system, proposals[0]


def assert_suppressed(testcase, response, report_type):
    testcase.assertNotEqual(response.status, ResponseStatus.ANSWERED)
    testcase.assertIsNone((response.payload or {}).get("result"))
    gate = (response.payload or {}).get("premise_gate") or {}
    testcase.assertEqual(gate.get("action"), "suppress_answer")
    testcase.assertIn(report_type, gate.get("trigger_report_types", []))
    testcase.assertEqual((response.epistemology or {}).get("outcome"), "premise_conflict_refusal")
    testcase.assertIn("前提", response.render())
    chain = (response.payload or {}).get("approval_to_suppression_causal_chain") or {}
    testcase.assertTrue(chain.get("negative_evidence_references"), chain)
    testcase.assertIn("negative_premise_report_matched", chain.get("ordered_causal_links", []))


def assert_corrected(testcase, response, report_type, expected_result=None):
    testcase.assertEqual(response.status, ResponseStatus.ANSWERED)
    if expected_result is not None:
        testcase.assertEqual((response.payload or {}).get("result"), expected_result)
    gate = (response.payload or {}).get("premise_gate") or {}
    testcase.assertEqual(gate.get("action"), "corrected_answer")
    testcase.assertIn(report_type, gate.get("trigger_report_types", []))
    testcase.assertEqual((response.epistemology or {}).get("outcome"), "premise_corrected_answer")
    testcase.assertIn("纠正前提", response.render())
    testcase.assertIn("修正后结果", response.render())
    testcase.assertNotIn("假设结果=", response.render())
    chain = (response.payload or {}).get("approval_to_correction_causal_chain") or {}
    testcase.assertTrue(chain.get("premise_report_ids"), chain)
    testcase.assertIn("explicit_corrected_answer", chain.get("ordered_causal_links", []))


class R26PremiseGateTests(unittest.TestCase):
    def test_comparison_positive_negative_correction_and_causal_chain(self):
        train = [
            "玄杆10米，仑杆7米，玄杆比仑杆长，二者相差多少",
            "珂绳12米，珀绳8米，珂绳比珀绳长，两者相差多少",
        ]
        system, proposal = activate(train, "subtract", "u:quantity@cmp_asserted_greater", "u:quantity@cmp_asserted_lesser")

        clean = system.ask("珞管9米，璜管4米，珞管比璜管长，二者相差多少")
        self.assertEqual(clean.status, ResponseStatus.ANSWERED)
        self.assertEqual(clean.payload["result"], 5)
        self.assertEqual(clean.payload["premise_gate"]["action"], "allow")
        self.assertIn("premise_gate_execution_precondition_allow", clean.payload["approval_causal_chain"]["ordered_causal_links"])

        system.new_session()
        corrected = system.ask("珞管4米，璜管9米，珞管比璜管长，二者相差多少")
        self.assertEqual(corrected.status, ResponseStatus.ANSWERED)
        self.assertEqual(corrected.payload["result"], 5)
        self.assertEqual(corrected.payload["premise_gate"]["action"], "corrected_answer")
        self.assertEqual(corrected.epistemology["outcome"], "premise_corrected_answer")
        self.assertIn("纠正前提", corrected.render())
        self.assertNotIn("假设结果=", corrected.render())
        self.assertTrue(corrected.payload["approval_to_correction_causal_chain"]["premise_report_ids"])

        system.new_session()
        directional = system.ask("珞管4米，璜管9米，珞管比璜管长多少")
        assert_suppressed(self, directional, "comparison_order_contradiction")
        self.assertIsNone(directional.payload.get("result"))

    def test_partwhole_feasible_answer_and_infeasible_zero_fabrication(self):
        train = [
            "玄箱共2升，卤水500毫升，卤水在玄箱中占多少",
            "珀罐共3升，乳液900毫升，乳液在珀罐中占多少",
        ]
        system, _proposal = activate(train, "divide", "u:quantity@partwhole_part", "u:quantity@partwhole_whole")
        feasible = system.ask("珞池共4升，原液1升，原液在珞池中占多少")
        self.assertEqual(feasible.status, ResponseStatus.ANSWERED)
        self.assertEqual((feasible.payload["result"], feasible.payload["unit"]), (0.25, "1"))
        system.new_session()
        impossible = system.ask("珞池共1升，原液2升，原液在珞池中占多少")
        assert_suppressed(self, impossible, "part_whole_contradiction")

    def test_change_positive_negative_and_neutral_correction(self):
        train = [
            "玄温从10度升高到13度，变化多少",
            "珀温从20度升高到26度，变化多少",
        ]
        system, _proposal = activate(train, "subtract", "u:quantity@change_end", "u:quantity@change_start")
        clean = system.ask("珞温从30度升高到35度，变化多少")
        self.assertEqual(clean.status, ResponseStatus.ANSWERED)
        self.assertEqual(clean.payload["result"], 5)
        system.new_session()
        corrected = system.ask("珞温从35度升高到30度，变化多少")
        self.assertEqual(corrected.status, ResponseStatus.ANSWERED)
        self.assertEqual(corrected.payload["result"], 5)
        self.assertEqual(corrected.epistemology["outcome"], "premise_corrected_answer")
        self.assertIn("下降", corrected.render())
        system.new_session()
        directional = system.ask("珞温从35度增加到30度，增加了多少")
        assert_corrected(self, directional, "change_direction_contradiction", 5)

    def test_difference_ratio_final_and_net_coverage_positive(self):
        diff_system, _ = activate([
            "玄杆8米，仑杆5米，两者相差多少米",
            "珂绳7米，珀绳4米，二者相差多少米",
        ], "absdiff")
        diff = diff_system.ask("珞轨11米，璜轨6米，两者相差多少米")
        self.assertEqual((diff.status.value, diff.payload.get("result")), ("answered", 5))

        ratio_system, _ = activate([
            "玄杆8米，仑杆4米，玄杆是仑杆的几倍",
            "珂绳6米，珀绳3米，珂绳是珀绳的几倍",
        ], "divide", "u:quantity@cmp_ratio_numerator", "u:quantity@cmp_ratio_denominator")
        ratio = ratio_system.ask("珞轨9米，璜轨3米，珞轨是璜轨的几倍")
        self.assertEqual((ratio.status.value, ratio.payload.get("result")), ("answered", 3.0))

        final_system, _ = activate([
            "玄位一开始是10米，上升了2米，下降了1米，最终是多少米",
            "珀量一开始是20千克，增加了4千克，减少了3千克，最终是多少千克",
        ], "sequence_final_state")
        final = final_system.ask("珞温一开始是11度，上升了2度，下降了5度，最终是多少度")
        self.assertEqual((final.status.value, final.payload.get("result")), ("answered", 8))

        net_system, _ = activate([
            "玄位一开始是10米，上升了2米，下降了1米，净变化多少米",
            "珀量一开始是20千克，增加了4千克，减少了3千克，净变化多少千克",
        ], "sequence_net")
        net = net_system.ask("珞温一开始是11度，上升了2度，下降了5度，净变化多少度")
        self.assertEqual((net.status.value, net.payload.get("result")), ("answered", -3))

    def test_surface_compositional_coverage_extensions_for_diff_ratio_and_final_state(self):
        diff_system, _ = activate([
            "玄槽8米，仑槽5米，二者差值是多少米",
            "珂槽7米，珀槽4米，两者差几米",
        ], "absdiff")
        diff = diff_system.ask("珞槽11米，璜槽6米，二者差值是多少米")
        self.assertEqual((diff.status.value, diff.payload.get("result")), ("answered", 5))

        ratio_system, _ = activate([
            "玄索8米，仑索4米，玄索相当于仑索的几倍",
            "珂索6米，珀索3米，珂索相当于珀索的几倍",
        ], "divide", "u:quantity@cmp_ratio_numerator", "u:quantity@cmp_ratio_denominator")
        ratio = ratio_system.ask("珞索9米，璜索3米，珞索相当于璜索的几倍")
        self.assertEqual((ratio.status.value, ratio.payload.get("result")), ("answered", 3.0))

        final_system, _ = activate([
            "玄位最初是10米，先上升2米，再下降1米，现在是多少米",
            "珀位初始为20米，先增加4米，然后减少3米，最后是多少米",
        ], "sequence_final_state")
        final = final_system.ask("珞位最初是11米，先上升2米，再下降5米，现在是多少米")
        self.assertEqual((final.status.value, final.payload.get("result")), ("answered", 8))

    def test_cumulative_direction_boundary_and_mixed_units(self):
        train = [
            "玄位从1米上升到2米，再下降到1.5米，最后上升到1.8米，累计下降多少米",
            "珀量从10千克增加到15千克，再减少到12千克，最后增加到14千克，累计减少多少千克",
        ]
        system, _ = activate(train, "sequence_cumulative_direction")
        clean = system.ask("珞温从20度上升到30度，再下降到25度，最后上升到28度，累计下降多少度")
        self.assertEqual((clean.status.value, clean.payload.get("result")), ("answered", 5))
        system.new_session()
        impossible = system.ask("珞温从20度上升到30度，再上升到35度，最后上升到38度，累计下降多少度")
        assert_suppressed(self, impossible, "change_direction_contradiction")

        sum_system, _ = activate([
            "玄段1米，仑段50厘米，两段一共多少",
            "珂段2米，珀段25厘米，两段一共多少",
        ], "add_n")
        mixed = sum_system.ask("珞段3米，璜段40厘米，两段一共多少")
        self.assertEqual((mixed.status.value, mixed.payload.get("result"), mixed.payload.get("unit")), ("answered", 3.4, "米"))

    def test_nonnumeric_conflict_response_rebuilds_epistemology_after_premise_envelope_attachment(self):
        response = RuleIntelligenceSystem().ask("珞池共1升，原液2升，原液在珞池中占多少")
        self.assertNotEqual(response.status, ResponseStatus.ANSWERED)
        self.assertIsNone((response.payload or {}).get("result"))
        self.assertIn("part_whole_contradiction", [row.get("report_type") for row in response.epistemology["triggered_issues"]])
        self.assertEqual(response.epistemology, response.payload["epistemology"])

    def test_incompatible_aggregate_reference_noise_and_missing_data_are_explicitly_nonnumeric(self):
        system = RuleIntelligenceSystem()
        incompatible = system.ask("玄板长8米，炭块重4千克，一共多少")
        self.assertNotEqual(incompatible.status, ResponseStatus.ANSWERED)
        self.assertIsNone((incompatible.payload or {}).get("result"))
        self.assertIn("不可比", incompatible.render())
        self.assertIn(incompatible.epistemology["outcome"], {"explained_refusal", "unanswered_boundary"})

        hallucinated = system.ask("那根玄管有多长？")
        self.assertEqual(hallucinated.status, ResponseStatus.NEED_INPUT)
        self.assertFalse(hallucinated.payload["fabricated_value"])
        self.assertIsNone(hallucinated.payload.get("result"))
        self.assertEqual(hallucinated.epistemology["outcome"], "missing_slot_prompt")

        noise = system.ask("小明为什么生气")
        self.assertNotEqual(noise.status, ResponseStatus.ANSWERED)
        self.assertIsNone(noise.payload.get("result"))
        self.assertTrue(noise.payload.get("noise_class"))
        self.assertNotEqual(noise.epistemology["outcome"], "ordinary_answer")

        missing = system.ask("甲比乙多5千克，甲是多少千克？")
        self.assertNotEqual(missing.status, ResponseStatus.ANSWERED)
        self.assertIsNone(missing.payload.get("result"))
        self.assertNotEqual(missing.epistemology["outcome"], "ordinary_answer")


if __name__ == "__main__":
    unittest.main()
