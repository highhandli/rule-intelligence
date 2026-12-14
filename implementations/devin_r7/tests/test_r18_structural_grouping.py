import unittest

from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService, mine_relation_shapes
from ruleintel.learning import ShadowEvent


def shadow_events(texts):
    return [ShadowEvent(text, "r18-test", tuple(), "structural grouping probe", created_at=index) for index, text in enumerate(texts)]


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
    assert len(matches) == 1, (operation, left, right, proposal.payload["role_binding_mode"])
    return OracleSelectionService(gate).select(proposal.proposal_id, matches[0]["hypothesis_id"], "r18测试oracle")


class R18StructuralGroupingTests(unittest.TestCase):
    def test_cross_entity_cross_domain_comparison_shapes_cluster_with_auditable_components(self):
        texts = [
            "旗绳3米，晾衣绳240厘米，旗绳比晾衣绳长多少",
            "罐头750克，包装袋0.6千克，罐头比包装袋重多少",
        ]
        clusters = mine_relation_shapes(shadow_events(texts), min_frequency=2)
        self.assertEqual(len(clusters), 1)
        cluster = clusters[0]
        self.assertEqual(cluster["frequency"], 2)
        self.assertEqual(cluster["structural_group_key"], "struct:cmpdiff:units=compatible_dimension")
        self.assertEqual(len(cluster["member_exact_signatures"]), 2)
        rows = cluster["structural_member_rows"]
        self.assertTrue(all(row["grouping_components"]["entity_identity_abstracted"] for row in rows))
        self.assertTrue(any("cmp_asserted_greater" in role for row in rows for role in row["structural_roles"]))
        self.assertTrue(any("cmp_asserted_lesser" in role for row in rows for role in row["structural_roles"]))

    def test_activated_comparison_rule_is_cross_domain_and_cross_unit_numerically_correct(self):
        texts = [
            "旗绳3米，晾衣绳240厘米，旗绳比晾衣绳长多少",
            "罐头750克，包装袋0.6千克，罐头比包装袋重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(proposals), 1)
        select_binary(proposals[0], gate, "subtract", "u:quantity@cmp_asserted_greater", "u:quantity@cmp_asserted_lesser")

        time_case = "短片5分钟，广告45秒，短片比广告长多少"
        response = system.ask(time_case)
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (255, "秒"))
        self.assertEqual(response.payload["structural_activation"]["structural_key"], "struct:cmpdiff:units=compatible_dimension")

        system.new_session()
        reversed_units = "彩带80厘米，丝带0.5米，彩带比丝带长多少"
        response = system.ask(reversed_units)
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (0.3, "米"))
        self.assertTrue(response.payload["unit_normalization"])

    def test_same_entities_with_different_operations_do_not_cluster(self):
        comparison = "甲10米，乙5米，甲比乙长多少"
        aggregate = "甲10米，乙5米，甲和乙一共多少米"
        clusters = mine_relation_shapes(shadow_events([comparison, comparison, aggregate, aggregate]), min_frequency=2)
        self.assertEqual(len(clusters), 2)
        self.assertEqual(sorted(cluster["frequency"] for cluster in clusters), [2, 2])
        grouped_texts = [tuple(sorted(event.text for event in cluster["events"])) for cluster in clusters]
        self.assertNotIn(tuple(sorted((comparison, comparison, aggregate, aggregate))), grouped_texts)
        self.assertNotEqual(clusters[0]["structural_group_key"], clusters[1]["structural_group_key"])

    def test_comparison_roles_survive_surface_and_assertion_inversion(self):
        texts = [
            "书桌长120厘米，茶几长95厘米，书桌比茶几长多少",
            "衣柜长180厘米，书架长150厘米，衣柜比书架长多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        select_binary(proposals[0], gate, "subtract", "u:quantity@cmp_asserted_greater", "u:quantity@cmp_asserted_lesser")

        cases = [
            ("凳子60厘米，床200厘米，床比凳子长多少", 140, []),
            ("床200厘米，凳子60厘米，凳子比床短多少", 140, []),
            ("床100厘米，凳子160厘米，床比凳子长多少", None, ["comparison_order_contradiction"]),
            ("甲有200厘米，乙有60厘米，乙比甲少多少厘米", 140, []),
        ]
        for index, (text, expected, expected_reports) in enumerate(cases):
            if index:
                system.new_session()
            response = system.ask(text)
            if expected is None:
                self.assertEqual(response.status.value, "no_evidence")
                self.assertNotIn("result", response.payload)
                self.assertEqual(response.payload["premise_gate"]["action"], "suppress_answer")
            else:
                self.assertEqual(response.status.value, "answered")
                self.assertEqual(response.payload["result"], expected)
            report_types = [row["report_type"] for row in (response.premise_truth or {}).get("reports", [])]
            for report_type in expected_reports:
                self.assertIn(report_type, report_types)

    def test_direct_ratio_roles_are_cross_domain_and_survive_inversion(self):
        texts = [
            "旗绳3米，晾衣绳150厘米，旗绳是晾衣绳的几倍",
            "罐头750克，包装袋0.25千克，罐头是包装袋的几倍",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:cmpratio:units=compatible_dimension")
        select_binary(proposals[0], gate, "divide", "u:quantity@cmp_ratio_numerator", "u:quantity@cmp_ratio_denominator")
        response = system.ask("短片5分钟，广告100秒，短片是广告的几倍")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (3.0, "1"))
        system.new_session()
        inverted = system.ask("广告100秒，短片5分钟，短片是广告的几倍")
        self.assertEqual(inverted.status.value, "answered")
        self.assertEqual((inverted.payload["result"], inverted.payload["unit"]), (3.0, "1"))

    def test_part_whole_roles_are_preserved_across_entities_and_units(self):
        texts = [
            "水箱共1升，盐水500毫升，盐水在水箱中占多少",
            "油箱2升，汽油800毫升，汽油在油箱中占多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:partwhole_ratio:units=compatible_dimension")
        select_binary(proposals[0], gate, "divide", "u:quantity@partwhole_part", "u:quantity@partwhole_whole")
        response = system.ask("水箱共1升，盐水500毫升，盐水在水箱中占多少")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (0.5, "1"))
        self.assertEqual(response.payload["hypothesis"]["left"], role_for(proposals[0], "u:quantity@partwhole_part"))
        system.new_session()
        transferred = system.ask("仓库1吨货，其中钢材500千克，钢材占仓库的几分之几")
        self.assertEqual(transferred.status.value, "answered")
        self.assertEqual((transferred.payload["result"], transferred.payload["unit"]), (0.5, "1"))
        self.assertEqual(transferred.payload["structural_activation"]["role_map"]["u:quantity@partwhole_part"], "u:kg")

    def test_ratio_question_whole_reference_infers_binary_part_whole_structure(self):
        texts = [
            "全书2厘米厚，插图部分8毫米厚，插图占全书的几分之几",
            "油箱50升，已用200毫升，用量占油箱的几分之几",
        ]
        clusters = mine_relation_shapes(shadow_events(texts), min_frequency=2)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:partwhole_ratio:units=compatible_dimension")
        rows = clusters[0]["structural_member_rows"]
        self.assertTrue(all("partwhole_part" in "|".join(row["structural_roles"]) for row in rows))

    def test_change_start_end_roles_and_cross_domain_transfer_are_sign_correct(self):
        texts = [
            "库存从800克增加到1.2千克，增加了多少",
            "货量从600克涨到0.5千克，涨了多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:change_delta:units=compatible_dimension")
        select_binary(proposals[0], gate, "subtract", "u:quantity@change_end", "u:quantity@change_start")
        response = system.ask("水位从2.5米增加到180厘米，增加了多少")
        self.assertEqual(response.status.value, "no_evidence")
        self.assertIsNone(response.payload.get("result"))
        self.assertEqual(response.reason, "boundary_dead_edge_refusal")
        self.assertIn("deadedge_", response.payload.get("delegation_path", ""))
        report_types = [row["report_type"] for row in (response.premise_truth or {}).get("reports", [])]
        self.assertIn("change_direction_contradiction", report_types)

    def test_incompatible_dimensions_do_not_activate_comparison_rule(self):
        texts = [
            "旗绳3米，晾衣绳240厘米，旗绳比晾衣绳长多少",
            "罐头750克，包装袋0.6千克，罐头比包装袋重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        select_binary(proposals[0], gate, "subtract", "u:quantity@cmp_asserted_greater", "u:quantity@cmp_asserted_lesser")
        response = system.ask("走廊30米，迟到5分钟，走廊比迟到长多少")
        self.assertNotEqual(response.status.value, "answered")

    def test_incompatible_context_number_is_visible_but_not_bound(self):
        texts = [
            "旗绳3米，晾衣绳240厘米，旗绳比晾衣绳长多少",
            "罐头750克，包装袋0.6千克，罐头比包装袋重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        select_binary(proposals[0], gate, "subtract", "u:quantity@cmp_asserted_greater", "u:quantity@cmp_asserted_lesser")
        response = system.ask("车间有12台机器，旗绳3米，晾衣绳240厘米，旗绳比晾衣绳长多少")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (0.6, "米"))
        unmapped = response.payload["structural_activation"]["unmapped_slots"]
        self.assertEqual([row["role"] for row in unmapped], ["u:台"])
        self.assertNotIn("u:台", response.evidence.bindings)

    def test_nested_width_comparison_ignores_count_slots_but_binds_widths(self):
        texts = [
            "旗绳3米，晾衣绳240厘米，旗绳比晾衣绳长多少",
            "罐头750克，包装袋0.6千克，罐头比包装袋重多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        select_binary(proposals[0], gate, "subtract", "u:quantity@cmp_asserted_greater", "u:quantity@cmp_asserted_lesser")
        text = "车间有9台设备，其中宽型机床2米宽的有3台，窄型机床80厘米宽的有5台，单台宽型机床比窄型机床宽多少"
        response = system.ask(text)
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (1.2, "米"))
        unmapped_roles = [row["role"] for row in response.payload["structural_activation"]["unmapped_slots"]]
        self.assertEqual(len([role for role in unmapped_roles if role.startswith("u:台")]), 3)

    def test_generic_sum_groups_across_entities_without_entity_templates(self):
        texts = [
            "苹果3元，香蕉5元，一共多少钱",
            "铅笔2元，橡皮4元，一共多少钱",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:aggregate_sum:units=compatible_dimension")
        proposal = proposals[0]
        matches = [
            item for item in proposal.payload["hypothesis_space"]
            if item["operation"] == "add" and item["scale"] == 1
        ]
        self.assertTrue(matches)
        OracleSelectionService(gate).select(proposal.proposal_id, matches[0]["hypothesis_id"], "r18测试oracle")
        response = system.ask("书本7元，钢笔4元，一共多少钱")
        self.assertEqual(response.status.value, "answered")
        self.assertEqual((response.payload["result"], response.payload["unit"]), (11, "yuan"))


if __name__ == "__main__":
    unittest.main()
