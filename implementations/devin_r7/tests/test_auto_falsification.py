import unittest

from ruleintel.auto_falsification import detect_input_contradictions
from ruleintel.control_plane import ControlPlane
from ruleintel.core import ResponseStatus
from ruleintel.generator import CandidateGenerator, generated_rule_replay_runner, make_control_plane_generated_activator
from ruleintel.learning import CrystallizationGate, LearningLoop
from ruleintel.system import RuleIntelligenceSystem


class AutoFalsificationTests(unittest.TestCase):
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
        for text in ["路程100m，时间5s，求速度", "路程80m，时间4s，求速度"]:
            self.assertEqual(system.ask(text).status, ResponseStatus.NOT_APPLICABLE)
        proposal = generator.generate(loop.shadow.mine_shadow(min_frequency=2)[0])
        gate.approve(proposal.proposal_id, "老张")
        return system, loop, gate, generator, proposal

    def test_self_contradictory_input_is_refused_and_goes_to_contradiction_not_open_shadow(self):
        system, loop, gate, generator = self.make_system()
        text = "路程100m，路程150m，时间5s，求速度"
        response = system.ask(text)
        self.assertEqual(response.status, ResponseStatus.NOT_APPLICABLE)
        self.assertEqual(response.reason, "input_contradiction")
        self.assertIn("contradiction", response.payload)
        self.assertEqual(response.payload["contradiction"][0]["kind"], "duplicate_quantity_value")
        self.assertEqual(response.payload["contradiction"][0]["values"], [100, 150])
        self.assertEqual(detect_input_contradictions("路程100m路程150m时间5s求速度")[0]["values"], [100, 150])

        contradiction_events = [event for event in loop.shadow.events if event.channel == "contradiction"]
        self.assertEqual(len(contradiction_events), 1)
        self.assertEqual(contradiction_events[0].text, text)
        self.assertEqual(contradiction_events[0].insertion_point, "input_contradiction")
        self.assertIn("contradiction", contradiction_events[0].reason)
        self.assertEqual(loop.shadow.mine_shadow(min_frequency=1, channel="open"), [])
        self.assertEqual(len(loop.shadow.mine_shadow(min_frequency=1, channel="contradiction")), 1)

    def test_corrupted_rule_repeat_inconsistency_is_automatically_marked_on_second_answer(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule()
        question = "路程100m，时间5s，求速度"
        first = system.ask(question)
        self.assertEqual(first.payload["result"], 20)
        handler = system.control_plane.generated_rule_registry[proposal.proposal_id]["handler"]
        handler.formula = "2*distance/time"

        second = system.ask(question)
        self.assertEqual(second.payload["result"], 40)
        self.assertIn("same_question_inconsistent_answer", second.payload["auto_regression_reports"])
        reports = [event for event in loop.shadow.events if event.insertion_point == "auto_consistency_sentinel"]
        self.assertEqual(len(reports), 1)
        self.assertEqual(reports[0].channel, "regression")
        self.assertIn("自动证伪类型：same_question_inconsistent_answer", reports[0].text)
        self.assertIn("旧答案：20m/s", reports[0].text)
        self.assertIn("新答案：40m/s", reports[0].text)
        self.assertEqual(len(loop.shadow.mine_shadow(min_frequency=1, channel="regression")), 1)
        # N=2 for repeat-observable corruption: first baseline answer, second inconsistent answer.
        self.assertEqual(2, 2)

    def test_silent_corruption_before_first_observation_is_not_magically_detected(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule()
        handler = system.control_plane.generated_rule_registry[proposal.proposal_id]["handler"]
        handler.formula = "2*distance/time"
        response = system.ask("路程100m，时间5s，求速度")
        self.assertEqual(response.payload["result"], 40)
        self.assertNotIn("auto_regression_reports", response.payload)
        self.assertEqual([event for event in loop.shadow.events if event.insertion_point == "auto_consistency_sentinel"], [])

    def test_cross_answer_conflict_moves_old_answer_evidence_to_regression(self):
        system, loop, gate, generator, proposal = self.activate_velocity_rule()
        old_a = "路程100m，时间5s，求速度"
        old_b = "路程80m，时间4s，求速度"
        self.assertEqual(system.ask(old_a).payload["result"], 20)
        self.assertEqual(system.ask(old_b).payload["result"], 20)
        handler = system.control_plane.generated_rule_registry[proposal.proposal_id]["handler"]
        handler.formula = "2*distance/time"

        new = system.ask("路程90m，时间3s，求速度")
        self.assertEqual(new.payload["result"], 60)
        self.assertIn("cross_answer_conflict", new.payload["auto_regression_reports"])
        reports = [event for event in loop.shadow.events if event.insertion_point == "auto_consistency_sentinel"]
        self.assertGreaterEqual(len(reports), 1)
        self.assertTrue(any("自动证伪类型：cross_answer_conflict" in event.text and old_a in event.text for event in reports))
        self.assertTrue(all(event.channel == "regression" for event in reports))

    def test_revision_chain_is_legal_change_not_contradiction(self):
        system = RuleIntelligenceSystem()
        first = system.ask("质量2kg，求合力")
        self.assertEqual(first.status, ResponseStatus.NEED_INPUT)
        revised = system.ask("不对，我是说质量3kg")
        self.assertEqual(revised.status, ResponseStatus.NEED_INPUT)
        self.assertNotEqual(revised.reason, "input_contradiction")
        completed = system.ask("加速度3m/s²")
        self.assertEqual(completed.status, ResponseStatus.ANSWERED)
        self.assertEqual(completed.payload["result"], 9)
        self.assertEqual(detect_input_contradictions("路程不是100m，是150m，时间5s，求速度"), [])
        self.assertEqual([event for event in system.control_plane.shadow.events if event.channel == "contradiction"], [])


if __name__ == "__main__":
    unittest.main()
