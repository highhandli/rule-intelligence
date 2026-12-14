import unittest

from ruleintel.control_plane import ControlPlane
from ruleintel.core import ResponseStatus
from ruleintel.generator import (
    CandidateGenerator,
    GenerationRefusal,
    generated_rule_replay_runner,
    make_control_plane_generated_activator,
)
from ruleintel.learning import CrystallizationGate, LearningLoop
from ruleintel.shadow_issues import IssueStateError
from ruleintel.system import RuleIntelligenceSystem


class ShadowIssueTrackerTests(unittest.TestCase):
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

    def activate_velocity_rule(self):
        system, loop, gate, generator = self.make_system()
        texts = ["路程100m，时间5s，求速度", "路程80m，时间4s，求速度"]
        for text in texts:
            self.assertEqual(system.ask(text).status, ResponseStatus.NOT_APPLICABLE)
        cluster = loop.shadow.mine_shadow(min_frequency=2)[0]
        proposal = generator.generate(cluster)
        self.assertEqual(proposal.payload["rule_body"]["formula"], "distance/time")
        gate.approve(proposal.proposal_id, "老张")
        return system, loop, gate, generator, proposal

    def test_explicit_rebuttal_disables_rule_and_later_same_shape_returns_to_shadow(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule()
        question = "路程100m，时间5s，求速度"
        first = system.ask(question)
        self.assertEqual(first.status, ResponseStatus.ANSWERED)
        self.assertEqual(first.payload["result"], 20)
        registry = system.control_plane.generated_rule_registry
        self.assertEqual(registry[proposal.proposal_id]["status"], "active")
        shadow_before = len(loop.shadow.events)

        rebuttal = "你答错了，那90/3呢"
        falsified = system.ask(rebuttal)
        self.assertEqual(falsified.status, ResponseStatus.ANSWERED)
        self.assertEqual(registry[proposal.proposal_id]["status"], "disabled_but_visible")
        self.assertIn(proposal.proposal_id, registry)
        regression_events = [event for event in loop.shadow.events if event.channel == "regression"]
        self.assertEqual(len(regression_events), 1)
        self.assertIn(question, regression_events[0].text)
        self.assertIn(rebuttal, regression_events[0].text)
        self.assertIn("反驳原文：你答错了", regression_events[0].text)

        later = system.ask("路程80m，时间4s，求速度")
        self.assertEqual(later.status, ResponseStatus.NOT_APPLICABLE)
        self.assertEqual(loop.shadow.events[-1].text, "路程80m，时间4s，求速度")
        self.assertEqual(loop.shadow.events[-1].channel, "open")
        self.assertGreater(len(loop.shadow.events), shadow_before)

    def test_regression_and_open_tracks_never_merge_as_proposal_material(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule()
        system.ask("路程100m，时间5s，求速度")
        system.ask("你答错了，那90/3呢")

        open_clusters = loop.shadow.mine_shadow(min_frequency=1, channel="open")
        regression_clusters = loop.shadow.mine_shadow(min_frequency=1, channel="regression")
        all_clusters = loop.shadow.mine_shadow(min_frequency=1)
        self.assertTrue(open_clusters)
        self.assertEqual(len(regression_clusters), 1)
        self.assertTrue(all(event.channel == "open" for cluster in all_clusters for event in cluster.events))
        self.assertFalse(any("反驳原文" in event.text for cluster in open_clusters for event in cluster.events))
        refusal = generator.generate(regression_clusters[0])
        self.assertIsInstance(refusal, GenerationRefusal)
        self.assertIn("不可作为普通提案原料", refusal.reason)

    def test_generation_claims_entries_and_full_lifecycle_history_is_queryable(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule()
        tracker = loop.issue_tracker
        claimed = [issue for issue in tracker.issues.values() if issue.state == "claimed"]
        self.assertGreaterEqual(len(claimed), 2)

        first = claimed[0]
        tracker.resolve(first.issue_id, trigger="approver", note="approved rule covers it")
        history = tracker.history(first.issue_id)
        states = [(entry["from_state"], entry["to_state"]) for entry in history]
        self.assertEqual(states[0], (None, "open"))
        self.assertIn(("open", "clustered"), states)
        self.assertIn(("clustered", "claimed"), states)
        self.assertEqual(states[-1], ("claimed", "resolved"))
        self.assertTrue(all(entry["timestamp"] and entry["iso_time"] for entry in history))
        self.assertEqual([entry["trigger"] for entry in history], ["user", "generator", "generator", "approver"])

    def test_wontfix_requires_prior_review_and_named_approver_not_machine_declaration(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule()
        tracker = loop.issue_tracker
        issue = next(issue for issue in tracker.issues.values() if issue.state == "claimed")
        tracker.request_wontfix(issue.issue_id, requester="generator", note="cluster judged permanently out of scope")
        with self.assertRaises(IssueStateError):
            tracker.transition(issue.issue_id, "wontfix", "generator", "machine tried to self-declare")
        transition = tracker.approve_wontfix(issue.issue_id, approver="老张")
        self.assertEqual(transition.trigger, "approver")
        self.assertEqual(tracker.issues[issue.issue_id].state, "wontfix")
        self.assertIn("approved_by=老张", tracker.history(issue.issue_id)[-1]["note"])


if __name__ == "__main__":
    unittest.main()
