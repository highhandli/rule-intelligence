import unittest

from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService, enumerate_hypotheses, evaluate_hypothesis


class R13AbsdiffSpaceTests(unittest.TestCase):
    def test_absdiff_is_enumerated_once_per_scale_and_legacy_ids_are_preserved(self):
        space = enumerate_hypotheses(("u:mass@甲", "u:mass@乙"), "target:x")
        self.assertEqual(len(space), 45)
        by_id = {item["hypothesis_id"]: item for item in space}
        self.assertEqual((by_id["h21"]["operation"], by_id["h21"]["scale"]), ("subtract", 1))
        self.assertEqual((by_id["h22"]["operation"], by_id["h22"]["scale"]), ("subtract", 1))
        self.assertEqual((by_id["h23"]["operation"], by_id["h23"]["scale"]), ("add", 1))
        self.assertEqual((by_id["h24"]["operation"], by_id["h24"]["scale"]), ("add", 1))
        absdiffs = [item for item in space if item["operation"] == "absdiff"]
        self.assertEqual(len(absdiffs), 5)
        self.assertEqual([item["hypothesis_id"] for item in absdiffs], ["h41", "h42", "h43", "h44", "h45"])
        self.assertEqual([item["scale"] for item in absdiffs], [1, 0.1, 0.01, 10, 100])
        for item in absdiffs:
            self.assertTrue(item["exchange_invariant"])
            self.assertFalse(item["directional_binding_required"])
            self.assertEqual(len(item["required_roles"]), 2)
            self.assertIn("unit compatibility", item["binding_review_scope"])
        orientations = {(item["scale"], item["left"], item["right"]) for item in absdiffs}
        self.assertEqual(len(orientations), 5)

    def test_absdiff_evaluation_is_exchange_invariant(self):
        space = enumerate_hypotheses(("u:mass@甲", "u:mass@乙"), "target:x")
        hypothesis = next(item for item in space if item["operation"] == "absdiff" and item["scale"] == 1)
        forward = evaluate_hypothesis(hypothesis, {"u:mass@甲": 64, "u:mass@乙": 39})
        backward = evaluate_hypothesis(hypothesis, {"u:mass@甲": 39, "u:mass@乙": 64})
        self.assertEqual(forward, 25)
        self.assertEqual(backward, 25)

    def test_operation_space_audit_records_binding_and_deduplication_policy(self):
        texts = ["甲50分，乙40分，甲比乙高，差多少", "乙45分，甲35分，乙比甲高，差多少"]
        _system, _gate, _clusters, proposals = prepare_induction_from_texts(texts)
        audit = proposals[0].payload["operation_space_audit"]
        self.assertIn("absdiff", audit["operations"])
        self.assertIn("canonicalized once", audit["undirected_operation_policy"])
        self.assertIn("not wholly exempt", audit["undirected_binding_policy"])
        self.assertIn("deduplicate", audit["enumeration_deduplication_policy"])
        self.assertFalse(audit["family_specific"])

    def test_direction_mixed_same_role_cluster_can_use_absdiff_end_to_end(self):
        texts = ["甲50分，乙40分，甲比乙高，差多少", "乙45分，甲35分，乙比甲高，差多少"]
        system, gate, clusters, proposals = prepare_induction_from_texts(texts)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(proposals), 1)
        proposal = proposals[0]
        self.assertIsNone(proposal.payload["selected_hypothesis"])
        hypothesis = next(
            item for item in proposal.payload["hypothesis_space"]
            if item["operation"] == "absdiff" and item["scale"] == 1
        )
        pre = system.ask(texts[0])
        self.assertEqual(pre.status.value, "not_applicable")
        record, _approval = OracleSelectionService(gate).select(proposal.proposal_id, hypothesis["hypothesis_id"], "r13测试oracle")
        self.assertEqual(record.space_size, 45)
        self.assertEqual(record.rejected_count, 44)
        for text in texts:
            response = system.ask(text)
            self.assertEqual(response.status.value, "answered")
            self.assertEqual(response.payload["result"], 10)
            self.assertEqual(response.payload["origin_class"], "generated_not_signed")
            system.new_session()


if __name__ == "__main__":
    unittest.main()
