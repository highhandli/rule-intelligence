import unittest

from ruleintel.core import ResponseStatus
from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService, extract_numeric_slots, structural_relation_analysis
from ruleintel.premise_truth import PremiseTruthReporter
from ruleintel.system import RuleIntelligenceSystem


class R21ConversationFlowTests(unittest.TestCase):
    def test_pending_seed_question_does_not_swallow_structurally_complete_new_problem(self):
        system = RuleIntelligenceSystem()
        first = system.ask("查湿度")
        self.assertEqual(first.status, ResponseStatus.NEED_INPUT)
        second = system.ask("红管长2米，蓝管长150厘米，红管比蓝管长多少？")
        self.assertNotEqual(second.status, ResponseStatus.NEED_INPUT)
        self.assertNotIn("挂起问题", second.text)
        self.assertIn("4:syntax_analysis", second.trace)

    def test_greenhouse_seed_does_not_capture_quantity_change_problem(self):
        system = RuleIntelligenceSystem()
        response = system.ask("气温从5度上升到12度，又下降到8度，一共上升了多少度？")
        self.assertNotEqual(response.domain, "greenhouse")
        self.assertNotIn("棚号", response.missing)

    def test_noise_is_not_arithmetic_and_does_not_fill_pending(self):
        system = RuleIntelligenceSystem()
        system.ask("查湿度")
        noise = system.ask("嗯")
        self.assertEqual(noise.status, ResponseStatus.NO_EVIDENCE)
        self.assertIsNotNone(system.session.pending)
        self.assertTrue(system.session.pending.active)

    def test_nonbusiness_noise_routes_independently_and_later_slot_still_completes_pending(self):
        system = RuleIntelligenceSystem()
        system.ask("查湿度")
        noise = system.ask("小明为什么生气")
        self.assertNotEqual(noise.status, ResponseStatus.NEED_INPUT)
        self.assertEqual(noise.payload.get("noise_class"), "open_general_knowledge_question")
        self.assertTrue(system.session.pending.active)
        completion = system.ask("二号")
        self.assertEqual(completion.status, ResponseStatus.ANSWERED)
        self.assertEqual(completion.payload.get("greenhouse"), "2")


class R21LongRangeReferenceTests(unittest.TestCase):
    def test_single_source_recall_uses_memory_with_audit_chain(self):
        system = RuleIntelligenceSystem()
        system.ask("红管长2米。")
        response = system.ask("刚才说的红管长度是多少？")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertIn("2", response.text)
        chain = response.payload.get("reference_resolution_chain")
        self.assertTrue(chain)
        self.assertEqual(chain[0]["source_turn"], 1)
        self.assertIn("红管", chain[0]["entity"])

    def test_referential_comparison_injects_prior_values_before_control_plane(self):
        system = RuleIntelligenceSystem()
        system.ask("红管长2米。")
        system.ask("蓝管长150厘米。")
        response = system.ask("那两根管子相差多少？")
        routed_text = system.control_plane.buffer.items[-1].text
        self.assertIn("2", routed_text)
        self.assertIn("150", routed_text)
        self.assertIn("reference_resolution", response.payload.get("preprocessing", ""))

    def test_multi_source_category_aggregate_injects_all_matching_latest_facts(self):
        system = RuleIntelligenceSystem()
        system.ask("红管长2米。")
        system.ask("蓝管长150厘米。")
        system.ask("绿管长80厘米。")
        system.ask("这三根管子一共多长？")
        routed_text = system.control_plane.buffer.items[-1].text
        self.assertIn("2", routed_text)
        self.assertIn("150", routed_text)
        self.assertIn("80", routed_text)

    def test_conflict_update_uses_latest_value_and_exposes_superseded_lineage(self):
        system = RuleIntelligenceSystem()
        system.ask("红管长2米。")
        system.ask("红管长3米。")
        response = system.ask("刚才说的红管长度是多少？")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertIn("3", response.text)
        self.assertNotIn("2米", response.text)
        chain = response.payload.get("reference_resolution_chain")
        self.assertEqual(chain[0]["conflict_policy"], "latest_value_wins")
        self.assertTrue(chain[0]["superseded"])

    def test_reference_to_never_seen_entity_asks_for_slot_not_fabrication(self):
        system = RuleIntelligenceSystem()
        response = system.ask("那根红管有多长？")
        self.assertEqual(response.status, ResponseStatus.NEED_INPUT)
        self.assertFalse(response.payload.get("fabricated_value"))

    def test_same_entity_can_hold_distinct_quantity_dimensions_without_erasure(self):
        system = RuleIntelligenceSystem()
        system.ask("红管长2米。")
        system.ask("红管重5千克。")
        length = system.ask("红管有多长？")
        weight = system.ask("红管有多重？")
        self.assertIn("2", length.text)
        self.assertIn("5", weight.text)


