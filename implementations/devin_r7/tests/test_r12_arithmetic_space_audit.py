import unittest

from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import enumerate_hypotheses, evaluate_hypothesis, extract_numeric_slots, relation_shape


class R12ArithmeticSpaceAuditTests(unittest.TestCase):
    def test_scaled_additive_combinations_are_explicitly_enumerated_not_hidden(self):
        space = enumerate_hypotheses(("u:yuan@甲", "u:yuan@乙"), "target:x")
        self.assertEqual(len(space), 45)
        self.assertEqual(sum(1 for item in space if item["operation"] in {"add", "subtract"}), 20)
        self.assertEqual(sum(1 for item in space if item["operation"] == "absdiff"), 5)
        self.assertEqual(sum(1 for item in space if item["operation"] in {"add", "subtract"} and item["scale"] != 1), 16)
        subtract_times_100 = [
            item for item in space
            if item["operation"] == "subtract" and item["scale"] == 100
        ]
        self.assertEqual(len(subtract_times_100), 2)
        self.assertTrue(all("unverified" in item["scale_evidence"][0] for item in subtract_times_100))

    def test_operation_space_audit_states_policy_arity_and_direction_basis(self):
        texts = ["甲额100元，乙额30元，求差值", "乙额45元，甲额80元，差值多少"]
        _system, _gate, _clusters, proposals = prepare_induction_from_texts(texts)
        audit = proposals[0].payload["operation_space_audit"]
        self.assertEqual(audit["additive_scale_policy"], "enumerate_all_scales_and_require_oracle_rejection")
        self.assertIn("output-unit or presentation conversion", audit["additive_scale_rationale"])
        self.assertIn("binary pairwise operations only", audit["arity_boundary"])
        self.assertIn("semantic identity roles", audit["subtraction_direction_basis"])
        self.assertFalse(audit["family_specific"])

    def test_ternary_sum_is_outside_binary_pairwise_space(self):
        shape = relation_shape("甲10元，乙20元，丙30元，共多少")
        space = enumerate_hypotheses(shape.slot_roles, shape.target_key)
        self.assertEqual(len(shape.slot_roles), 3)
        self.assertEqual(len(space), 135)
        self.assertEqual(max(len(item["required_roles"]) for item in space), 2)
        self.assertFalse(any(item["operation"] == "add" and len(item["required_roles"]) == 3 for item in space))

    def test_subtraction_direction_follows_semantic_identity_under_reversal(self):
        first = extract_numeric_slots("甲额100元，乙额30元，求差值")
        second = extract_numeric_slots("乙额45元，甲额80元，差值多少")
        self.assertEqual(tuple(sorted(slot.role for slot in first)), tuple(sorted(slot.role for slot in second)))
        hypothesis = next(
            item for item in enumerate_hypotheses(("u:yuan@甲额", "u:yuan@乙额"), "target:差值")
            if item["operation"] == "subtract" and item["left"] == "u:yuan@甲额" and item["right"] == "u:yuan@乙额" and item["scale"] == 1
        )
        self.assertEqual(evaluate_hypothesis(hypothesis, {"u:yuan@甲额": 80, "u:yuan@乙额": 45}), 35)


if __name__ == "__main__":
    unittest.main()
