import unittest

from ruleintel.multifield_harness import HarnessMemoryLayer, MultiFieldConversationHarness


class R28MultiFieldHarnessTests(unittest.TestCase):
    def test_feature_gate_defaults_closed(self):
        harness = MultiFieldConversationHarness()
        with self.assertRaises(RuntimeError):
            harness.open_field("f1")
        self.assertFalse(harness.freeze_manifest()["enabled"])

    def test_must_die_reival_trap_physically_dies_at_field_boundary(self):
        harness = MultiFieldConversationHarness(enabled=True)
        harness.open_field("field-a")
        harness.declare_temporary_fact("甲管", 8, "米")
        before = harness.resolve_bare_reference("它")
        self.assertEqual(before.status, "answered")
        harness.close_field("field-a")
        self.assertNotIn("甲管", harness.compressed_state("field-a")["slots"])
        harness.open_field("field-b")
        response = harness.resolve_bare_reference("它")
        self.assertEqual(response.status, "need_input")
        self.assertEqual(response.reason, "bare_reference_without_injected_antecedent")
        self.assertIn("不得跨场乱绑", response.text)
        self.assertEqual(harness.compressed_state("field-b")["slots"], {})

    def test_pending_review_memory_has_no_silent_effect(self):
        harness = MultiFieldConversationHarness(enabled=True)
        harness.open_field("field-a")
        pending = harness.propose_longterm_fact("乙绳", 6, "米")
        self.assertEqual(pending.layer, HarnessMemoryLayer.PENDING_REVIEW)
        harness.close_field("field-a")
        harness.open_field("field-b")
        response = harness.resolve_bare_reference("它")
        self.assertEqual(response.status, "need_input")
        self.assertIn("乙绳", harness.pending_review_memory)
        self.assertEqual(harness.compressed_state("field-b")["slots"], {})
        with self.assertRaises(ValueError):
            harness.inject_slot("field-b", pending, reason="attempted silent pending injection")

    def test_must_live_requires_confirmation_then_explicit_inheritance(self):
        harness = MultiFieldConversationHarness(enabled=True)
        harness.open_field("field-a")
        harness.propose_longterm_fact("丙轨", 9, "米")
        confirmed = harness.confirm_longterm_fact("丙轨", actor="老张")
        self.assertEqual(confirmed.layer, HarnessMemoryLayer.MUST_LIVE)
        harness.close_field("field-a")
        harness.open_field("field-b")
        before = harness.resolve_bare_reference("它")
        self.assertEqual(before.status, "need_input", "confirmation alone must not silently inject into a new field")
        harness.inherit_must_live("丙轨", "field-b", actor="老张", reason="probe explicitly imports the confirmed fact")
        after = harness.resolve_bare_reference("它")
        self.assertEqual(after.status, "answered")
        self.assertEqual((after.value, after.unit), (9, "米"))
        chain = after.reference_chain[0]
        self.assertEqual(chain["layer"], "must_live")
        self.assertEqual(chain["provenance"]["kind"], "explicit_injection")
        events = [row["event"] for row in harness.compressed_state("field-b")["lineage"]]
        self.assertIn("slot_injected", events)
        self.assertIn("reference_resolved", events)

    def test_former_latter_require_two_same_field_injected_slots(self):
        harness = MultiFieldConversationHarness(enabled=True)
        harness.open_field("field-a")
        harness.declare_temporary_fact("甲管", 8, "米")
        self.assertEqual(harness.resolve_bare_reference("前者").status, "need_input")
        harness.declare_temporary_fact("乙管", 4, "米")
        former = harness.resolve_bare_reference("前者")
        latter = harness.resolve_bare_reference("后者")
        self.assertEqual((former.value, latter.value), (8, 4))
        self.assertEqual(former.reference_chain[0]["slot"], "甲管")
        self.assertEqual(latter.reference_chain[0]["slot"], "乙管")

    def test_compressed_state_is_slots_gaps_lineage_not_transcript_concat(self):
        harness = MultiFieldConversationHarness(enabled=True)
        harness.open_field("field-a")
        harness.declare_temporary_fact("甲管", 8, "米")
        compressed = harness.compressed_state("field-a")
        self.assertEqual(set(["slots", "value_gaps", "lineage"]).issubset(compressed), True)
        self.assertNotIn("transcript", compressed)
        self.assertNotIn("history_text", compressed)
        self.assertIn("event", compressed["lineage"][0])
        manifest = harness.freeze_manifest()
        self.assertTrue(manifest["enabled"])
        self.assertIn("manifest_sha256", manifest)


if __name__ == "__main__":
    unittest.main()
