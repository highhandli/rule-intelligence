import unittest

from ruleintel.control_plane import ControlPlane
from ruleintel.generator import CandidateGenerator, generated_rule_replay_runner, make_control_plane_generated_activator
from ruleintel.learning import CrystallizationGate, LearningLoop
from ruleintel.scheduler import ThroughputScheduler
from ruleintel.system import RuleIntelligenceSystem


class ThroughputSchedulerTests(unittest.TestCase):
    def test_user_input_outranks_previously_enqueued_background_work_under_budget(self):
        scheduler = ThroughputScheduler(max_queue=10, cost_budget_per_cycle=2)
        order = []
        low = scheduler.submit("shadow_mining", "mine", lambda payload: order.append(payload) or payload, priority=10, cost=2)
        high = scheduler.submit("user_input", "answer", lambda payload: order.append(payload) or payload, priority=100, cost=2)
        first = scheduler.run_cycle()
        self.assertEqual(first.completed_job_ids, (high.job_id,))
        self.assertEqual(order, ["answer"])
        self.assertEqual(low.status, "pending")
        second = scheduler.run_cycle()
        self.assertEqual(second.completed_job_ids, (low.job_id,))
        self.assertEqual(order, ["answer", "mine"])
        metrics = scheduler.metrics()
        self.assertEqual(metrics["completed"], 2)
        self.assertEqual(metrics["throughput_jobs_per_cycle"], 1.0)

    def test_backpressure_rejects_explicitly_and_never_silently_drops(self):
        scheduler = ThroughputScheduler(max_queue=2, cost_budget_per_cycle=10)
        noop = lambda payload: payload
        first = scheduler.submit("user_input", 1, noop, priority=100, cost=1)
        second = scheduler.submit("proposal_generation", 2, noop, priority=50, cost=1)
        third = scheduler.submit("shadow_mining", 3, noop, priority=10, cost=1)
        self.assertEqual(first.status, "pending")
        self.assertEqual(second.status, "pending")
        self.assertEqual(third.status, "rejected")
        self.assertIn("backpressure", third.rejection_reason)
        self.assertIn("not silently dropped", third.rejection_reason)
        self.assertEqual(scheduler.metrics()["rejected"], 1)

    def test_high_priority_user_input_preempts_background_with_explicit_rejection_receipt(self):
        scheduler = ThroughputScheduler(max_queue=2, cost_budget_per_cycle=10)
        noop = lambda payload: payload
        low1 = scheduler.submit("shadow_mining", "a", noop, priority=10, cost=1)
        low2 = scheduler.submit("proposal_generation", "b", noop, priority=20, cost=1)
        high = scheduler.submit("user_input", "urgent", noop, priority=100, cost=1)
        self.assertEqual(high.status, "pending")
        self.assertEqual(low1.status, "rejected")
        self.assertIn("preempted", low1.rejection_reason)
        self.assertEqual(low2.status, "pending")
        self.assertEqual(len(scheduler.pending_jobs()), 2)

    def test_job_failure_is_ledgered_not_silent(self):
        scheduler = ThroughputScheduler(max_queue=2, cost_budget_per_cycle=2)
        def explode(payload):
            raise ValueError("boom")
        job = scheduler.submit("shadow_mining", "x", explode, priority=10, cost=1)
        scheduler.run_cycle()
        self.assertEqual(job.status, "failed")
        self.assertIn("boom", job.failure)
        self.assertEqual(scheduler.metrics()["failed"], 1)

    def test_real_induction_batch_is_scheduled_behind_user_input_and_still_cannot_self_activate(self):
        control_plane = ControlPlane.with_default_domains(enable_seed_relations=False)
        gate = CrystallizationGate(
            generated_rule_replay_runner,
            make_control_plane_generated_activator(control_plane),
        )
        loop = LearningLoop(gate)
        system = RuleIntelligenceSystem(control_plane)
        system.attach_learning(loop)
        generator = CandidateGenerator(gate)
        for text in ["路程100m，时间5s，求速度", "路程80m，时间4s，求速度"]:
            system.ask(text)
        control_plane.manager.scheduler.cost_budget_per_cycle = 5
        induction = system.schedule_induction_batch(generator, min_frequency=2, priority=20, cost=5)
        user = control_plane.submit_background_work(
            "user_input",
            "1+1=?",
            lambda payload: system.ask(payload),
            priority=100,
            cost=4,
        )
        first = control_plane.manager.scheduler.run_cycle()
        self.assertEqual(first.completed_job_ids, (user.job_id,))
        self.assertEqual(induction.status, "pending")
        self.assertEqual(gate.pending, {})
        second = control_plane.manager.scheduler.run_cycle()
        self.assertEqual(second.completed_job_ids, (induction.job_id,))
        self.assertEqual(induction.status, "completed")
        self.assertEqual(len(induction.result), 1)
        self.assertTrue(induction.result[0]["produced"])
        proposal_id = induction.result[0]["proposal_id"]
        self.assertIn(proposal_id, gate.pending)
        self.assertFalse(gate.pending[proposal_id].active)

    def test_control_plane_batch_executes_through_scheduler_and_exposes_metrics(self):
        plane = ControlPlane.with_default_domains(enable_seed_relations=False)
        batch = plane.handle_batch(["1+1=?", "完全未知输入"])
        self.assertEqual(len(batch["responses"]), 2)
        self.assertEqual(batch["rejected"], {})
        statuses = sorted(result.response.status.value for result in batch["responses"].values())
        self.assertEqual(statuses, ["answered", "not_applicable"])
        self.assertGreaterEqual(batch["metrics"]["completed"], 2)
        self.assertIn("throughput_cost_per_cycle", batch["metrics"])


if __name__ == "__main__":
    unittest.main()
