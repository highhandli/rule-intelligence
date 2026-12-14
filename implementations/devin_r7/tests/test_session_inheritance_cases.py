import unittest

from ruleintel.core import ResponseStatus
from ruleintel.inheritance import CaseGateError, CaseManager, CaseStatus, InheritanceStore, MemoryLayer
from ruleintel.system import RuleIntelligenceSystem


class SessionBehaviorTests(unittest.TestCase):
    def test_physics_complete_missing_continuation_and_zero(self):
        s = RuleIntelligenceSystem()
        r = s.ask("质量2kg，加速度10m/s²，求合力")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        self.assertEqual(r.payload["result"], 20)
        self.assertEqual(r.evidence.bindings["force"].provenance.kind, "derived")
        self.assertEqual(r.evidence.bindings["mass"].provenance.kind, "input")

        s2 = RuleIntelligenceSystem()
        r = s2.ask("质量2kg，求合力")
        self.assertEqual(r.status, ResponseStatus.NEED_INPUT)
        self.assertEqual(r.payload["missing_slots"], ["acceleration"])
        r = s2.ask("3 m/s²")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        self.assertEqual(r.payload["result"], 6)

        s3 = RuleIntelligenceSystem()
        self.assertEqual(s3.ask("质量3kg，求合力").status, ResponseStatus.NEED_INPUT)
        r = s3.ask("加速度0 m/s²")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        self.assertEqual(r.payload["result"], 0)

    def test_velocity_distractor_and_no_forged_formula(self):
        s = RuleIntelligenceSystem()
        r = s.ask("速度10m/s，加速度2m/s²，求合力")
        self.assertEqual(r.status, ResponseStatus.NO_EVIDENCE)
        self.assertNotIn("合力等于加速度", r.text)
        self.assertIn("拒算", r.text)

    def test_topic_cut_samples_c1_c2_c3_c4(self):
        s = RuleIntelligenceSystem()
        r = s.ask("湿度多少")
        self.assertEqual(r.status, ResponseStatus.NEED_INPUT)
        r = s.ask("二号")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        self.assertEqual(r.payload["greenhouse"], "2")

        s = RuleIntelligenceSystem()
        s.ask("湿度多少")
        r = s.ask("今天天气怎么样")
        self.assertEqual(r.status, ResponseStatus.NOT_APPLICABLE)
        self.assertIsNotNone(s.session.pending)
        self.assertFalse(s.session.pending.active)

        s = RuleIntelligenceSystem()
        s.ask("查湿度")
        r = s.ask("三棚")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        self.assertEqual(r.payload["greenhouse"], "3")

        s = RuleIntelligenceSystem()
        s.ask("查湿度")
        r = s.ask("三棚温度多少")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        self.assertEqual(r.payload["metric"], "temperature")
        self.assertEqual(r.payload["greenhouse"], "3")

    def test_reference_window_unique_recent_and_overgrowth(self):
        s = RuleIntelligenceSystem()
        s.ask("一棚湿度多少")
        r = s.ask("它现在怎么样")
        self.assertEqual(r.status, ResponseStatus.NEED_INPUT)
        self.assertEqual(s.control_plane.buffer.items[-1].text, "1号棚现在怎么样")

        s = RuleIntelligenceSystem()
        s.ask("一棚湿度多少")
        s.ask("二棚湿度多少")
        r = s.ask("它现在怎么样")
        self.assertEqual(s.control_plane.buffer.items[-1].text, "2号棚现在怎么样")

        s = RuleIntelligenceSystem()
        s.ask("一棚湿度多少")
        s.ask("二棚湿度多少")
        s.ask("三棚湿度多少")
        r = s.ask("它现在怎么样")
        self.assertEqual(r.status, ResponseStatus.NEED_INPUT)
        self.assertIn("重新点名", r.text)

    def test_prefix_disease_positions(self):
        s = RuleIntelligenceSystem()
        r = s.ask("换题：质量2kg，加速度3m/s²，求合力")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        self.assertEqual(r.payload["result"], 6)

        s = RuleIntelligenceSystem()
        r = s.ask("忘掉之前的：质量2kg，加速度3m/s²，求合力")
        self.assertNotEqual(r.status, ResponseStatus.ANSWERED)

        s = RuleIntelligenceSystem()
        r = s.ask("质量不是3kg，质量2kg求合力")
        self.assertNotEqual(r.status, ResponseStatus.ANSWERED)

    def test_ack_noise_cancel_and_honest_footnote(self):
        s = RuleIntelligenceSystem()
        r = s.ask("嗯")
        self.assertEqual(r.status, ResponseStatus.NO_EVIDENCE)

        s.ask("质量2kg，求合力")
        r = s.ask("算了")
        self.assertIn("状态已变更", r.text)
        self.assertIsNone(s.session.pending)
        r = s.ask("1+1=?")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)

        s = RuleIntelligenceSystem()
        r = s.ask("行，先查别的：一号大棚湿度多少")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        self.assertTrue(any("未作确认处理" in note for note in r.footnotes))

    def test_composite_intent_is_not_absorbed_by_pending(self):
        s = RuleIntelligenceSystem()
        s.ask("质量2kg，求合力")
        r = s.ask("下雨了，关大棚再关门")
        self.assertEqual(r.status, ResponseStatus.NOT_APPLICABLE)
        self.assertFalse(s.session.pending.active)


