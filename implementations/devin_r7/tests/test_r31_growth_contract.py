import unittest

from ruleintel.core import ResponseStatus
from tests.test_r26_premise_gate import activate
from tests.test_r29_delegation_tree import activate_difference
from ruleintel.system import RuleIntelligenceSystem


class R31GrowthContractTests(unittest.TestCase):
    def test_registry_and_runtime_routing_effect_are_machine_joinable(self):
        train = ["玄杆8米，仑杆5米，两者相差多少米", "珂绳7米，珀绳4米，二者相差多少米"]
        system, _generator, _proposal = activate_difference(train)
        novel = "珑杆11米，璨杆6米，两者相差多少米"
        first = system.ask(novel)
        second = system.ask(novel)
        self.assertEqual(first.status, ResponseStatus.ANSWERED)
        self.assertEqual(second.status, ResponseStatus.ANSWERED)
        registry = system.control_plane.growth_registry.snapshot()
        self.assertEqual(registry["format"], "growth_node_registry.v1")
        self.assertTrue(registry["nodes"])
        for row in registry["nodes"]:
            for key in ("node_id", "parent_path", "creation_turn", "creation_kind", "provenance_ref", "persistence_scope", "append_only_index", "node_hash"):
                self.assertIn(key, row)
        events = [row for row in registry["routing_effect_events"] if row["effect_type"] == "growth_anchor_preempts_structural_fallback"]
        self.assertTrue(events, registry["routing_effect_events"])
        self.assertTrue(any(row["creation_before_use"] and row["creation_turn"] < row["use_turn"] for row in events))
        self.assertTrue(any(row.get("prior_route_evidence_kind") == "measured_prior_route" for row in events))
        self.assertIsInstance(second.payload.get("r31_timeline_turn"), int)
        self.assertIsInstance(second.payload.get("routing_effect_event_ids"), list)
        self.assertTrue(second.payload["routing_effect_event_ids"])
        self.assertEqual(set(second.payload["routing_effect_event_ids"]), {row["event_id"] for row in events if row["use_turn"] == second.payload["r31_timeline_turn"]})
        self.assertTrue(second.payload["delegation_node_ids"])
        ids = set(second.payload["delegation_node_ids"])
        self.assertIn(events[-1]["node_id"], ids)
        self.assertEqual(second.payload["growth_registry_ref"]["format"], "growth_node_registry_ref.v1")
        self.assertIn("identity", events[-1]["metadata"]["identity_cues_participate_as"])
        prior = events[-1]["counterfactual_or_prior_route"]
        self.assertNotIn("prior_child_order", prior)
        self.assertIsInstance(prior.get("prior_child_order_count"), int)
        self.assertTrue(prior.get("prior_child_order_sha256"))
        self.assertIn("compact", prior.get("prior_child_order_storage", ""))

    def test_boundary_dead_edge_is_created_then_reused_across_entities(self):
        train = [
            "玄位从1米上升到2米，再下降到1.5米，最后上升到1.8米，累计下降多少米",
            "珀量从10千克增加到15千克，再减少到12千克，最后增加到14千克，累计减少多少千克",
        ]
        system, _proposal = activate(train, "sequence_cumulative_direction")
        first = system.ask("珞温从20度上升到30度，再上升到35度，最后上升到38度，累计下降多少度")
        self.assertNotEqual(first.status, ResponseStatus.ANSWERED)
        digest = first.payload.get("boundary_dead_edge_digest")
        self.assertTrue(digest, first.payload)
        self.assertEqual(digest["format"], "boundary_dead_edge_digest.v1")

        second = system.ask("璜温从30度上升到40度，再上升到45度，最后上升到48度，累计下降多少度")
        self.assertNotEqual(second.status, ResponseStatus.ANSWERED)
        self.assertIn("deadedge_", second.payload["delegation_path"])
        self.assertEqual(second.reason, "boundary_dead_edge_refusal")
        boundary_events = second.payload.get("boundary_gate_events") or []
        self.assertTrue(any(row.get("event_type") == "boundary_dead_edge_route" for row in boundary_events), boundary_events)
        effects = [row for row in system.control_plane.growth_registry.routing_effect_events if row["effect_type"] == "boundary_dead_edge_preempts_generated_numeric_route"]
        self.assertTrue(effects)
        self.assertTrue(any(row["creation_turn"] < row["use_turn"] for row in effects))
        self.assertIn("边界禁用边拒答", second.render())

    def test_memory_static_fact_direction_question_becomes_no_data_boundary_node(self):
        system = RuleIntelligenceSystem()
        system.ask("甲温30度")
        response = system.ask("甲温增加了多少")
        self.assertEqual(response.status, ResponseStatus.NEED_INPUT)
        self.assertIsNone(response.payload.get("result"))
        self.assertEqual(response.reason, "memory_change_step_missing")
        self.assertEqual(response.payload["answerability"]["issues"][0]["family"], "trap_nodata")
        self.assertIn("boundary_no_data_refusal", response.payload["delegation_path"])
        self.assertTrue(response.payload["memory_binding_events"])
        refs = response.payload["delegation_node_refs"]
        self.assertTrue(any(row["creation_kind"] == "boundary_dead_edge" for row in refs), refs)
        self.assertTrue(response.payload["boundary_gate_events"])

    def test_memory_prior_plus_current_endpoint_is_not_fabricated(self):
        system = RuleIntelligenceSystem()
        system.ask("甲温30度")
        response = system.ask("现在甲温35度，增加了多少")
        self.assertNotEqual(response.status, ResponseStatus.ANSWERED)
        self.assertIsNone(response.payload.get("result"))

    def test_row_level_observational_contract_fields_are_present(self):
        system = RuleIntelligenceSystem()
        response = system.ask("甲管有多长？")
        for key in ("delegation_node_ids", "active_rule_ids", "handler_id", "approval_chain_ref", "boundary_gate_events", "memory_binding_events", "growth_registry_ref"):
            self.assertIn(key, response.payload)
        self.assertIsInstance(response.payload["delegation_node_ids"], list)
        self.assertIsInstance(response.payload["boundary_gate_events"], list)
        self.assertIsInstance(response.payload["memory_binding_events"], list)


if __name__ == "__main__":
    unittest.main()