class R21SemanticCompletenessTests(unittest.TestCase):
    def test_final_minus_initial_phrase_parses_as_net_change_sequence(self):
        text = "水位从1.5米上升到2.8米，又下降到2米，最终比最初高多少米？"
        analysis = structural_relation_analysis(text, extract_numeric_slots(text))
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis["kind"], "change_sequence_net")
        self.assertEqual(analysis["evidence"]["parse_mode"], "semantic_compositional")

    def test_ordinal_aggregate_collective_count_does_not_overfilter_operands(self):
        text = "第一段演出20分钟，第二段演出150秒，第三段演出5分钟，三段一共多长时间？"
        analysis = structural_relation_analysis(text, extract_numeric_slots(text))
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis["kind"], "aggregate_sum")
        self.assertEqual(analysis["evidence"]["parse_mode"], "semantic_compositional")
        self.assertEqual(len(analysis["role_map"]), 3)

    def test_unseen_measure_nouns_do_not_split_same_structural_family(self):
        first_text = "甲板的舷厚8厘米，乙板的舷厚5厘米，甲比乙厚多少？"
        second_text = "甲库的储深8米，乙库的储深5米，甲比乙深多少？"
        first = structural_relation_analysis(first_text, extract_numeric_slots(first_text))
        second = structural_relation_analysis(second_text, extract_numeric_slots(second_text))
        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        self.assertEqual(first["key"], second["key"])

    def test_unseen_measure_noun_is_uniform_across_ratio_partwhole_aggregate_and_change_layers(self):
        rows = {
            "comparison": "甲物的泓度8米，乙物的泓度5米，甲物比乙物的泓度多多少？",
            "ratio": "甲物的泓度是乙物的泓度的几倍，甲物8米，乙物4米？",
            "aggregate": "甲物的泓度8米，乙物的泓度5米，两者一共多少米？",
            "partwhole": "甲物的泓度8米，其中的乙部泓度5米，乙部占甲物的几分之几？",
            "change": "水位泓度从8米上升到10米，又下降到9米，最终比最初高多少米？",
        }
        analyses = {}
        for layer, text in rows.items():
            analyses[layer] = structural_relation_analysis(text, extract_numeric_slots(text))
            self.assertIsNotNone(analyses[layer], layer)
            self.assertEqual(analyses[layer]["evidence"]["parse_mode"], "semantic_compositional", layer)
        self.assertEqual(analyses["comparison"]["kind"], "cmpdiff")
        self.assertEqual(analyses["ratio"]["kind"], "cmpratio")
        self.assertEqual(analyses["aggregate"]["kind"], "aggregate_sum")
        self.assertEqual(analyses["partwhole"]["kind"], "partwhole_ratio")
        self.assertEqual(analyses["change"]["kind"], "change_sequence_net")

    def test_net_change_direction_variants_share_structural_family_key(self):
        base = "水位从8米上升到10米，又下降到9米，{}"
        variants = [
            base.format("水位净增加多少米？"),
            base.format("最终比最初高多少米？"),
            base.format("水位净减少多少米？"),
        ]
        analyses = [structural_relation_analysis(text, extract_numeric_slots(text)) for text in variants]
        self.assertTrue(all(analysis and analysis["kind"] == "change_sequence_net" for analysis in analyses))
        self.assertEqual(len({analysis["key"] for analysis in analyses}), 1)
        self.assertEqual(len({analysis["evidence"]["net_direction"] for analysis in analyses}), 2)


    def test_mixed_sequence_cumulative_direction_is_not_pairwise_endpoint_false_positive(self):
        text = "水位从10米上升到15米，再下降到12米，累计下降多少米？"
        reports = PremiseTruthReporter().inspect(text)
        self.assertEqual([report.report_type for report in reports], [])


    def test_direct_total_quantity_assertion_is_not_false_collective_memory_reference(self):
        system = RuleIntelligenceSystem()
        first = system.ask("团队士气提升了很多，产能比上月多出不少，今年总共12个月")
        second = system.ask("他占了很大便宜，村里一共350人")
        self.assertNotEqual(first.reason, "collective_reference_without_matching_memory")
        self.assertNotEqual(second.reason, "collective_reference_without_matching_memory")


    def test_nested_distributive_count_question_does_not_become_additive_aggregate(self):
        text = "一个学校有3个班级，每个班级有5个小组，每个小组有8人，学校一共有多少人？"
        analysis = structural_relation_analysis(text, extract_numeric_slots(text))
        self.assertFalse(analysis and analysis["kind"] == "aggregate_sum")

    def test_seed_firing_and_noncapture_are_audit_visible(self):
        system = RuleIntelligenceSystem()
        in_scope = system.ask("一棚湿度多少")
        self.assertEqual(in_scope.domain, "greenhouse")
        self.assertEqual(in_scope.payload["seed_firing_audit"]["boundary_decision"], "in_scope_capture")
        out_scope = system.ask("气温从5度上升到12度，又下降到8度，一共上升了多少度？")
        self.assertEqual(out_scope.payload["seed_firing_audit"]["boundary_decision"], "out_of_scope_not_captured")


