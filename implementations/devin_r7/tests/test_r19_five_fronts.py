import unittest

from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService, mine_relation_shapes, structural_relation_analysis
from ruleintel.learning import ShadowEvent
from ruleintel.premise_truth import ComparisonSemanticsExtractor, PremiseTruthReporter


def shadow_events(texts):
    return [ShadowEvent(text, "r19-test", tuple(), "five-front probe", created_at=index) for index, text in enumerate(texts)]


def role_for(proposal, abstract_role):
    if proposal.payload["role_binding_mode"] == "structural_abstract":
        return abstract_role
    reverse = {abstract: legacy for legacy, abstract in proposal.payload["structural_legacy_role_aliases"].items()}
    return reverse[abstract_role]


def select_binary(proposal, gate, operation, left_abstract, right_abstract, scale=1):
    left = role_for(proposal, left_abstract)
    right = role_for(proposal, right_abstract)
    matches = [
        item for item in proposal.payload["hypothesis_space"]
        if item["operation"] == operation and item["left"] == left and item["right"] == right and item["scale"] == scale
    ]
    assert len(matches) == 1, (operation, left, right, proposal.payload["role_binding_mode"], proposal.payload["structural_legacy_role_aliases"])
    return OracleSelectionService(gate).select(proposal.proposal_id, matches[0]["hypothesis_id"], "r19测试oracle")


