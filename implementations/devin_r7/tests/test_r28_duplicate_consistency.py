import unittest

from ruleintel.core import Evidence, Response, ResponseStatus
from ruleintel.duplicate_consistency import DuplicateConsistencyAudit, normalize_input_identity
from ruleintel.system import RuleIntelligenceSystem


class R28DuplicateConsistencyTests(unittest.TestCase):
    def test_same_phase_exact_repeat_is_consistent_and_conclusion_explicit(self):
        system = RuleIntelligenceSystem()
        system.ask("甲管8米")
        first = system.ask("甲管有多长")
        second = system.ask("甲管有多长")
        self.assertEqual((first.status, first.payload.get("result")), (ResponseStatus.ANSWERED, 8))
        self.assertEqual((second.status, second.payload.get("result")), (ResponseStatus.ANSWERED, 8))
        self.assertIn("甲管为8", first.render())
        self.assertIn("甲管为8", second.render())
        audit = system.duplicate_consistency_audit()
        self.assertEqual(audit["accounts"], {"consistent": 1, "inconsistent": 0, "legitimately_updated": 0, "legitimately_learned": 0, "memory-state-dependent": 0})
        self.assertTrue(audit["machine_verified"])
        group = audit["groups"][0]
        self.assertTrue(group["same_phase_exact_repeat"])
        self.assertFalse(group["cross_phase_exact_repeat"])

    def test_cross_phase_exact_repeat_without_update_is_memory_state_dependent_not_excused(self):
        system = RuleIntelligenceSystem()
        system.ask("甲管8米")
        self.assertEqual(system.ask("甲管有多长").status, ResponseStatus.ANSWERED)
        system.new_session()
        repeated = system.ask("甲管有多长")
        self.assertEqual(repeated.status, ResponseStatus.NEED_INPUT)
        audit = system.duplicate_consistency_audit()
        self.assertEqual(audit["accounts"]["inconsistent"], 0)
        self.assertEqual(audit["accounts"]["legitimately_updated"], 0)
        self.assertEqual(audit["accounts"]["memory-state-dependent"], 1)
        group = audit["groups"][0]
        self.assertTrue(group["cross_phase_exact_repeat"])
        self.assertEqual(group["disposition"], "memory-state-dependent")
        self.assertEqual(group["update_evidence"], [])
        self.assertIn("without explicit update evidence", group["structural_reason"])
        self.assertNotEqual(group["signatures"][0]["source_context"], group["signatures"][-1]["source_context"])

    def test_explicit_intervening_update_is_legitimate_with_nonempty_evidence(self):
        system = RuleIntelligenceSystem()
        system.ask("甲管8米")
        first = system.ask("甲管有多长")
        self.assertEqual(first.payload.get("result"), 8)
        system.ask("更正：甲管9米")
        second = system.ask("甲管有多长")
        self.assertEqual(second.payload.get("result"), 9)
        audit = system.duplicate_consistency_audit()
        self.assertEqual(audit["accounts"]["legitimately_updated"], 1)
        self.assertEqual(audit["accounts"]["memory-state-dependent"], 0)
        group = audit["groups"][0]
        self.assertEqual(group["disposition"], "legitimately_updated")
        self.assertTrue(group["update_evidence"])
        self.assertTrue(audit["legitimate_update_requires_nonempty_update_evidence"])

    def test_unanswered_then_oracle_generated_answer_is_legitimately_learned(self):
        auditor = DuplicateConsistencyAudit()
        auditor.record(
            "甲管100元，乙管30元，求差值",
            Response(ResponseStatus.NO_EVIDENCE, text="缺少证据", payload={"preprocessing": "none"}),
            phase="baseline",
            turn=1,
            session_id="s",
        )
        auditor.record(
            "甲管100元，乙管30元，求差值",
            Response(
                ResponseStatus.ANSWERED,
                text="70元",
                payload={
                    "result": 70,
                    "unit": "元",
                    "origin_class": "generated_not_signed",
                    "delegation_path": "root/generated_quantitative/comparative_difference/hspace-test",
                    "approval_causal_chain": {"proposal_id": "hspace-test", "tree_attachment_address": "root/generated_quantitative/comparative_difference/hspace-test"},
                },
                evidence=Evidence(rule_id="hspace-test", strength="generated_not_signed"),
            ),
            phase="post",
            turn=2,
            session_id="s",
        )
        audit = auditor.audit()
        self.assertEqual(audit["accounts"]["legitimately_learned"], 1)
        self.assertEqual(audit["accounts"]["inconsistent"], 0)
        self.assertEqual(audit["groups"][0]["disposition"], "legitimately_learned")
        self.assertTrue(audit["machine_verified"])

    def test_manual_inconsistent_duplicate_is_not_laundered(self):
        auditor = DuplicateConsistencyAudit()
        auditor.record("甲管有多长", Response(ResponseStatus.ANSWERED, text="8米", payload={"result": 8, "unit": "米"}), phase="p1", turn=1, session_id="s")
        auditor.record("甲管有多长", Response(ResponseStatus.ANSWERED, text="9米", payload={"result": 9, "unit": "米"}), phase="p1", turn=2, session_id="s")
        audit = auditor.audit()
        self.assertEqual(audit["accounts"]["inconsistent"], 1)
        self.assertFalse(audit["machine_verified"])
        self.assertIn("value", audit["groups"][0]["structural_reason"])

    def test_explicit_update_is_not_simple_repeat_but_is_visible_in_update_ledger(self):
        auditor = DuplicateConsistencyAudit()
        auditor.record("甲管8米", Response(ResponseStatus.NOT_APPLICABLE), phase="p1", turn=1, session_id="s")
        auditor.record("更正：甲管8米", Response(ResponseStatus.NOT_APPLICABLE), phase="p1", turn=2, session_id="s", explicit_update_context=True)
        audit = auditor.audit()
        # The texts are not the same exact input, so no duplicate group is manufactured.
        self.assertEqual(audit["duplicate_group_count"], 0)
        self.assertNotEqual(normalize_input_identity("甲管8米"), normalize_input_identity("更正：甲管8米"))

    def test_semantic_paraphrase_is_not_collapsed_into_exact_repeat_identity(self):
        self.assertNotEqual(normalize_input_identity("甲管有多长"), normalize_input_identity("甲管长度是多少"))


if __name__ == "__main__":
    unittest.main()