class R21ColdRepairRegressionTests(unittest.TestCase):
    def test_non_greenhouse_temperature_declaration_and_entity_query_are_not_seed_captured(self):
        system = RuleIntelligenceSystem()
        declaration = system.ask("说一下，水温的温度为38.9度。")
        self.assertNotEqual(declaration.domain, "greenhouse")
        self.assertNotIn("棚号", declaration.text)
        query = system.ask("空灵的温度是多少")
        self.assertNotEqual(query.domain, "greenhouse")
        self.assertNotIn("棚号", query.text)

    def test_explicit_plural_named_entities_are_not_routed_to_greenhouse_pronoun_resolver(self):
        system = RuleIntelligenceSystem()
        system.ask("说一下，炉温的温度为38.9度。")
        system.ask("水温的温度为46.1度。")
        response = system.ask("前面说的炉温和水温，它们的温度一共多少")
        self.assertNotEqual(response.status, ResponseStatus.NEED_INPUT)
        routed_text = system.control_plane.buffer.items[-1].text
        self.assertIn("38.9", routed_text)
        self.assertIn("46.1", routed_text)

    def test_cross_version_temporal_change_is_computed_from_explicit_fact_history(self):
        system = RuleIntelligenceSystem()
        system.ask("甲水的浊度7.3度，记一下。")
        system.ask("甲水的浊度是19.4度。")
        response = system.ask("甲水的浊度变化了多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertIn("12.1", response.text)
        chain = response.payload.get("reference_resolution_chain") or []
        self.assertTrue(any(row.get("value") == 7.3 for row in chain))
        self.assertTrue(any(row.get("value") == 19.4 for row in chain))

    def test_arithmetic_problem_operands_do_not_overwrite_explicit_memory_facts(self):
        system = RuleIntelligenceSystem()
        system.ask("记录一条数据，粮袋的重量是53千克。")
        system.ask("乙袋的重量20千克，粮袋的重量16千克，两者相差多少")
        response = system.ask("上次说的那个粮袋，它的重量是多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertIn("53", response.text)
        self.assertNotIn("16kg", response.text)

    def test_arithmetic_problem_operands_do_not_create_or_overwrite_stone_memory_fact(self):
        system = RuleIntelligenceSystem()
        system.ask("石块的硬度20.4度，记一下。")
        system.ask("甲水的浊度9度，石块的硬度24度，两者相差多少")
        response = system.ask("上次说的那个石块，它的硬度是多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertIn("20.4", response.text)
        self.assertNotIn("24degree", response.text)

    def test_change_sequence_arithmetic_does_not_create_direction_verb_memory_entities(self):
        system = RuleIntelligenceSystem()
        system.ask("钢丝一开始是10度，下降了1度，上升了1度，上升了2度，一共上升了多少")
        keys = [fact.entity_key for fact in system.session.quantity_facts]
        self.assertNotIn("上升了", keys)
        self.assertNotIn("下降了", keys)

    def test_combined_aggregate_surface_variant_is_semantic_aggregate_not_positional_fallback(self):
        text = "庚号绳的长度2.7米，红绳的长度16.1米，紫绳的长度12.4米，戊号杆的长度6.5米，合起来是多少"
        analysis = structural_relation_analysis(text, extract_numeric_slots(text))
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis["kind"], "aggregate_sum")
        self.assertEqual(analysis["evidence"]["parse_mode"], "semantic_compositional")
        self.assertEqual(len(analysis["role_map"]), 4)

    def test_sequence_final_state_is_a_distinct_compositional_question_mode(self):
        text = "地温一开始是10度，下降了1度，上升了7度，最终是多少"
        analysis = structural_relation_analysis(text, extract_numeric_slots(text))
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis["kind"], "change_sequence_final_state")
        self.assertEqual(analysis["evidence"]["question_mode"], "final_state")

    def test_sequence_final_state_oracle_path_computes_initial_plus_signed_steps(self):
        train = [
            "地温一开始是10度，下降了1度，上升了7度，最终是多少",
            "水温一开始是20度，上升了2度，下降了5度，最终是多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(train)
        self.assertEqual(len(clusters), 1)
        matches = [item for item in proposals[0].payload["hypothesis_space"] if item["operation"] == "sequence_final_state" and item.get("scale") == 1]
        self.assertEqual(len(matches), 1)
        OracleSelectionService(gate).select(proposals[0].proposal_id, matches[0]["hypothesis_id"], "r21修复测试oracle")
        response = system.ask("油温一开始是11度，上升了2度，下降了5度，最终是多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual((response.payload["result"], response.payload["unit"]), (8, "degree"))


class R21CountRestatementTests(unittest.TestCase):
    """Regression tests for the superseded-value revisit defect.

    Downstream field evidence (rule-intelligence-vision-box, video counting
    stream): when a count returned to a value seen in an earlier, already
    superseded declaration, the restatement dedupe matched the inactive
    historical fact and skipped creating a new one — the active fact stayed
    at the intervening value and recall answers lagged one update behind.
    """

    @staticmethod
    def _count_answer(system):
        return system.ask("人物的数量是多少？").text

    def test_restatement_of_current_value_is_identity_not_new_fact(self):
        system = RuleIntelligenceSystem()
        system.ask("画面中人物的数量=14个。")
        first = self._count_answer(system)
        self.assertIn("14", first)
        self.assertIn("第1轮", first)
        system.ask("画面中人物的数量=14个。")
        restated = self._count_answer(system)
        self.assertIn("14", restated)
        self.assertIn("第1轮", restated)

    def test_revisit_of_superseded_value_creates_new_active_fact(self):
        system = RuleIntelligenceSystem()
        system.ask("画面中人物的数量=14个。")
        self._count_answer(system)
        system.ask("画面中人物的数量=13个。")
        changed = self._count_answer(system)
        self.assertIn("13", changed)
        system.ask("画面中人物的数量=14个。")
        revisited = self._count_answer(system)
        self.assertIn("14", revisited)
        self.assertNotIn("第1轮", revisited)

    def test_novel_value_update_still_supersedes(self):
        system = RuleIntelligenceSystem()
        system.ask("画面中人物的数量=14个。")
        self._count_answer(system)
        system.ask("画面中人物的数量=20个。")
        updated = self._count_answer(system)
        self.assertIn("20", updated)


if __name__ == "__main__":
    unittest.main()