class R19FiveFrontTests(unittest.TestCase):
    def test_fraction_ratio_roles_are_semantic_cross_domain_and_not_positional(self):
        texts = [
            "讲台长200厘米，课桌长120厘米，课桌的长度是讲台的几分之几",
            "水罐盛水90升，水桶盛水45升，水桶的水量是水罐的几分之几",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:cmpratio:units=compatible_dimension")
        analysis = structural_relation_analysis(texts[0])
        self.assertEqual(analysis["evidence"]["parse_mode"], "semantic_compositional")
        self.assertIn("u:quantity@cmp_ratio_numerator", analysis["role_map"])
        self.assertIn("u:quantity@cmp_ratio_denominator", analysis["role_map"])
        select_binary(proposals[0], gate, "divide", "u:quantity@cmp_ratio_numerator", "u:quantity@cmp_ratio_denominator")

        response = system.ask("水罐盛水90升，水桶盛水45升，水桶的水量是水罐的几分之几")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (0.5, "1"))
        system.new_session()
        inverted = system.ask("水罐盛水90升，水桶盛水45升，水罐的水量是水桶的几分之几")
        self.assertEqual(inverted.status.value, "answered")
        self.assertEqual((inverted.payload["result"], inverted.payload["unit"]), (2.0, "1"))

    def test_aggregate_sum_clusters_cross_domain_and_crossunit_activation_is_isomorphic(self):
        texts = [
            "讲台长200厘米，课桌长120厘米，讲台和课桌一共长多少",
            "面粉袋重30千克，糖袋重10千克，两袋一共重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:aggregate_sum:units=compatible_dimension")
        self.assertEqual(clusters[0]["frequency"], 2)
        select_binary(proposals[0], gate, "add", "u:quantity@aggregate_operand_pos1", "u:quantity@aggregate_operand_pos2")
        response = system.ask("短片5分钟，广告45秒，短片和广告一共多长时间")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (345, "秒"))
        self.assertTrue(response.payload["unit_normalization"])

    def test_crossunit_training_activates_sameunit_comparison_input(self):
        texts = [
            "旗绳3米，晾衣绳240厘米，旗绳比晾衣绳长多少",
            "罐头750克，包装袋0.6千克，罐头比包装袋重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:cmpdiff:units=compatible_dimension")
        select_binary(proposals[0], gate, "subtract", "u:quantity@cmp_asserted_greater", "u:quantity@cmp_asserted_lesser")
        response = system.ask("短片300秒，广告45秒，短片比广告长多少")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (255, "秒"))

    def test_difference_magnitude_is_semantic_cross_domain_and_crossunit(self):
        texts = [
            "甲绳10米，乙绳5米，甲绳和乙绳相差多少米",
            "面粉袋重30千克，糖袋重10千克，两袋相差多少千克",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:difference_magnitude:units=compatible_dimension")
        analysis = structural_relation_analysis(texts[0])
        self.assertEqual(analysis["evidence"]["parse_mode"], "semantic_compositional")
        select_binary(proposals[0], gate, "absdiff", "u:quantity@difference_operand_pos1", "u:quantity@difference_operand_pos2")
        response = system.ask("短片5分钟，广告45秒，短片和广告相差多长时间")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (255, "秒"))
        self.assertTrue(response.payload["unit_normalization"])

    def test_multiple_count_distractors_do_not_block_or_enter_aggregate_binding(self):
        texts = [
            "讲台长200厘米，课桌长120厘米，讲台和课桌一共长多少",
            "面粉袋重30千克，糖袋重10千克，两袋一共重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        select_binary(proposals[0], gate, "add", "u:quantity@aggregate_operand_pos1", "u:quantity@aggregate_operand_pos2")
        response = system.ask("车间有3台机器，仓库有5台机器，讲台长200厘米，课桌长120厘米，讲台和课桌一共长多少")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (320, "厘米"))
        activation = response.payload["structural_activation"]
        self.assertEqual(len(activation["unmapped_slots"]), 2)
        self.assertNotIn("台", "".join(sorted(response.evidence.bindings.keys())))

    def test_count_aggregate_question_binds_count_operands_not_length_distractors(self):
        texts = [
            "讲台长200厘米，课桌长120厘米，讲台和课桌一共长多少",
            "面粉袋重30千克，糖袋重10千克，两袋一共重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        select_binary(proposals[0], gate, "add", "u:quantity@aggregate_operand_pos1", "u:quantity@aggregate_operand_pos2")
        response = system.ask("车间有3台机器，仓库有5台机器，讲台长200厘米，课桌长120厘米，车间和仓库一共有多少台机器")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (8, "台"))
        activation = response.payload["structural_activation"]
        self.assertEqual(len(activation["unmapped_slots"]), 2)
        self.assertNotIn("厘米", "".join(sorted(response.evidence.bindings.keys())))

    def test_explicit_remainder_positions_are_dimension_independent_across_domains(self):
        texts = [
            "水箱有10升，倒出4升，还剩多少升",
            "库存有30千克，卖出10千克，还剩多少千克",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:remainder_difference:operands=compatible_dimension")
        self.assertEqual(clusters[0]["structural_member_rows"][0]["structural_roles"], clusters[0]["structural_member_rows"][1]["structural_roles"])
        select_binary(proposals[0], gate, "subtract", "u:quantity@operation_operand_pos1", "u:quantity@operation_operand_pos2")
        response = system.ask("会议有60分钟，已用20分钟，还剩多少时间")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (40, "分钟"))

    def test_directional_change_answer_uses_question_orientation(self):
        texts = [
            "油温从200度下降到120度，下降了多少",
            "库存从80千克减少到45千克，减少了多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:change_delta:units=compatible_dimension")
        select_binary(proposals[0], gate, "subtract", "u:quantity@change_end", "u:quantity@change_start")
        response = system.ask("水位从2.5米下降到180厘米，下降了多少")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (0.7, "米"))
        self.assertEqual(response.payload["answer_semantics"]["question_direction"], "decrease")

    def test_opposite_change_question_presupposition_is_flagged_and_sign_follows_question(self):
        reporter = PremiseTruthReporter()
        text = "水温从20度上升到65度，水温下降了多少度"
        reports = reporter.inspect(text)
        self.assertTrue(reports)
        self.assertIn("change_direction_contradiction", [report.report_type for report in reports])

        train = [
            "油温从200度下降到120度，下降了多少",
            "库存从80千克减少到45千克，减少了多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(train)
        select_binary(proposals[0], gate, "subtract", "u:quantity@change_end", "u:quantity@change_start")
        response = system.ask(text)
        self.assertEqual(response.status.value, "answered")
        self.assertEqual(response.payload["result"], 45)
        self.assertEqual(response.payload["premise_gate"]["action"], "corrected_answer")
        self.assertIn("change_direction_contradiction", [row["report_type"] for row in response.premise_truth["reports"]])

    def test_width_depth_thickness_capacity_and_consumption_predicates_parse_compositionally(self):
        samples = [
            ("桌面宽80厘米，台面宽60厘米，桌面比台面宽多少", "subject_gt_object"),
            ("水箱深2米，水池深150厘米，水箱比水池深多少", "subject_gt_object"),
            ("钢板厚8厘米，木板厚5厘米，钢板比木板厚多少", "subject_gt_object"),
            ("甲瓶能装500毫升，乙瓶能装300毫升，甲瓶比乙瓶能装多少", "subject_gt_object"),
            ("甲车耗油8升，乙车耗油6升，甲车比乙车耗油多少", "subject_gt_object"),
        ]
        extractor = ComparisonSemanticsExtractor()
        for text, expected in samples:
            semantics = extractor.extract(text)
            self.assertEqual(len(semantics.comparative_assertions), 1, text)
            assertion = semantics.comparative_assertions[0]
            self.assertEqual(assertion.asserted_order, expected, text)
            self.assertEqual(assertion.direction_source, "compositional_scalar_polarity", text)

        inverse_samples = [
            ("桌面宽80厘米，台面宽60厘米，桌面比台面窄多少", "subject_lt_object"),
            ("水箱深2米，水池深150厘米，水箱比水池浅多少", "subject_lt_object"),
            ("钢板厚8厘米，木板厚5厘米，钢板比木板薄多少", "subject_lt_object"),
            ("甲瓶能装500毫升，乙瓶能装300毫升，甲瓶比乙瓶少装多少", "subject_lt_object"),
            ("甲车耗油8升，乙车耗油6升，甲车比乙车少耗多少", "subject_lt_object"),
        ]
        for text, expected in inverse_samples:
            semantics = extractor.extract(text)
            self.assertEqual(len(semantics.comparative_assertions), 1, text)
            assertion = semantics.comparative_assertions[0]
            self.assertEqual(assertion.asserted_order, expected, text)
            self.assertEqual(assertion.direction_source, "compositional_scalar_polarity", text)

    def test_scalar_comparison_is_not_misread_as_change_direction_presupposition(self):
        for text in [
            "甲 130 厘米 , 乙 120 厘米 , 甲比乙高多少",
            "甲130厘米，乙120厘米，甲比乙高多少",
        ]:
            semantics = ComparisonSemanticsExtractor().extract(text)
            self.assertEqual(len(semantics.comparative_assertions), 1, text)
            self.assertEqual(semantics.change_assertions, (), text)
            self.assertEqual(PremiseTruthReporter().inspect(text), [], text)

    def test_unparsed_numeric_collection_fallback_is_explicitly_visible(self):
        analysis = structural_relation_analysis("甲有3个苹果，乙有5个苹果")
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis["kind"], "numeric_collection")
        self.assertEqual(analysis["evidence"]["parse_mode"], "generic_positional_fallback")
        self.assertIn("fallback_reason", analysis["evidence"])

    def test_explicit_sum_and_ratio_do_not_overabstract_into_one_cluster(self):
        sum_text = "甲10米，乙5米，甲和乙一共长多少"
        ratio_text = "甲10米，乙5米，甲的长度是乙的几分之几"
        clusters = mine_relation_shapes(shadow_events([sum_text, sum_text, ratio_text, ratio_text]), min_frequency=2)
        self.assertEqual(len(clusters), 2)
        keys = sorted(cluster["structural_group_key"] for cluster in clusters)
        self.assertEqual(keys, ["struct:aggregate_sum:units=compatible_dimension", "struct:cmpratio:units=compatible_dimension"])


if __name__ == "__main__":
    unittest.main()
