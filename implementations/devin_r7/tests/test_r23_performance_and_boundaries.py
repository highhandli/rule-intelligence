import copy
import unittest

from ruleintel.conversation_memory import QuantityMemoryFact
from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import HypothesisRuleHandler, OracleSelectionService, build_hypothesis_review_matrix, extract_numeric_slots, structural_relation_analysis
from ruleintel.session import SessionState
from ruleintel.system import RuleIntelligenceSystem


class R23HeterogeneousAggregateBoundaryTests(unittest.TestCase):
    def test_length_mass_aggregate_has_semantic_negative_structure_not_positional_fallback(self):
        text = "桥板的长度8米，炭筐的重量4千克，一共多少"
        analysis = structural_relation_analysis(text, extract_numeric_slots(text))
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis["kind"], "heterogeneous_aggregate")
        self.assertEqual(analysis["key"], "struct:heterogeneous_aggregate:operands=length+mass")
        evidence = analysis["evidence"]
        self.assertEqual(evidence["parse_mode"], "semantic_negative_compositional")
        self.assertEqual(evidence["assertion_type"], "heterogeneous_aggregate_dimension_mismatch")
        self.assertFalse(any(row["compatible"] for row in evidence["pairwise_compatibility"]))
        self.assertEqual(evidence["answerability"], "no legal scalar aggregate answer is entailed by the stated quantities")
        self.assertIn("长度", evidence["operand_rows"][0]["measure_identity"])
        self.assertIn("重量", evidence["operand_rows"][1]["measure_identity"])

    def test_heterogeneous_aggregate_surface_variants_share_one_structural_cluster(self):
        texts = [
            "桥板的长度8米，炭筐的重量4千克，一共多少",
            "渠沿的长度2米，薯篓的重量8千克，一共多少",
        ]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["structural_group_key"], "struct:heterogeneous_aggregate:operands=length+mass")
        evidence = proposals[0].payload["binding_evidence"]["structural_grouping"]["witness_bindings"]
        self.assertTrue(all(row["structural_evidence"]["parse_mode"] == "semantic_negative_compositional" for row in evidence))
        self.assertEqual(proposals[0].payload["space_size"], 0)
        self.assertTrue(proposals[0].payload["semantic_negative_structure"])
        self.assertEqual(build_hypothesis_review_matrix(proposals[0]), [])
        record = OracleSelectionService(gate).reject_all(proposals[0].proposal_id, "oracle老张")
        self.assertEqual(record.action, "reject_all")
        self.assertEqual(record.rejected_count, 0)
        self.assertFalse(system.control_plane.syntax.generated_recognizers)

    def test_plain_unparsed_numeric_collection_still_uses_explicit_positional_fallback(self):
        analysis = structural_relation_analysis("甲有3个苹果，乙有5个苹果，丙有2个苹果")
        self.assertEqual(analysis["kind"], "numeric_collection")
        self.assertEqual(analysis["evidence"]["parse_mode"], "generic_positional_fallback")

    def test_lightweight_review_matrix_matches_full_handler_outputs(self):
        texts = [
            "红管长2米，蓝管长3米，一共多少",
            "绿管长4米，黄管长5米，一共多少",
        ]
        _system, _gate, _clusters, proposals = prepare_induction_from_texts(texts)
        proposal = proposals[0]
        matrix = build_hypothesis_review_matrix(proposal)
        self.assertTrue(matrix)
        checked = 0
        for row in matrix:
            if row["status"] != "answered":
                continue
            hypothesis = next(item for item in proposal.payload["hypothesis_space"] if item["hypothesis_id"] == row["hypothesis_id"])
            clone = copy.copy(proposal)
            clone.payload = dict(proposal.payload)
            clone.payload["selected_hypothesis"] = dict(hypothesis)
            full = HypothesisRuleHandler(clone)(row["witness_text"], {})
            self.assertEqual(full.status.value, row["status"])
            self.assertEqual(full.payload.get("result"), row["result"])
            self.assertEqual(full.payload.get("unit"), row["unit"])
            self.assertEqual(sorted((full.evidence.bindings if full.evidence else {}).keys()), row["runtime_binding_roles"])
            checked += 1
        self.assertGreater(checked, 0)


class R23MemoryIndexTests(unittest.TestCase):
    def test_indexed_explicit_and_collective_lookup_match_scan_semantics(self):
        system = RuleIntelligenceSystem()
        state = SessionState("index-equivalence")
        memory = system.conversation.quantity_memory
        facts = [
            QuantityMemoryFact("qmf-1", "红管", "红管", "红管", 2, "米", "length", 1, "红管长2米"),
            QuantityMemoryFact("qmf-2", "蓝管", "蓝管", "蓝管", 150, "厘米", "length", 2, "蓝管长150厘米"),
            QuantityMemoryFact("qmf-3", "绿管", "绿管", "绿管", 80, "厘米", "length", 3, "绿管长80厘米"),
        ]
        state.turn = 4
        state.quantity_facts.extend(facts)

        expected_explicit = []
        for fact in facts:
            if any(variant in "刚才说的红管长度是多少" for variant in memory.variants(fact)):
                expected_explicit.append(fact)
        self.assertEqual([fact for fact, _mode in memory.explicit_matches(state, "刚才说的红管长度是多少", prior_only=True)], expected_explicit)

        selected, error = memory.collective_reference(state, "这三根管子一共多长？")
        self.assertEqual(error, "")
        self.assertEqual([fact for fact, _mode in selected], facts)
        audit = memory.index_audit(state)
        self.assertEqual(audit["indexed_fact_count"], 3)
        self.assertGreaterEqual(audit["explicit_variant_key_count"], 3)

    def test_conflicting_memory_restatement_still_resolves_latest_value(self):
        system = RuleIntelligenceSystem()
        system.ask("红管长2米。")
        system.ask("红管长3米。")
        response = system.ask("刚才说的红管长度是多少？")
        self.assertIn("3", response.text)
        self.assertNotIn("2米", response.text)


class R23StructuralCacheTests(unittest.TestCase):
    def test_structural_analysis_cache_returns_defensive_copies(self):
        text = "水位从1米上升到2米，再下降到1.5米，水位净变化多少"
        first = structural_relation_analysis(text)
        first["role_map"].clear()
        second = structural_relation_analysis(text)
        self.assertTrue(second["role_map"])
        self.assertEqual(second["kind"], "change_sequence_net")


if __name__ == "__main__":
    unittest.main()
