import unittest

from ruleintel.crash_assembly import assemble_behavior_delta


class R28CrashAssemblyTests(unittest.TestCase):
    def test_post_count_zero_produces_explicit_unavailable_delta_without_exception(self):
        row = assemble_behavior_delta("synthetic", 5000, 0)
        self.assertEqual(row["delta_status"], "unavailable_because_post_count_zero")
        self.assertIsNone(row["delta"])
        self.assertFalse(row["comparison_available"])

    def test_present_post_count_produces_real_delta(self):
        row = assemble_behavior_delta("synthetic", 5000, 4998)
        self.assertEqual(row["delta_status"], "available")
        self.assertEqual(row["delta"], -2)
        self.assertTrue(row["comparison_available"])


if __name__ == "__main__":
    unittest.main()
