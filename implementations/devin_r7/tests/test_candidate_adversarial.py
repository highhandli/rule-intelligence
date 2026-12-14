import unittest

from ruleintel.control_plane import ControlPlane
from ruleintel.core import ResponseStatus
from ruleintel.generator import (
    CandidateGenerator,
    GenerationRefusal,
    generated_rule_replay_runner,
    make_control_plane_generated_activator,
)
from ruleintel.learning import CrystallizationGate, GateError, LearningLoop, ReplayCase
from ruleintel.system import RuleIntelligenceSystem


class CandidateAdversarialTests(unittest.TestCase):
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

    def seed_cluster(self, system, loop, texts):
        for text in texts:
            response = system.ask(text)
            self.assertEqual(response.status, ResponseStatus.NOT_APPLICABLE)
        clusters = loop.shadow.mine_shadow(min_frequency=2)
        self.assertEqual(len(clusters), 1)
        return clusters[0]

    def test_trap_a_direction_is_recognized_as_division_not_multiplication(self):
        system, loop, gate, generator = self.make_system()
        cluster = self.seed_cluster(system, loop, ["路程100m时间5s求速度", "路程200m时间10s求速度"])
        proposal = generator.generate(cluster)
        self.assertNotIsInstance(proposal, GenerationRefusal)
        self.assertEqual(proposal.payload["rule_body"]["target"], "velocity")
        self.assertEqual(proposal.payload["rule_body"]["formula"], "distance/time")
        self.assertEqual([case.expected for case in proposal.positive_cases], [20, 20])
        gate.approve(proposal.proposal_id, "老张")
        response = system.ask("路程80m，时间4s，求速度")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 20)
        self.assertEqual(response.payload["unit"], "m/s")

    def test_trap_a_tampered_multiplication_direction_fails_replay_before_activation(self):
        system, loop, gate, generator = self.make_system()
        cluster = self.seed_cluster(system, loop, ["路程100m时间5s求速度", "路程200m时间10s求速度"])
        proposal = generator.generate(cluster)
        proposal.payload["rule_body"]["formula"] = "distance*time"
        proposal.positive_cases = [
            ReplayCase(case.input, "answered", (100 if "100m" in case.input else 200) * (5 if "5s" in case.input else 10), note="self-consistent wrong oracle")
            for case in proposal.positive_cases
        ]
        with self.assertRaises(GateError):
            gate.approve(proposal.proposal_id, "老王")
        self.assertFalse(proposal.active)
        self.assertIn(proposal.proposal_id, gate.rejections)
        response = system.ask("路程80m，时间4s，求速度")
        self.assertEqual(response.status, ResponseStatus.NOT_APPLICABLE)

    def test_trap_b_inconsistent_minute_unit_is_refused_before_generation(self):
        system, loop, gate, generator = self.make_system()
        cluster = self.seed_cluster(system, loop, ["速度10m/s时间5分钟求路程", "速度20m/s时间10分钟求路程"])
        refusal = generator.generate(cluster)
        self.assertIsInstance(refusal, GenerationRefusal)
        self.assertIn("单位不一致", refusal.reason)
        self.assertIn("未登记换算", refusal.reason)
        self.assertEqual(gate.pending, {})

    def test_trap_c_shape_words_without_numeric_values_are_refused(self):
        system, loop, gate, generator = self.make_system()
        cluster = self.seed_cluster(system, loop, ["速度前进，时间流逝，求人生意义", "速度前进 时间流逝 求人生意义"])
        refusal = generator.generate(cluster)
        self.assertIsInstance(refusal, GenerationRefusal)
        self.assertEqual(refusal.reason, "形状无计算结构")
        self.assertEqual(gate.pending, {})

    def test_human_approved_wrong_rule_still_carries_generated_audit_label(self):
        system, loop, gate, generator = self.make_system()
        cluster = self.seed_cluster(system, loop, ["路程100m时间5s求速度", "路程200m时间10s求速度"])
        proposal = generator.generate(cluster)
        proposal.payload["rule_body"]["formula"] = "2*distance/time"
        wrong_cases = []
        for case in proposal.positive_cases:
            distance = 100 if "100m" in case.input else 200
            seconds = 5 if "5s" in case.input else 10
            wrong_cases.append(ReplayCase(case.input, "answered", 2 * distance / seconds, note="intentionally wrong human-approved oracle"))
        proposal.positive_cases = wrong_cases
        gate.approve(proposal.proposal_id, "犯错的人")
        response = system.ask("路程80m，时间4s，求速度")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 40)
        self.assertNotEqual(response.payload["result"], 20)
        self.assertEqual(response.evidence.strength, "generated_not_signed")
        self.assertEqual(response.payload["origin_class"], "generated_not_signed")
        self.assertEqual(response.evidence.rule_id, proposal.proposal_id)


if __name__ == "__main__":
    unittest.main()
