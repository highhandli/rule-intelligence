import unittest

from ruleintel.control_plane import ControlPlane
from ruleintel.core import ResponseStatus
from ruleintel.generator import (
    CandidateGenerator,
    generated_rule_replay_runner,
    make_control_plane_generated_activator,
)
from ruleintel.learning import CrystallizationGate, LearningLoop, ReplayCase
from ruleintel.system import RuleIntelligenceSystem


class FalsificationEvidenceThresholdTests(unittest.TestCase):
    def make_system(self):
        control_plane = ControlPlane.with_default_domains(enable_seed_relations=False)
        gate = CrystallizationGate(
            generated_rule_replay_runner,
            make_control_plane_generated_activator(control_plane),
        )
        loop = LearningLoop(gate)
        system = RuleIntelligenceSystem(control_plane)
        system.attach_learning(loop)
        generator = CandidateGenerator(gate)
        return system, loop, gate, generator

    def activate_velocity_rule(self, wrong: bool = False):
        system, loop, gate, generator = self.make_system()
        for text in ["路程100m，时间5s，求速度", "路程80m，时间4s，求速度"]:
            self.assertEqual(system.ask(text).status, ResponseStatus.NOT_APPLICABLE)
        proposal = generator.generate(loop.shadow.mine_shadow(min_frequency=2)[0])
        if wrong:
            proposal.payload["rule_body"]["formula"] = "2*distance/time"
            proposal.positive_cases = [
                ReplayCase(case.input, "answered", 40, note="intentionally wrong but self-consistent oracle")
                for case in proposal.positive_cases
            ]
        gate.approve(proposal.proposal_id, "老张")
        return system, loop, gate, generator, proposal

    def test_one_bare_rebuttal_challenges_but_does_not_kill_and_answer_carries_dispute_label(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule()
        question = "路程100m，时间5s，求速度"
        self.assertEqual(system.ask(question).status, ResponseStatus.ANSWERED)

        rebuttal = system.ask("你答错了")
        registration = system.control_plane.generated_rule_registry[proposal.proposal_id]
        self.assertEqual(rebuttal.payload["grade"], "bare")
        self.assertEqual(registration["status"], "challenged")
        self.assertFalse(registration["handler"].disabled)
        self.assertEqual(registration["bare_reporter_counts"], {"user": 1})
        regression = [event for event in loop.shadow.events if event.channel == "regression"]
        self.assertEqual(len(regression), 1)
        self.assertIn("反驳原文：你答错了", regression[0].text)

        again = system.ask(question)
        self.assertEqual(again.status, ResponseStatus.ANSWERED)
        self.assertEqual(again.payload["result"], 20)
        self.assertIn("该规则有未决争议", again.text)
        self.assertEqual(again.payload["dispute"], "challenged_unresolved")
        record = registration["rebuttals"][0]
        self.assertEqual(record["reporter"], "user")
        self.assertEqual(record["original_text"], "你答错了")
        self.assertIn("timestamp", record)
        self.assertEqual(record["signature_kind"], "anonymous_self_claim_not_identity")

    def test_correct_value_rebuttal_disables_and_queues_regression_repair_replay_material(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule(wrong=True)
        question = "路程100m，时间5s，求速度"
        wrong_answer = system.ask(question)
        self.assertEqual(wrong_answer.payload["result"], 40)

        rebuttal = system.ask("你答错了，应该是20m/s")
        registration = system.control_plane.generated_rule_registry[proposal.proposal_id]
        self.assertEqual(rebuttal.payload["grade"], "correct_value")
        self.assertEqual(registration["status"], "disabled_but_visible")
        repair_id = rebuttal.payload["repair_proposal_id"]
        self.assertIsNotNone(repair_id)
        self.assertIn(repair_id, gate.pending)
        repair = gate.pending[repair_id]
        self.assertEqual(repair.kind, "regression_repair")
        self.assertEqual(repair.insertion_point, "regression")
        self.assertEqual(len(repair.positive_cases), 1)
        self.assertEqual(repair.positive_cases[0].input, question)
        self.assertEqual(repair.positive_cases[0].expected, 20)
        self.assertIn("falsification-corrected", repair.positive_cases[0].note)
        self.assertEqual(repair.payload["repair_of"], proposal.proposal_id)
        self.assertEqual(repair.payload["falsification_correct_value"], {"value": 20, "unit": "m/s"})

    def test_reproducible_counterexample_rebuttal_disables_immediately(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule()
        system.ask("路程100m，时间5s，求速度")
        rebuttal = system.ask("你答错了，那90/3呢")
        registration = system.control_plane.generated_rule_registry[proposal.proposal_id]
        self.assertEqual(rebuttal.payload["grade"], "reproducible_counterexample")
        self.assertEqual(registration["status"], "disabled_but_visible")
        self.assertTrue(registration["handler"].disabled)

    def test_challenged_rule_can_be_exonerated_by_named_approver_with_audit_trail(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule()
        question = "路程100m，时间5s，求速度"
        system.ask(question)
        system.ask("你答错了")
        registration = system.control_plane.generated_rule_registry[proposal.proposal_id]
        self.assertEqual(registration["status"], "challenged")

        result = system.exonerate(proposal.proposal_id, approver="老张", reason="查明原答正确，空口反驳不成立")
        self.assertEqual(result["status"], "active")
        self.assertEqual(registration["status"], "active")
        self.assertFalse(registration["challenge_open"])
        restored = system.ask(question)
        self.assertEqual(restored.status, ResponseStatus.ANSWERED)
        self.assertNotIn("该规则有未决争议", restored.text)
        last = registration["status_history"][-1]
        self.assertEqual(last["action"], "exonerated_active")
        self.assertEqual(last["actor"], "老张")
        self.assertIn("restored_from=challenged", last["note"])
        self.assertEqual(registration["bare_reporter_counts"], {})
        system.ask("你答错了")
        self.assertEqual(registration["bare_reporter_counts"], {"user": 1})
        self.assertNotIn("downgrade_proposal_id", registration)

    def test_same_reporter_twice_and_two_reporters_once_both_create_approval_gated_downgrade(self):
        outcomes = []
        for reporters in (("甲", "甲"), ("乙", "丙")):
            system, loop, gate, generator, proposal = self.activate_velocity_rule()
            question = "路程100m，时间5s，求速度"
            system.ask(question)
            first = system.ask(f"署名:{reporters[0]} 你答错了")
            self.assertIsNone(first.payload["downgrade_proposal_id"])
            system.ask(question)
            second = system.ask(f"署名:{reporters[1]} 你答错了")
            downgrade_id = second.payload["downgrade_proposal_id"]
            self.assertIsNotNone(downgrade_id)
            registration = system.control_plane.generated_rule_registry[proposal.proposal_id]
            expected_counts = {reporters[0]: 2} if reporters[0] == reporters[1] else {reporters[0]: 1, reporters[1]: 1}
            self.assertEqual(registration["bare_reporter_counts"], expected_counts)
            self.assertEqual(registration["status"], "challenged")
            self.assertFalse(registration["handler"].disabled)
            gate.approve(downgrade_id, "老张")
            self.assertEqual(registration["status"], "disabled_but_visible")
            outcomes.append(expected_counts)
        self.assertEqual(outcomes[0], {"甲": 2})
        self.assertEqual(outcomes[1], {"乙": 1, "丙": 1})


if __name__ == "__main__":
    unittest.main()
