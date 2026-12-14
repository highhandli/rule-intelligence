import unittest

from ruleintel.control_plane import ControlPlane
from ruleintel.generator import (
    CandidateGenerator,
    CandidateThroughputScheduler,
    generated_rule_replay_runner,
    make_control_plane_generated_activator,
)
from ruleintel.learning import (
    CrystallizationGate,
    GateError,
    LearningLoop,
    ShadowCluster,
    ShadowEvent,
)
from ruleintel.system import RuleIntelligenceSystem


class ExtinctionReviewTests(unittest.TestCase):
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
        for text in ("速度10m/s时间5s求路程", "速度20m/s时间3s求路程"):
            system.ask(text)
        proposal = generator.generate(loop.shadow.mine_shadow(min_frequency=2)[0])
        gate.approve(proposal.proposal_id, "reviewer-A")
        return system, loop, gate, proposal

    def test_recent_use_resets_inactivity_clock(self):
        system, _, gate, proposal = self.make_system()
        response = system.ask("速度8m/s时间6s求路程")
        self.assertEqual(response.payload["result"], 48)
        usage = gate.rule_usage[proposal.proposal_id]
        self.assertEqual(usage.use_count, 1)

        candidates = gate.scan_extinction_candidates(
            inactivity_seconds=100,
            now=usage.last_used_at + 99,
        )
        self.assertEqual(candidates, ())

    def test_expiry_only_queues_review_and_named_approval_extinguishes(self):
        system, _, gate, proposal = self.make_system()
        activated = gate.rule_usage[proposal.proposal_id].activated_at
        review, = gate.scan_extinction_candidates(
            inactivity_seconds=10,
            now=activated + 10,
        )
        registration = system.control_plane.generated_rule_registry[proposal.proposal_id]
        self.assertEqual(review.status, "pending")
        self.assertTrue(proposal.active)
        self.assertEqual(registration["status"], "active")

        with self.assertRaises(GateError):
            gate.resolve_extinction_review(review.review_id, " ", extinguish=True)
        self.assertTrue(proposal.active)

        resolved = gate.resolve_extinction_review(
            review.review_id,
            "reviewer-B",
            extinguish=True,
            now=activated + 11,
        )
        self.assertEqual(resolved.status, "extinguished")
        self.assertEqual(resolved.reviewer, "reviewer-B")
        self.assertFalse(proposal.active)
        self.assertEqual(proposal.status.value, "revoked")
        self.assertEqual(registration["status"], "disabled_but_visible")
        self.assertEqual(registration["status_history"][-1]["action"], "extinguished")
        self.assertNotIn(proposal.proposal_id, gate.pending)

        after = system.ask("速度8m/s时间6s求路程")
        self.assertNotEqual(after.payload.get("result"), 48)

    def test_retain_decision_stays_active_and_starts_a_new_review_window(self):
        _, _, gate, proposal = self.make_system()
        activated = gate.rule_usage[proposal.proposal_id].activated_at
        review, = gate.scan_extinction_candidates(10, now=activated + 10)
        retained = gate.resolve_extinction_review(
            review.review_id,
            "reviewer-C",
            extinguish=False,
            now=activated + 12,
        )
        self.assertEqual(retained.status, "retained")
        self.assertTrue(proposal.active)
        self.assertEqual(
            gate.scan_extinction_candidates(10, now=activated + 21),
            (),
        )
        second, = gate.scan_extinction_candidates(10, now=activated + 22)
        self.assertEqual(second.status, "pending")

    def test_new_use_withdraws_stale_extinction_review(self):
        system, _, gate, proposal = self.make_system()
        activated = gate.rule_usage[proposal.proposal_id].activated_at
        review, = gate.scan_extinction_candidates(10, now=activated + 10)

        response = system.ask("速度8m/s时间6s求路程")

        self.assertEqual(response.payload["result"], 48)
        self.assertEqual(
            gate.extinction_reviews[review.review_id].status,
            "withdrawn_by_activity",
        )
        with self.assertRaises(GateError):
            gate.resolve_extinction_review(
                review.review_id,
                "reviewer-D",
                extinguish=True,
                now=activated + 11,
            )
        self.assertTrue(proposal.active)
        self.assertEqual(
            gate.scan_extinction_candidates(10, now=activated + 20),
            (),
        )


class CandidateThroughputTests(unittest.TestCase):
    def make_cluster(self, insertion_point, signature, texts):
        return ShadowCluster(
            signature=signature,
            events=tuple(
                ShadowEvent(
                    text=text,
                    insertion_point=insertion_point,
                    path=("test", insertion_point),
                    reason="unhandled",
                )
                for text in texts
            ),
            insertion_point=insertion_point,
        )

    def make_scheduler(self, limit=2):
        control_plane = ControlPlane.with_default_domains(enable_seed_relations=False)
        gate = CrystallizationGate(
            generated_rule_replay_runner,
            make_control_plane_generated_activator(control_plane),
        )
        return gate, CandidateThroughputScheduler(CandidateGenerator(gate), limit)

    def test_dispatch_is_capped_fair_deduplicated_and_never_approves(self):
        gate, scheduler = self.make_scheduler(limit=2)
        distance = self.make_cluster(
            "route-A",
            "distance-shape",
            ("速度10m/s时间5s求路程", "速度20m/s时间3s求路程"),
        )
        power = self.make_cluster(
            "route-A",
            "power-shape",
            ("功100J时间5s求功率", "功60J时间3s求功率"),
        )
        velocity = self.make_cluster(
            "route-B",
            "velocity-shape",
            ("路程100m时间5s求速度", "路程60m时间3s求速度"),
        )

        self.assertEqual(scheduler.enqueue((distance, power, velocity)), 3)
        self.assertEqual(scheduler.enqueue((distance,)), 0)
        first = scheduler.dispatch_cycle()
        self.assertEqual(first.processed, 2)
        self.assertEqual(first.generated, 2)
        self.assertEqual(first.refused, 0)
        self.assertEqual(first.deferred, 1)
        self.assertEqual(
            [result.insertion_point for result in first.results],
            ["route-A", "route-B"],
        )
        self.assertEqual(scheduler.max_queue_depth, 3)
        self.assertEqual(len(gate.pending), 2)
        self.assertTrue(all(not proposal.active for proposal in gate.pending.values()))

        second = scheduler.dispatch_cycle()
        self.assertEqual(second.processed, 1)
        self.assertEqual(second.generated, 1)
        self.assertEqual(second.deferred, 0)
        self.assertEqual(scheduler.processed, 3)
        self.assertEqual(scheduler.generated, 3)
        self.assertEqual(len(gate.pending), 3)
        self.assertTrue(all(not proposal.active for proposal in gate.pending.values()))

    def test_throughput_configuration_and_cycle_budget_are_positive(self):
        gate, scheduler = self.make_scheduler(limit=1)
        with self.assertRaises(ValueError):
            CandidateThroughputScheduler(CandidateGenerator(gate), per_cycle_limit=0)
        with self.assertRaises(ValueError):
            scheduler.dispatch_cycle(limit=0)


if __name__ == "__main__":
    unittest.main()
