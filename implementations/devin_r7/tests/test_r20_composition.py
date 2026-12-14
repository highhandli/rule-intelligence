import unittest

from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService, structural_relation_analysis
from ruleintel.premise_truth import ComparisonSemanticsExtractor, PremiseTruthReporter
from ruleintel.auto_falsification import detect_input_contradictions


def select_exact(proposal, gate, predicate, approver="r20测试oracle"):
    matches = [item for item in proposal.payload["hypothesis_space"] if predicate(item)]
    assert len(matches) == 1, (matches, proposal.payload["hypothesis_space"][-10:])
    return OracleSelectionService(gate).select(proposal.proposal_id, matches[0]["hypothesis_id"], approver)


class R20CompositionTests(unittest.TestCase):
    def test_multioperand_aggregate_is_variadic_cross_domain_and_uncapped(self):
        texts = [
            "甲绳10米，乙绳5米，丙绳2米，三条绳一共长多少",
            "面粉袋重30千克，糖袋重10千克，米袋重20千克，三袋一共重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:aggregate_sum:units=compatible_dimension")
        analysis = structural_relation_analysis(texts[0])
        self.assertEqual(len(analysis["role_map"]), 3)
        self.assertEqual(analysis["evidence"]["parse_mode"], "semantic_compositional")
        select_exact(
            proposals[0], gate,
            lambda item: item["operation"] == "add_n" and item.get("scale") == 1,
        )
        response = system.ask("短片5分钟，广告45秒，片尾2分钟，花絮30秒，四段一共多长时间")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (495, "秒"))
        self.assertEqual(len(response.payload["structural_activation"]["role_map"]), 4)

    def test_variadic_aggregate_and_sequence_cluster_across_different_operand_counts(self):
        aggregate_texts = [
            "甲绳10米，乙绳5米，丙绳2米，三条绳一共长多少",
            "面粉袋重30千克，糖袋重10千克，米袋重20千克，豆袋重5千克，四袋一共重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(aggregate_texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0]["member_exact_signatures"]), 2)
        select_exact(proposals[0], gate, lambda item: item["operation"] == "add_n" and item.get("scale") == 1)
        response = system.ask("短片1分钟，广告30秒，片尾20秒，花絮10秒，彩蛋5秒，五段一共多长时间")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (125, "秒"))
        system.new_session()
        distractor = system.ask("甲绳10米，乙绳5米，丙绳2米，丁绳7米，甲绳乙绳丙绳一共长多少")
        self.assertEqual(distractor.status.value, "answered")
        self.assertEqual((distractor.payload["result"], distractor.payload["unit"]), (17, "米"))
        self.assertEqual(len(distractor.payload["structural_activation"]["unmapped_slots"]), 1)

        sequence_texts = [
            "水位从1米上升到2米，再下降到1.5米，最后上升到1.8米，水位净变化多少",
            "库存从10千克增加到15千克，再减少到12千克，最后增加到14千克，再减少到11千克，库存净变化多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(sequence_texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0]["member_exact_signatures"]), 2)
        select_exact(proposals[0], gate, lambda item: item["operation"] == "sequence_net" and item.get("scale") == 1)
        response = system.ask("油温从20度上升到30度，再下降到25度，最后上升到28度，再下降到26度，油温净变化多少")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (6, "degree"))

    def test_multistep_change_distinguishes_net_and_cumulative_directional_magnitude(self):
        net_text = "水位从1米上升到2米，再下降到1.5米，最后上升到1.8米，水位净变化多少"
        decrease_text = "水位从1米上升到2米，再下降到1.5米，最后上升到1.8米，水位累计下降了多少"
        net_analysis = structural_relation_analysis(net_text)
        decrease_analysis = structural_relation_analysis(decrease_text)
        self.assertEqual(net_analysis["kind"], "change_sequence_net")
        self.assertEqual(decrease_analysis["kind"], "change_sequence_cumulative")
        self.assertNotEqual(net_analysis["key"], decrease_analysis["key"])
        self.assertEqual(len(net_analysis["role_map"]), 4)
        self.assertEqual(decrease_analysis["evidence"]["cumulative_direction"], "decrease")

        system, gate, clusters, proposals = prepare_induction_from_texts([
            net_text,
            "库存从10千克增加到15千克，再减少到12千克，最后增加到14千克，库存净变化多少",
        ])
        self.assertEqual(len(clusters), 1)
        select_exact(proposals[0], gate, lambda item: item["operation"] == "sequence_net" and item.get("scale") == 1)
        response = system.ask("油温从20度上升到30度，再下降到25度，最后上升到28度，油温净变化多少")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (8, "degree"))

        system, gate, clusters, proposals = prepare_induction_from_texts([
            decrease_text,
            "库存从10千克增加到15千克，再减少到12千克，最后增加到14千克，库存累计减少了多少",
        ])
        self.assertEqual(len(clusters), 1)
        select_exact(proposals[0], gate, lambda item: item["operation"] == "sequence_cumulative_direction" and item.get("scale") == 1)
        response = system.ask("油温从20度上升到30度，再下降到25度，最后上升到28度，油温累计下降了多少")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (5, "degree"))

    def test_multistep_directed_step_magnitudes_not_treated_as_endpoint_states(self):
        pure_delta = "水位先上升2米，又下降1米，再上升0.5米，水位净变化多少"
        analysis = structural_relation_analysis(pure_delta)
        self.assertEqual(analysis["kind"], "change_sequence_net")
        system, gate, clusters, proposals = prepare_induction_from_texts([
            pure_delta,
            "库存先增加10千克，又减少4千克，再增加2千克，库存净变化多少",
        ])
        select_exact(proposals[0], gate, lambda item: item["operation"] == "sequence_net" and item.get("scale") == 1)
        response = system.ask("油温先上升5度，又下降2度，再上升3度，油温净变化多少")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (6, "degree"))

        mixed_baseline = "水位从10米上升2米，再下降1米，最后上升0.5米，水位净变化多少"
        system.new_session()
        mixed_response = system.ask(mixed_baseline)
        self.assertEqual(mixed_response.status.value, "answered")
        self.assertEqual((mixed_response.payload["result"], mixed_response.payload["unit"]), (1.5, "米"))

        cumulative_train = [
            "水位先上升2米，又下降1米，再上升0.5米，水位累计下降了多少",
            "库存先增加10千克，又减少4千克，再增加2千克，库存累计减少了多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(cumulative_train)
        select_exact(proposals[0], gate, lambda item: item["operation"] == "sequence_cumulative_direction" and item.get("scale") == 1)
        cumulative = system.ask("油温先上升5度，又下降2度，再上升3度，油温累计下降了多少")
        self.assertEqual(cumulative.status.value, "answered")
        self.assertEqual((cumulative.payload["result"], cumulative.payload["unit"]), (2, "degree"))
        absent_direction = PremiseTruthReporter().inspect("油温先上升5度，又上升2度，再上升3度，油温累计下降了多少")
        self.assertIn("change_direction_contradiction", [report.report_type for report in absent_direction])

    def test_directional_net_change_answer_sign_and_presupposition(self):
        train = [
            "水位从1米上升到2米，再下降到1.5米，最后上升到1.8米，水位净增加了多少",
            "库存从10千克增加到15千克，再减少到12千克，最后增加到14千克，库存净增加了多少",
        ]
        analysis = structural_relation_analysis(train[0])
        self.assertEqual(analysis["kind"], "change_sequence_net")
        self.assertEqual(analysis["evidence"]["net_direction"], "increase")
        system, gate, clusters, proposals = prepare_induction_from_texts(train)
        self.assertEqual(len(clusters), 1)
        select_exact(proposals[0], gate, lambda item: item["operation"] == "sequence_net" and item.get("scale") == 1)
        response = system.ask("油温从20度上升到30度，再下降到25度，最后上升到28度，油温净增加了多少")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (8, "degree"))

        false_text = "水温从20度上升到30度，再下降到25度，最后下降到18度，水温净增加了多少"
        reports = PremiseTruthReporter().inspect(false_text)
        self.assertIn("change_direction_contradiction", [report.report_type for report in reports])
        system.new_session()
        false_response = system.ask(false_text)
        self.assertEqual(false_response.status.value, "no_evidence")
        self.assertNotIn("result", false_response.payload)
        self.assertEqual(false_response.payload["premise_gate"]["action"], "suppress_answer")

    def test_multistep_cumulative_direction_presupposition_and_crossunit_normalization(self):
        no_downward = "水位从1米上升到2米，再上升到2.5米，最后上升到3米，水位累计下降了多少"
        reports = PremiseTruthReporter().inspect(no_downward)
        self.assertIn("change_direction_contradiction", [report.report_type for report in reports])

        train = [
            "水位从1米上升到2米，再下降到1.5米，最后上升到1.8米，水位累计下降了多少",
            "库存从10千克增加到15千克，再减少到12千克，最后增加到14千克，库存累计减少了多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(train)
        select_exact(proposals[0], gate, lambda item: item["operation"] == "sequence_cumulative_direction" and item.get("scale") == 1)
        response = system.ask("计时从0.5小时上升到1小时，再下降到45分钟，最后上升到50分钟，计时累计下降了多少")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (900, "秒"))
        self.assertTrue(response.payload["unit_normalization"])

    def test_inverse_comparison_true_positive_and_false_signed_flagged(self):
        texts = [
            "旗绳3米，晾衣绳2米，旗绳比晾衣绳长多少",
            "罐头750克，包装袋600克，罐头比包装袋重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        select_exact(
            proposals[0], gate,
            lambda item: item["operation"] == "subtract" and item["scale"] == 1 and item["left"] == "u:米@旗绳",
            approver="r20逆向测试oracle",
        )
        true_text = "水箱深40厘米，水池深0.6米，水箱比水池浅多少"
        true_inverse = system.ask(true_text)
        self.assertEqual(true_inverse.status.value, "answered")
        self.assertEqual((true_inverse.payload["result"], true_inverse.payload["unit"]), (0.2, "米"))
        self.assertEqual(PremiseTruthReporter().inspect(true_text), [])
        system.new_session()
        false_inverse = system.ask("水箱深60厘米，水池深0.4米，水箱比水池浅多少")
        self.assertEqual(false_inverse.status.value, "no_evidence")
        self.assertIsNone(false_inverse.payload.get("result"))
        self.assertEqual(false_inverse.payload["premise_gate"]["action"], "suppress_answer")
        self.assertIn("comparison_order_contradiction", [row["report_type"] for row in false_inverse.premise_truth["reports"]])
        speed_text = "甲车速度20米每秒，乙车速度30米每秒，甲车比乙车慢多少"
        self.assertEqual(detect_input_contradictions(speed_text), [])
        self.assertEqual(detect_input_contradictions("甲车速度20米每秒，甲车速度30米每秒")[0]["kind"], "duplicate_quantity_value")
        system.new_session()
        speed_inverse = system.ask(speed_text)
        self.assertEqual(speed_inverse.status.value, "answered")
        self.assertEqual((speed_inverse.payload["result"], speed_inverse.payload["unit"]), (10, "米每秒"))
        system.new_session()
        crossunit_speed = system.ask("甲车速度20m/s，乙车速度90km/h，甲车比乙车慢多少")
        self.assertEqual(crossunit_speed.status.value, "answered")
        self.assertEqual((crossunit_speed.payload["result"], crossunit_speed.payload["unit"]), (5, "米每秒"))
        self.assertTrue(crossunit_speed.payload["unit_normalization"])

    def test_unseen_measure_reference_and_entity_names_resolve_without_measure_noun_registry(self):
        text = "甲星轨展20米，乙星轨展10米，乙星轨的跨度是甲星轨的几分之几"
        analysis = structural_relation_analysis(text)
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis["kind"], "cmpratio")
        self.assertEqual(analysis["evidence"]["parse_mode"], "semantic_compositional")
        semantics = ComparisonSemanticsExtractor().extract(text)
        self.assertEqual(len(semantics.comparative_assertions), 1)

        novel_measure_comparison = "甲星舟载货量20吨，乙星舟载货量10吨，甲星舟比乙星舟重多少"
        novel_semantics = ComparisonSemanticsExtractor().extract(novel_measure_comparison)
        self.assertEqual(len(novel_semantics.comparative_assertions), 1)
        self.assertEqual(novel_semantics.comparative_assertions[0].asserted_order, "subject_gt_object")
        novel_analysis = structural_relation_analysis(novel_measure_comparison)
        self.assertEqual(novel_analysis["kind"], "cmpdiff")

    def test_gate_rejects_hypothesis_outside_versioned_space_but_accepts_legal_variadic_candidate(self):
        texts = [
            "甲绳10米，乙绳5米，丙绳2米，三条绳一共长多少",
            "面粉袋重30千克，糖袋重10千克，米袋重20千克，三袋一共重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        proposal = proposals[0]
        self.assertEqual(proposal.payload["rule_type"], "oracle_selected_hypothesis_space.v2")
        self.assertIn("space_schema_version", proposal.payload)
        with self.assertRaises(ValueError):
            OracleSelectionService(gate).select(proposal.proposal_id, "outside-space-legal-candidate", "r20门禁测试oracle")
        variadic = [item for item in proposal.payload["hypothesis_space"] if item["operation"] == "add_n" and item.get("scale") == 1]
        self.assertEqual(len(variadic), 1)
        record, approval = OracleSelectionService(gate).select(proposal.proposal_id, variadic[0]["hypothesis_id"], "r20门禁测试oracle")
        self.assertEqual(record.action, "select")
        self.assertIn(proposal.proposal_id, gate.approved_proposals)
        self.assertEqual(gate.approved_proposals[proposal.proposal_id].fingerprint(), approval.proposal_fingerprint)

    def test_aggregate_declared_count_mismatch_is_not_blindly_summed(self):
        ambiguous = "甲绳10米，乙绳5米，丙绳2米，丁绳7米，三者一共长多少"
        analysis = structural_relation_analysis(ambiguous)
        self.assertFalse(analysis and analysis["evidence"].get("parse_mode") == "semantic_compositional")
        texts = [
            "甲绳10米，乙绳5米，丙绳2米，三条绳一共长多少",
            "甲袋10kg，乙袋5kg，丙袋2kg，三袋一共重多少",
        ]
        system, _gate, _clusters, proposals = prepare_induction_from_texts(texts)
        aggregate = [
            item for item in proposals[0].payload["hypothesis_space"]
            if item["operation"] == "add_n" and item.get("scale") == 1
        ]
        select_exact(proposals[0], _gate, lambda row: row == aggregate[0])
        response = system.ask(ambiguous)
        self.assertNotEqual(response.status.value, "answered")

    def test_unparsed_variadic_numeric_collection_fallback_remains_visible(self):
        analysis = structural_relation_analysis("甲有3个苹果，乙有5个苹果，丙有2个苹果")
        self.assertEqual(analysis["evidence"]["parse_mode"], "generic_positional_fallback")
        self.assertIn("fallback_reason", analysis["evidence"])


if __name__ == "__main__":
    unittest.main()
