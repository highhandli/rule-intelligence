import copy
import unittest

from ruleintel.control_plane import ControlPlane
from ruleintel.core import ResponseStatus
from ruleintel.generator import CandidateGenerator, generated_rule_replay_runner, make_control_plane_generated_activator
from ruleintel.learning import CrystallizationGate, LearningLoop
from ruleintel.system import RuleIntelligenceSystem


class ShadowExtinctionReviewTests(unittest.TestCase):
    def make_system(self, activation_threshold=1):
        control_plane = ControlPlane.with_default_domains(enable_seed_relations=False)
        gate = CrystallizationGate(
            generated_rule_replay_runner,
            make_control_plane_generated_activator(control_plane),
        )
        loop = LearningLoop(gate)
        system = RuleIntelligenceSystem(control_plane)
        system.attach_learning(loop)
        system.shadow_review.activation_threshold = activation_threshold
        generator = CandidateGenerator(gate)
        return system, loop, gate, generator

    def activate_velocity_rule(self, system, loop, gate, generator, approver="老张"):
        texts = ["路程100m，时间5s，求速度", "路程80m，时间4s，求速度"]
        for text in texts:
            self.assertEqual(system.ask(text).status, ResponseStatus.NOT_APPLICABLE)
        cluster = loop.shadow.mine_shadow(min_frequency=2)[0]
        proposal = generator.generate(cluster)
        gate.approve(proposal.proposal_id, approver)
        return proposal, texts

    def mark_current_issues_wontfix(self, loop):
        tracker = loop.issue_tracker
        for issue in list(tracker.issues.values()):
            tracker.transition(issue.issue_id, "clustered", "generator")
            tracker.transition(issue.issue_id, "claimed", "generator")
            tracker.request_wontfix(issue.issue_id, requester="tester", note="old rulebase cannot solve")
            tracker.approve_wontfix(issue.issue_id, approver="老张")

    def test_activation_threshold_requires_configured_number_of_major_updates(self):
        system, loop, gate, generator = self.make_system(activation_threshold=2)
        proposal, _ = self.activate_velocity_rule(system, loop, gate, generator)
        self.assertEqual(len(system.shadow_review.runs), 0)
        self.assertEqual(system.shadow_review.activations_since_review, 1)

        for text in ["功100J，时间5s，求功率", "功60J，时间3s，求功率"]:
            system.ask(text)
        power_cluster = next(
            cluster for cluster in loop.shadow.mine_shadow(min_frequency=2)
            if any("求功率" in event.text for event in cluster.events)
        )
        power_proposal = generator.generate(power_cluster)
        gate.approve(power_proposal.proposal_id, "老张")
        self.assertEqual(len(system.shadow_review.runs), 1)
        run = system.shadow_review.latest_run()
        trigger = system.shadow_review.triggers[run.trigger_id]
        self.assertEqual(trigger.kind, "automatic")
        self.assertEqual(trigger.activation_count, 2)
        self.assertIn("threshold 2", trigger.reason)
        self.assertTrue(trigger.ruleset_version.startswith("ruleset-2-"))
        self.assertEqual(system.shadow_review.activations_since_review, 0)

    def test_a_major_update_trigger_replays_shadow_resurrects_wontfix_and_answers(self):
        system, loop, gate, generator = self.make_system(activation_threshold=1)
        texts = ["路程100m，时间5s，求速度", "路程80m，时间4s，求速度"]
        for text in texts:
            self.assertEqual(system.ask(text).status, ResponseStatus.NOT_APPLICABLE)
        self.mark_current_issues_wontfix(loop)
        issue_count_before = len(loop.issue_tracker.issues)
        shadow_count_before = len(loop.shadow.events)

        cluster = loop.shadow.mine_shadow(min_frequency=2)[0]
        proposal = generator.generate(cluster)
        gate.approve(proposal.proposal_id, "老张")

        service = system.shadow_review
        self.assertEqual(len(service.runs), 1)
        run = service.latest_run()
        trigger = service.triggers[run.trigger_id]
        self.assertEqual(trigger.kind, "automatic")
        self.assertEqual(trigger.triggerer, "老张")
        self.assertTrue(trigger.timestamp)
        self.assertTrue(trigger.ruleset_version.startswith("ruleset-1-"))
        self.assertEqual(trigger.activation_count, 1)
        self.assertEqual(trigger.run_id, run.run_id)
        self.assertEqual(run.status, "queued")

        service.run_until_complete(run.run_id)
        for issue in loop.issue_tracker.issues.values():
            self.assertEqual(issue.state, "open")
            self.assertEqual(issue.transitions[-1].to_state, "open")
            self.assertEqual(issue.transitions[-1].trigger, "review")
            self.assertIn("灭绝复审复活", issue.transitions[-1].note)
            self.assertEqual(issue.review_marks[-1]["outcome"], "灭绝复审复活")
            self.assertEqual(issue.review_marks[-1]["ruleset_version"], trigger.ruleset_version)
        self.assertEqual(len(loop.issue_tracker.issues), issue_count_before)
        self.assertEqual(len(loop.shadow.events), shadow_count_before)

        answer = system.ask(texts[0])
        self.assertEqual(answer.status, ResponseStatus.ANSWERED)
        self.assertEqual(answer.payload["result"], 20)
        self.assertEqual(answer.payload["unit"], "m/s")

    def test_b_regression_replay_marks_regression_origin_and_never_returns_to_open(self):
        system, loop, gate, generator = self.make_system()
        proposal, texts = self.activate_velocity_rule(system, loop, gate, generator)
        question = texts[0]
        self.assertEqual(system.ask(question).payload["result"], 20)
        system.ask("你答错了，那90/3呢")
        regression_issue = next(issue for issue in loop.issue_tracker.issues.values() if issue.channel == "regression")
        self.assertEqual(regression_issue.state, "regression")
        system.exonerate(proposal.proposal_id, "老张", "复审测试：查明反例不成立，恢复可解状态")
        issue_count_before = len(loop.issue_tracker.issues)

        result = system.trigger_shadow_review("老张", "manual regression review", batch_size=10)
        self.assertTrue(result.created)
        system.run_shadow_review_until_complete(result.run.run_id)

        self.assertEqual(regression_issue.channel, "regression")
        self.assertEqual(regression_issue.state, "resolved")
        self.assertNotIn(("regression", "open"), [(item.from_state, item.to_state) for item in regression_issue.transitions])
        self.assertFalse(any(item.to_state == "open" for item in regression_issue.transitions))
        mark = regression_issue.review_marks[-1]
        self.assertEqual(mark["action"], "regression_resolved")
        self.assertEqual(mark["origin_channel"], "regression")
        self.assertEqual(mark["replay_text"], question)
        self.assertTrue(mark["solvable"])
        self.assertEqual(len(loop.issue_tracker.issues), issue_count_before)
        open_clusters = loop.shadow.mine_shadow(min_frequency=1, channel="open")
        self.assertFalse(any("反驳原文" in event.text for cluster in open_clusters for event in cluster.events))

    def test_contradiction_has_review_trace_but_never_becomes_induction_material(self):
        system, loop, gate, generator = self.make_system()
        response = system.ask("路程100m，路程150m，时间5s，求速度")
        self.assertEqual(response.status, ResponseStatus.NOT_APPLICABLE)
        issue = next(issue for issue in loop.issue_tracker.issues.values() if issue.channel == "contradiction")
        result = system.trigger_shadow_review("老张", "manual contradiction trace review")
        system.run_shadow_review_until_complete(result.run.run_id)

        self.assertEqual(issue.channel, "contradiction")
        self.assertEqual(issue.state, "regression")
        self.assertFalse(any(item.to_state == "open" for item in issue.transitions))
        mark = issue.review_marks[-1]
        self.assertEqual(mark["outcome"], "contradiction_trace")
        self.assertEqual(mark["action"], "trace_only_not_induction_material")
        self.assertEqual(loop.shadow.mine_shadow(min_frequency=1, channel="open"), [])

    def test_c_same_version_repeated_review_is_idempotent_and_has_no_state_oscillation(self):
        system, loop, gate, generator = self.make_system()
        for text in ["未知星外来物甲", "未知星外来物乙", "未知星外来物丙"]:
            system.ask(text)
        first = system.trigger_shadow_review("老张", "manual first full review", batch_size=2)
        self.assertTrue(first.created)
        self.assertEqual(first.trigger.kind, "manual")
        self.assertEqual(first.trigger.triggerer, "老张")
        self.assertTrue(first.trigger.timestamp)
        self.assertTrue(first.trigger.ruleset_version.startswith("ruleset-0-"))
        system.run_shadow_review_until_complete(first.run.run_id)

        state_snapshot = copy.deepcopy(
            {
                issue_id: {
                    "state": issue.state,
                    "transitions": [(item.from_state, item.to_state, item.trigger, item.note) for item in issue.transitions],
                    "review_marks": issue.review_marks,
                }
                for issue_id, issue in loop.issue_tracker.issues.items()
            }
        )
        issue_count = len(loop.issue_tracker.issues)
        run_count = len(system.shadow_review.runs)

        duplicate = system.trigger_shadow_review("老张", "accidental duplicate same-version review", batch_size=2)
        self.assertFalse(duplicate.created)
        self.assertEqual(duplicate.run.run_id, first.run.run_id)
        self.assertEqual(len(system.shadow_review.runs), run_count)
        self.assertEqual(len(system.shadow_review.triggers), 2)
        empty_report = system.run_shadow_review_batch(first.run.run_id)
        self.assertEqual(empty_report.processed_issue_ids, tuple())

        after_snapshot = {
            issue_id: {
                "state": issue.state,
                "transitions": [(item.from_state, item.to_state, item.trigger, item.note) for item in issue.transitions],
                "review_marks": issue.review_marks,
            }
            for issue_id, issue in loop.issue_tracker.issues.items()
        }
        self.assertEqual(after_snapshot, state_snapshot)
        self.assertEqual(len(loop.issue_tracker.issues), issue_count)

    def test_d_batch_size_two_shards_resume_until_full_coverage_and_time_budget_is_enforced(self):
        system, loop, gate, generator = self.make_system()
        for text in ["未知星外来物甲", "未知星外来物乙", "未知星外来物丙", "未知星外来物丁", "未知星外来物戊"]:
            system.ask(text)
        result = system.trigger_shadow_review("老张", "manual sharded review", batch_size=2, time_budget_seconds=10.0)
        run = result.run
        first = system.run_shadow_review_batch(run.run_id)
        self.assertEqual(len(first.processed_issue_ids), 2)
        self.assertEqual(first.end_cursor, 2)
        self.assertEqual(run.status, "running")
        checkpoint = run.checkpoint()
        self.assertEqual(checkpoint["cursor"], 2)

        second = system.run_shadow_review_batch(run.run_id)
        third = system.run_shadow_review_batch(run.run_id)
        self.assertEqual(len(second.processed_issue_ids), 2)
        self.assertEqual(len(third.processed_issue_ids), 1)
        self.assertEqual(run.status, "completed")
        covered = list(first.processed_issue_ids + second.processed_issue_ids + third.processed_issue_ids)
        self.assertEqual(len(covered), len(set(covered)))
        self.assertEqual(set(covered), set(run.entry_ids))

        # A ticking clock makes the seconds budget deterministic: even with an
        # item budget of 3, the tiny time budget yields control after one item.
        timed_system, timed_loop, timed_gate, timed_generator = self.make_system()
        for text in ["计时外星甲", "计时外星乙", "计时外星丙"]:
            timed_system.ask(text)
        clock = {"now": 0.0}
        def ticking_clock():
            clock["now"] += 0.01
            return clock["now"]
        timed_system.shadow_review.time_fn = ticking_clock
        timed = timed_system.trigger_shadow_review("老张", "manual time-budget review", batch_size=3, time_budget_seconds=0.03)
        self.assertTrue(timed.created)
        timed_batch = timed_system.run_shadow_review_batch(timed.run.run_id)
        self.assertEqual(len(timed_batch.processed_issue_ids), 1)
        self.assertEqual(timed.run.status, "running")
        self.assertEqual(timed.run.remaining_entries, 2)

    def test_e_falsification_event_clock_preempts_remaining_review_batch_items(self):
        system, loop, gate, generator = self.make_system()
        for text in ["未知星外来物甲", "未知星外来物乙", "未知星外来物丙", "未知星外来物丁"]:
            system.ask(text)
        proposal, texts = self.activate_velocity_rule(system, loop, gate, generator)
        question = texts[0]
        self.assertEqual(system.ask(question).status, ResponseStatus.ANSWERED)
        service = system.shadow_review
        run = service.latest_run()
        self.assertEqual(run.status, "queued")
        self.assertGreaterEqual(run.total_entries, 6)

        injected: list[str] = []
        rebuttals = []
        def inject_falsification_after_first_item(issue_id, outcome):
            if injected:
                return
            injected.append(issue_id)
            self.assertEqual(run.cursor, 1)
            rebuttals.append(system.ask("你答错了"))

        first = service.run_next_batch(
            run.run_id,
            batch_size=2,
            time_budget_seconds=10.0,
            after_item=inject_falsification_after_first_item,
        )
        self.assertEqual(len(first.processed_issue_ids), 2)
        self.assertEqual(run.cursor, 2)
        self.assertEqual(len(injected), 1)
        self.assertEqual(rebuttals[0].status, ResponseStatus.ANSWERED)

        records = service.dual_clock.as_list()
        falsification_index = next(
            index for index, record in enumerate(records)
            if record["clock"] == "event" and record["kind"] == "falsification" and record["details"]["rule_id"] == proposal.proposal_id
        )
        first_item = run.entry_ids[0]
        second_item = run.entry_ids[1]
        first_batch_index = next(
            index for index, record in enumerate(records)
            if record["clock"] == "batch" and record["label"] == first_item
        )
        second_batch_index = next(
            index for index, record in enumerate(records)
            if record["clock"] == "batch" and record["label"] == second_item
        )
        self.assertLess(first_batch_index, falsification_index)
        self.assertLess(falsification_index, second_batch_index)
        falsification_record = records[falsification_index]
        self.assertTrue(falsification_record["details"]["preempted_batch"])
        self.assertEqual(falsification_record["details"]["event_status"], "completed")
        self.assertEqual(first.processed_issue_ids, (first_item, second_item))


if __name__ == "__main__":
    unittest.main()
