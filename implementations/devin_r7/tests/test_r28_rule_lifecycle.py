import unittest

from ruleintel.control_plane import ControlPlane
from ruleintel.core import ResponseStatus
from ruleintel.generator import CandidateGenerator, generated_rule_replay_runner, make_control_plane_generated_activator
from ruleintel.learning import CrystallizationGate, LearningLoop, ReplayCase
from ruleintel.system import RuleIntelligenceSystem


class R28RuleLifecycleTests(unittest.TestCase):
    def make_system(self, wrong=False):
        control_plane = ControlPlane.with_default_domains(enable_seed_relations=False)
        gate = CrystallizationGate(generated_rule_replay_runner, make_control_plane_generated_activator(control_plane))
        loop = LearningLoop(gate)
        system = RuleIntelligenceSystem(control_plane)
        system.attach_learning(loop)
        generator = CandidateGenerator(gate)
        for text in ["路程100m，时间5s，求速度", "路程80m，时间4s，求速度"]:
            system.ask(text)
        proposal = generator.generate(loop.shadow.mine_shadow(min_frequency=2)[0])
        if wrong:
            proposal.payload["rule_body"]["formula"] = "2*distance/time"
            proposal.positive_cases = [ReplayCase(case.input, "answered", 40, note="synthetic wrong oracle") for case in proposal.positive_cases]
        gate.approve(proposal.proposal_id, "老张")
        return system, proposal

    def test_two_phase_systematic_counterexample_revokes_and_marks_history(self):
        system, proposal = self.make_system(wrong=True)
        question = "路程100m，时间5s，求速度"
        first = system.ask(question)
        self.assertEqual(first.status, ResponseStatus.ANSWERED)
        lifecycle = system.control_plane.rule_lifecycle
        record = lifecycle.records[proposal.proposal_id]
        self.assertEqual(record.state.value, "approved")
        self.assertEqual(record.answer_refs[-1]["lifecycle_consequence"], "active")

        rebuttal = system.ask("你答错了，应该是20m/s")
        self.assertEqual(rebuttal.payload["grade"], "correct_value")
        self.assertEqual(record.state.value, "revoked")
        self.assertTrue(record.transitions)
        final = record.transitions[-1]
        self.assertEqual(final.new_state, "revoked")
        self.assertTrue(final.trigger_witness_ids)
        self.assertEqual(final.impact_scope, "new answers blocked; historical answers propagated")
        self.assertEqual(final.propagation["historical_answer_count_marked"], 1)
        self.assertFalse(final.propagation["provenance_gap"])
        self.assertEqual(record.answer_refs[-1]["lifecycle_consequence"], "withdrawn_pending_recheck")
        self.assertIn("withdrawn_by_transition", record.answer_refs[-1])

        system.new_session()
        after = system.ask(question)
        self.assertNotEqual(after.status, ResponseStatus.ANSWERED)
        self.assertIsNone(after.payload.get("result"))

    def test_isolated_bare_noise_opens_review_but_does_not_revoke(self):
        system, proposal = self.make_system()
        question = "路程100m，时间5s，求速度"
        self.assertEqual(system.ask(question).status, ResponseStatus.ANSWERED)
        system.ask("你答错了")
        record = system.control_plane.rule_lifecycle.records[proposal.proposal_id]
        self.assertEqual(record.state.value, "under_review")
        review_transition = record.transitions[-1]
        self.assertTrue(review_transition.evidence_matrix["isolated_noise_only"])
        again = system.ask(question)
        self.assertEqual(again.status, ResponseStatus.ANSWERED)
        self.assertEqual(again.payload["result"], 20)
        self.assertNotEqual(record.state.value, "revoked")

    def test_revision_records_boundary_diff_and_marks_old_answer_for_review(self):
        system, proposal = self.make_system()
        question = "路程100m，时间5s，求速度"
        self.assertEqual(system.ask(question).status, ResponseStatus.ANSWERED)
        system.ask("你答错了")
        lifecycle = system.control_plane.rule_lifecycle
        record = lifecycle.records[proposal.proposal_id]
        old_boundary = dict(record.boundary_definition)
        new_boundary = dict(old_boundary)
        new_boundary["domainRestriction"] = "synthetic revision: only explicit distance/time endpoint witnesses"
        transition = lifecycle.revise_rule(
            proposal.proposal_id,
            actor="老张",
            new_boundary=new_boundary,
            evidence_matrix={"review": "synthetic two-phase boundary narrowing", "isolated_noise_only": True},
            witness_ids=tuple(row.witness_id for row in record.witnesses),
        )
        self.assertEqual(record.state.value, "revised")
        self.assertEqual(transition.boundary_diff["old_boundary"], old_boundary)
        self.assertEqual(transition.boundary_diff["new_boundary"], new_boundary)
        self.assertEqual(record.answer_refs[0]["lifecycle_consequence"], "superseded_boundary_requires_review")
        self.assertEqual(transition.propagation["historical_answer_count_marked"], 1)

    def test_lifecycle_audit_is_machine_readable_and_append_only(self):
        system, proposal = self.make_system()
        system.ask("路程100m，时间5s，求速度")
        audit = system.control_plane.rule_lifecycle.audit()
        self.assertEqual(audit["format"], "rule_lifecycle_audit.v1")
        self.assertIn(proposal.proposal_id, audit["records"])
        self.assertGreaterEqual(audit["transition_count"], 1)
        self.assertTrue(audit["machine_verified"])


if __name__ == "__main__":
    unittest.main()