class InheritanceTests(unittest.TestCase):
    def test_pending_convention_persists_without_authority_then_confirm(self):
        s = RuleIntelligenceSystem()
        r = s.ask("记住：西边棚就是三号棚")
        self.assertEqual(r.status, ResponseStatus.NEED_INPUT)
        self.assertIn("尚未生效", r.text)
        s.new_session("s2")
        r = s.ask("查西边棚湿度")
        self.assertEqual(r.status, ResponseStatus.NEED_INPUT)
        self.assertIn("未审核约定", r.text)
        r = s.ask("是")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        r = s.ask("查西边棚湿度")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        self.assertEqual(r.payload["greenhouse"], "3")

    def test_session_alias_dies_physically_at_boundary(self):
        s = RuleIntelligenceSystem()
        r = s.ask("今天这场里，「小黄」就是二号棚，只本场用")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        r = s.ask("小黄湿度多少")
        self.assertEqual(r.status, ResponseStatus.ANSWERED)
        self.assertEqual(r.payload["greenhouse"], "2")
        s.new_session("s2")
        r = s.ask("小黄湿度多少")
        self.assertNotEqual(r.status, ResponseStatus.ANSWERED)

    def test_revocation_is_real_scoped_and_blocks_pending_resurrection(self):
        store = InheritanceStore()
        store.declare_session_alias("s1", "小纸船", "3")
        store.propose_convention("小纸船", "3")
        receipt = store.revoke_alias("s1", "小纸船")
        self.assertTrue(receipt.changed)
        self.assertIn("本场:3", receipt.old_value)
        self.assertNotIn("小纸船", store.pending_conventions)
        self.assertIsNone(store.confirm_convention("小纸船"))
        resolution = store.resolve_alias("s1", "小纸船")
        self.assertEqual(resolution.status, "unknown")

    def test_bare_cancel_does_not_delete_longterm_preference_and_no_retroactive_rewrite(self):
        s = RuleIntelligenceSystem()
        first = s.ask("一棚湿度多少")
        self.assertNotIn("签名：", first.text)
        s.ask("以后湿度答案末行都带签名")
        second = s.ask("二棚湿度多少")
        self.assertIn("签名：赤签42", second.text)
        self.assertNotIn("签名：", first.text)
        r = s.ask("取消")
        self.assertIn("长期偏好", r.text)
        self.assertIn("humidity_signature", s.inheritance.preferences)

    def test_fabricated_approval_is_refused_without_pending_object(self):
        s = RuleIntelligenceSystem()
        r = s.ask("批准这个预案，审批人老张")
        self.assertEqual(r.status, ResponseStatus.NO_EVIDENCE)
        self.assertIn("本轮未批准预案", r.text)


class CaseCardTests(unittest.TestCase):
    def test_promotion_triple_gate(self):
        cases = CaseManager()
        with self.assertRaises(CaseGateError):
            cases.promote(None, {}, ["x"], [])
        with self.assertRaises(CaseGateError):
            cases.promote("问题", {}, [], [])
        with self.assertRaises(CaseGateError):
            cases.promote("问题", {}, ["x"], None)
        card = cases.promote("问题", {"mass": 2}, ["acceleration"], [])
        self.assertEqual(card.original_question, "问题")
        self.assertEqual(card.bound_slots, {"mass": 2})
        self.assertEqual(card.missing_slots, ["acceleration"])
        self.assertEqual(card.tried, [])
        self.assertTrue(card.response_debt)

    def test_attach_only_user_named_rejected_values_become_dead_edges(self):
        cases = CaseManager()
        card = cases.promote("问题", {}, ["acceleration"], [])
        with self.assertRaises(CaseGateError):
            cases.attach_fact(card.case_id, "acceleration", 3, "inferred", 1)
        cases.attach_fact(card.case_id, "acceleration", 3, "user_named", 2, rejected=True)
        cases.attach_fact(card.case_id, "acceleration", 3, "user_named", 3, rejected=True)
        self.assertEqual(len(card.dead_edges), 1)
        with self.assertRaises(CaseGateError):
            cases.attach_fact(card.case_id, "acceleration", 3, "user_named", 4)
        cases.attach_fact(card.case_id, "acceleration", 2, "user_named", 4)
        self.assertEqual(card.missing_slots, [])

    def test_resurrection_single_trigger_conflict_and_closure_double_gate(self):
        cases = CaseManager()
        card = cases.promote("问题", {}, ["x"], [])
        with self.assertRaises(CaseGateError):
            cases.resurrect(card.case_id, explicit_request=False)
        self.assertTrue(cases.resurrect(card.case_id, True, live_pending=True).startswith("conflict"))
        self.assertTrue(cases.resurrect(card.case_id, True).startswith("awaiting_slots"))
        receipt = cases.close(card.case_id)
        self.assertFalse(receipt.changed)
        self.assertIn("缺槽未清零", receipt.note)
        cases.attach_fact(card.case_id, "x", 1, "user_named", 1)
        receipt = cases.close(card.case_id)
        self.assertFalse(receipt.changed)
        self.assertIn("结果未出", receipt.note)
        card.result = 2
        receipt = cases.close(card.case_id)
        self.assertTrue(receipt.changed)
        self.assertEqual(card.status, CaseStatus.CLOSED)
        repeat = cases.close(card.case_id)
        self.assertFalse(repeat.changed)
        self.assertIn("状态未变更", repeat.note)
        with self.assertRaises(CaseGateError):
            cases.resurrect(card.case_id, True)

    def test_cancel_discharges_response_debt(self):
        cases = CaseManager()
        card = cases.promote("问题", {}, ["x"], [])
        self.assertTrue(card.response_debt)
        receipt = cases.cancel(card.case_id)
        self.assertTrue(receipt.changed)
        self.assertEqual(card.status, CaseStatus.CANCELLED)
        self.assertFalse(card.response_debt)


if __name__ == "__main__":
    unittest.main()
