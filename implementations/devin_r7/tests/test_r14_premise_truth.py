import unittest

from ruleintel.control_plane import ControlPlane
from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService
from ruleintel.premise_truth import InputSemantics, PremiseTruthReporter
from ruleintel.system import RuleIntelligenceSystem


class R14PremiseTruthTests(unittest.TestCase):
    def test_comparison_violations_are_flagged_and_true_or_absent_assertions_are_silent(self):
        reporter = PremiseTruthReporter()
        violated = [
            "甲16元，乙35元，甲比乙贵多少",
            "甲种笔8元一支，乙种笔33元一支，甲比乙贵多少钱",
            "甲售价28元乙售价41元，甲比乙贵多少元",
            "小明34千克，小红43千克，小明比小红重多少",
        ]
        clean = [
            "甲34元，乙25元，甲比乙贵多少",
            "甲种笔55元一支，乙种笔36元一支，甲比乙贵多少钱",
            "小明54千克，小红33千克，小明比小红重多少",
            "今天26度，昨天6度，温差多少",
        ]
        self.assertTrue(all(len(reporter.inspect(text)) == 1 for text in violated))
        self.assertTrue(all(len(reporter.inspect(text)) == 0 for text in clean))

    def test_inverse_scale_orientation_reduces_false_positive_without_hiding_violation(self):
        reporter = PremiseTruthReporter()
        self.assertEqual(reporter.inspect("甲10元，乙20元，甲比乙便宜多少"), [])
        reports = reporter.inspect("甲20元，乙10元，甲比乙便宜多少")
        self.assertEqual(len(reports), 1)
        self.assertEqual(reports[0].asserted_order, "subject_lt_object")
        self.assertEqual(reports[0].observed_order, "subject_gt_object")

    def test_report_mode_flags_and_execution_gate_blocks_ordinary_conflict_answer(self):
        texts = ["甲34元，乙25元，甲比乙贵多少", "甲16元，乙35元，甲比乙贵多少"]
        system, gate, _clusters, proposals = prepare_induction_from_texts(texts)
        proposal = proposals[0]
        hypothesis = next(
            item for item in proposal.payload["hypothesis_space"]
            if item["operation"] == "subtract" and item["left"] == "u:yuan@甲" and item["right"] == "u:yuan@乙" and item["scale"] == 1
        )
        OracleSelectionService(gate).select(proposal.proposal_id, hypothesis["hypothesis_id"], "r14测试oracle")
        true_response = system.ask(texts[0])
        violated_response = system.ask(texts[1])
        self.assertEqual(true_response.payload["result"], 9)
        self.assertNotIn("premise_reports", true_response.payload)
        self.assertEqual(true_response.footnotes, [])
        self.assertIsNone(violated_response.payload.get("result"))
        self.assertNotEqual(violated_response.status.value, "answered")
        self.assertEqual(violated_response.payload["premise_gate"]["action"], "suppress_answer")
        self.assertIsNone(true_response.premise_truth)
        self.assertNotIn("premise_reports", violated_response.payload)
        self.assertIsNotNone(violated_response.premise_truth)
        self.assertTrue(violated_response.premise_truth["violated"])
        self.assertEqual(len(violated_response.premise_truth["reports"]), 1)
        self.assertEqual(violated_response.epistemology["outcome"], "premise_conflict_refusal")
        self.assertTrue(any("前提真值警告" in note for note in violated_response.footnotes))

    def test_reject_mode_blocks_before_domain_output_and_leaves_visible_shadow(self):
        control_plane = ControlPlane.with_default_domains(premise_truth_reporter=PremiseTruthReporter(mode="reject"))
        system = RuleIntelligenceSystem(control_plane=control_plane)
        response = system.ask("甲16元，乙35元，甲比乙贵多少")
        self.assertEqual(response.status.value, "no_evidence")
        self.assertEqual(response.reason, "premise_truth_violation")
        self.assertNotIn("premise_reports", response.payload)
        self.assertIsNotNone(response.premise_truth)
        self.assertEqual(len(response.premise_truth["reports"]), 1)
        self.assertNotIn("premise_truth", " ".join(response.trace))
        self.assertEqual(control_plane.shadow.events[-1].insertion_point, "premise_truth")

    def test_equal_values_violate_strict_comparative_assertion(self):
        reporter = PremiseTruthReporter()
        reports = reporter.inspect("甲20元，乙20元，甲比乙贵多少")
        self.assertEqual(len(reports), 1)
        self.assertEqual(reports[0].observed_order, "subject_eq_object")

    def test_registered_detectors_consume_semantic_frame_not_raw_text(self):
        observed = []

        class RecordingDetector:
            detector_id = "recording.test"

            def detect(self, semantics):
                observed.append(semantics)
                return []

        reporter = PremiseTruthReporter(detectors=[RecordingDetector()])
        self.assertEqual(reporter.inspect("甲16元，乙35元，甲比乙贵多少"), [])
        self.assertEqual(len(observed), 1)
        self.assertIsInstance(observed[0], InputSemantics)
        self.assertEqual(len(observed[0].numeric_mentions), 2)
        self.assertEqual(len(observed[0].comparative_assertions), 1)

    def test_part_whole_violation_is_currently_outside_detector_boundary(self):
        reporter = PremiseTruthReporter()
        self.assertEqual(reporter.inspect("部分60元，总数50元，部分比总数多多少"), [])


if __name__ == "__main__":
    unittest.main()
