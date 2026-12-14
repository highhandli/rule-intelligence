import unittest
from dataclasses import FrozenInstanceError

from ruleintel.control_plane import ControlPlane
from ruleintel.core import OriginalDataset, ResponseStatus
from ruleintel.dsl import Rule, RuleEngine
from ruleintel.learning import CrystallizationGate, GateError, LearningLoop, Proposal, ReplayCase


class DslTests(unittest.TestCase):
    def test_placeholder_alternation_binding_and_lineage_span(self):
        engine = RuleEngine()
        engine.add_rule(Rule("temp", "(温度|气温)超过${threshold}度", answer_template="threshold={threshold}"))
        inv = engine.match("temp", "气温超过35度", turn=7)
        self.assertIsNotNone(inv)
        self.assertEqual(inv.bindings["threshold"].value, "35")
        self.assertEqual(inv.bindings["threshold"].provenance.span.turn, 7)
        self.assertEqual(inv.bindings["threshold"].provenance.span.text, "35")

    def test_composition_closure_child_result_parent_computes(self):
        engine = RuleEngine()
        engine.add_rule(Rule("count_marks", "${request}", script=[["return", ["count_marks", "$request", "|"]]]))
        engine.add_rule(
            Rule(
                "double_count",
                "double:${request};",
                script=[
                    ["call", "count_marks", "$request"],
                    ["set", "result", ["mul", "$child_result", 2]],
                    ["return", "$result"],
                ],
                answer_template="{result}",
            )
        )
        response = engine.respond("double_count", "double:a|b;")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(float(response.payload["result"]), 2.0)
        self.assertIn("call count_marks", "\n".join(response.evidence.steps))

    def test_unregistered_primitive_is_structurally_refused(self):
        engine = RuleEngine()
        with self.assertRaises(PermissionError):
            engine.add_rule(Rule("bad", "x", script=[["prim", "os_system", "x"]]))

    def test_runtime_cycle_has_budget_and_named_address(self):
        engine = RuleEngine(max_steps=5)
        engine.add_rule(Rule("a", "x", script=[["call", "b", "x"]], answer_template="a"), validate=False)
        engine.add_rule(Rule("b", "x", script=[["call", "a", "x"]], answer_template="b"), validate=False)
        with self.assertRaises(RuntimeError):
            engine.respond("a", "x")


class ControlPlaneTests(unittest.TestCase):
    def test_physics_pipeline_walks_paper_order(self):
        plane = ControlPlane.with_default_domains()
        result = plane.handle("一个物体的加速度是10m/s²，它的质量是2kg，问这个物体所受的合力")
        self.assertEqual(result.response.status, ResponseStatus.ANSWERED)
        self.assertEqual(result.response.payload["result"], 20)
        expected = ["1:data_input", "2:data_buffer", "3:fast_match", "6:manager_dispatch", "4:syntax_analysis", "8:simple_match", "5:detailed_match", "6:manager_policy", "7:data_output"]
        self.assertEqual(result.trace, expected)

    def test_original_dataset_is_immutable_and_upgrade_is_replacement(self):
        seed = OriginalDataset.create({"本能": "fail-closed"})
        with self.assertRaises(FrozenInstanceError):
            seed.name = "changed"  # type: ignore[misc]
        upgraded = seed.upgraded({"附属本能": "习惯"})
        self.assertEqual(seed.generation, 1)
        self.assertEqual(upgraded.generation, 2)
        self.assertEqual(upgraded.parent_fingerprint, seed.fingerprint())
        self.assertNotIn("附属本能", seed.as_dict())

    def test_input_admission_and_output_gate(self):
        plane = ControlPlane.with_default_domains()
        plane.manager.accepting_input = False
        denied = plane.handle("质量2kg，加速度3m/s²，求合力")
        self.assertEqual(denied.response.status, ResponseStatus.NO_EVIDENCE)
        self.assertIn("1:data_input", denied.trace)
        self.assertNotIn("5:detailed_match", denied.trace)

    def test_manager_has_no_direct_knowledge_write_privilege(self):
        plane = ControlPlane.with_default_domains()
        self.assertFalse(hasattr(plane.manager, "write_knowledge"))
        self.assertFalse(hasattr(plane.manager, "add_rule"))


class LearningTests(unittest.TestCase):
    def make_gate(self):
        activated = []

        def runner(proposal, case):
            fn = proposal.payload["fn"]
            return fn(case.input)

        def activate(proposal):
            activated.append(proposal.proposal_id)

        gate = CrystallizationGate(runner, activate)
        return gate, activated

    def test_shadow_mining_is_raw_material_not_proof(self):
        loop = LearningLoop(self.make_gate()[0])
        for text in ["帮我瞅瞅一棚湿度", "看下1号棚湿度多少", "一棚现在有多湿"]:
            loop.shadow.record_failure(type("F", (), {"subject": text, "insertion_point": "greenhouse", "path": ("root", "greenhouse"), "reason": "no match", "created_at": 0})())
        clusters = loop.shadow.mine_shadow(min_frequency=2)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0].frequency, 3)
        proposal = loop.propose_from_cluster(clusters[0], payload={"note": "possible humidity intent"})
        self.assertFalse(proposal.active)
        self.assertEqual(proposal.source, "mine_shadow")

    def test_proposal_inert_until_named_approval_and_activation_traced(self):
        gate, activated = self.make_gate()
        proposal = Proposal(
            "p1",
            "rule",
            {"fn": lambda x: ("answered", x * 2)},
            "hand",
            "root/math",
            positive_cases=[ReplayCase(3, "answered", 6)],
            negative_cases=[ReplayCase(0, "answered", 0)],
        )
        gate.submit(proposal)
        self.assertFalse(proposal.active)
        self.assertEqual(activated, [])
        with self.assertRaises(GateError):
            gate.approve("p1", "")
        record = gate.approve("p1", "老张")
        self.assertTrue(proposal.active)
        self.assertEqual(activated, ["p1"])
        self.assertEqual(record.approver, "老张")
        self.assertIn("positive", record.replay_summary)

    def test_approval_reruns_replay_and_catches_tampered_expectation(self):
        gate, activated = self.make_gate()
        case = ReplayCase(3, "answered", 6)
        proposal = Proposal("p2", "rule", {"fn": lambda x: ("answered", x * 2)}, "mine", "root", positive_cases=[case])
        gate.submit(proposal)
        proposal.positive_cases[0] = ReplayCase(3, "answered", 7, note="tampered")
        with self.assertRaises(GateError):
            gate.approve("p2", "老王")
        self.assertFalse(proposal.active)
        self.assertEqual(activated, [])
        self.assertIn("p2", gate.rejections)

    def test_wrong_activation_can_be_revoked_without_global_rewrite(self):
        gate, activated = self.make_gate()
        proposal = Proposal("wrong-boiling", "fact", {"fn": lambda x: ("answered", 90)}, "llm", "physics", positive_cases=[ReplayCase("水", "answered", 90)])
        gate.submit(proposal)
        gate.approve("wrong-boiling", "老王")
        self.assertTrue(proposal.active)
        receipt = gate.revoke(proposal, "审计员")
        self.assertFalse(proposal.active)
        self.assertTrue(receipt.changed)
        self.assertIn("wrong-boiling", receipt.object_identity)


if __name__ == "__main__":
    unittest.main()
