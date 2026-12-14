import unittest

from ruleintel.control_plane import ControlPlane
from ruleintel.core import ResponseStatus
from ruleintel.generator import (
    CandidateGenerator,
    GenerationRefusal,
    generated_rule_replay_runner,
    make_control_plane_generated_activator,
)
from ruleintel.learning import CrystallizationGate, LearningLoop, ProposalOrigin
from ruleintel.system import RuleIntelligenceSystem


class CandidateGeneratorTests(unittest.TestCase):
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

    def test_physical_shape_cluster_generates_executable_proposal_then_answers_after_named_approval(self):
        system, loop, gate, generator = self.make_system()
        cluster = self.seed_cluster(system, loop, ["速度10m/s时间5s求路程", "速度20m/s时间3s求路程"])

        proposal = generator.generate(cluster)
        self.assertNotIsInstance(proposal, GenerationRefusal)
        self.assertIn(proposal.proposal_id, gate.pending)
        self.assertFalse(proposal.active)
        self.assertEqual(proposal.origin_class, ProposalOrigin.GENERATED_NOT_SIGNED)
        self.assertEqual(proposal.payload["rule_body"]["formula"], "velocity*time")
        self.assertEqual(len(proposal.positive_cases), 2)
        self.assertEqual([case.expected for case in proposal.positive_cases], [50, 60])
        self.assertEqual([witness.text for witness in proposal.negative_witnesses], ["速度10m/s时间5s求路程", "速度20m/s时间3s求路程"])
        self.assertTrue(all(witness.observed_status == "not_applicable" for witness in proposal.negative_witnesses))

        record = gate.approve(proposal.proposal_id, "老张")
        self.assertEqual(record.approver, "老张")
        response = system.ask("速度8m/s，时间6s，求路程")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 48)
        self.assertEqual(response.payload["unit"], "m")
        self.assertIn("48m", response.text)
        self.assertEqual(response.evidence.strength, "generated_not_signed")
        self.assertEqual(response.payload["origin_class"], "generated_not_signed")

    def test_unapproved_same_shape_still_falls_to_shadow_and_gate_is_not_short_circuited(self):
        system, loop, gate, generator = self.make_system()
        cluster = self.seed_cluster(system, loop, ["速度10m/s时间5s求路程", "速度20m/s时间3s求路程"])
        proposal = generator.generate(cluster)
        self.assertIn(proposal.proposal_id, gate.pending)
        shadow_before = len(loop.shadow.events)
        recognizers_before = len(system.control_plane.syntax.generated_recognizers)

        response = system.ask("速度8m/s，时间6s，求路程")
        self.assertEqual(response.status, ResponseStatus.NOT_APPLICABLE)
        self.assertEqual(len(loop.shadow.events), shadow_before + 1)
        self.assertEqual(loop.shadow.events[-1].text, "速度8m/s，时间6s，求路程")
        self.assertEqual(len(system.control_plane.syntax.generated_recognizers), recognizers_before)
        self.assertFalse(proposal.active)

    def test_music_negative_space_cluster_is_refused_as_noncomputational_shape(self):
        system, loop, gate, generator = self.make_system()
        cluster = self.seed_cluster(system, loop, ["播放音乐", "播放音乐"])
        refusal = generator.generate(cluster)
        self.assertIsInstance(refusal, GenerationRefusal)
        self.assertEqual(refusal.reason, "形状无计算结构")
        self.assertEqual(gate.pending, {})

    def test_generated_origin_is_type_separate_from_authored_unsigned_proposals(self):
        system, loop, gate, generator = self.make_system()
        cluster = self.seed_cluster(system, loop, ["速度10m/s时间5s求路程", "速度20m/s时间3s求路程"])
        proposal = generator.generate(cluster)
        self.assertEqual(proposal.origin_class, ProposalOrigin.GENERATED_NOT_SIGNED)
        self.assertNotEqual(proposal.origin_class, ProposalOrigin.AUTHORED_UNSIGNED)
        self.assertEqual(proposal.payload["origin_class"], "generated_not_signed")


if __name__ == "__main__":
    unittest.main()
