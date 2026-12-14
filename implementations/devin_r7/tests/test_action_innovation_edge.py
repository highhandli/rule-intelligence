import unittest

from ruleintel.action import Condition, Effect, ExecutionResult, Executor, Planner, StepRule, Verification
from ruleintel.core import FailureRecord
from ruleintel.edge import EdgeNode, ObservationCenter, RulePack
from ruleintel.innovation import MutationEngine, Objective, Part, PlanCandidate, Requirement, SpecNet, VertexAdjudicator
from ruleintel.learning import Proposal


class ActionTests(unittest.TestCase):
    def make_install_rules(self):
        dependency = StepRule(
            "install-dependency",
            preconditions=[Condition("network", "eq", True)],
            effects=[Effect("dependency", True)],
            verifications=[Verification("dependency", True)],
        )
        app = StepRule(
            "install-app",
            preconditions=[Condition("dependency", "eq", True)],
            effects=[Effect("app", True)],
            verifications=[Verification("app", True)],
        )
        return [app, dependency]  # intentionally unordered storage

    def test_order_is_derived_from_precondition_effect_graph(self):
        rules = self.make_install_rules()
        planner = Planner(rules)
        state = {"network": True}
        plan = planner.plan(state, [Condition("app", "eq", True)])
        self.assertEqual([s.rule_id for s in plan], ["install-dependency", "install-app"])
        result = Executor(planner).execute_plan(state, plan)
        self.assertTrue(result.ok)
        self.assertTrue(state["app"])
        self.assertEqual(len(result.receipts), 2)

    def test_acceptance_failure_rolls_back_effect_and_names_step(self):
        bad = StepRule(
            "bad-install",
            effects=[Effect("app", True)],
            verifications=[Verification("app", False)],
        )
        planner = Planner([bad])
        state = {}
        result = Executor(planner).execute_plan(state, [bad])
        self.assertFalse(result.ok)
        self.assertNotIn("app", state)
        self.assertEqual(result.failures[0].stage, "acceptance")
        self.assertEqual(result.failures[0].step_id, "bad-install")

    def test_execution_time_recheck_blocks_stale_admission(self):
        step = StepRule(
            "use-disk",
            preconditions=[Condition("disk_free_gb", "ge", 10)],
            effects=[Effect("installed", True)],
        )
        planner = Planner([step])
        state = {"disk_free_gb": 3}
        result = Executor(planner).execute_plan(state, [step])
        self.assertFalse(result.ok)
        self.assertEqual(result.failures[0].stage, "execution")
        self.assertIn("disk_free_gb", result.failures[0].failed_conditions[0])

    def test_specialist_variant_preferred_then_general_fallback(self):
        specialist = StepRule("specialist-cap", preconditions=[Condition("craftsman_present", "eq", True)], effects=[Effect("roofed", True)], specialist=True)
        general = StepRule("general-cap", effects=[Effect("roofed", True)], specialist=False)
        planner = Planner([general, specialist])
        candidates = planner.candidates_for("roofed", True)
        self.assertEqual(candidates[0].rule_id, "specialist-cap")
        state = {"craftsman_present": False}
        result = Executor(planner).execute_with_fallback(state, [[specialist], [general]])
        self.assertTrue(result.ok)
        self.assertEqual(result.executed, ["general-cap"])
        self.assertEqual(result.failures[0].step_id, "specialist-cap")

    def test_simulation_reports_discrete_gap_without_mutating_world(self):
        step = StepRule("drive", preconditions=[Condition("gear_ratio", "exists")], effects=[Effect("moving", True)])
        planner = Planner([step])
        state = {"battery": True}
        result = Executor(planner).simulate(state, [step])
        self.assertFalse(result.ok)
        self.assertIn("gear_ratio", result.failures[0].failed_conditions[0])
        self.assertNotIn("moving", state)

    def test_legal_orderings_are_topological_not_scripted(self):
        a = StepRule("a", effects=[Effect("a", True)])
        b = StepRule("b", preconditions=[Condition("a", "eq", True)], effects=[Effect("b", True)])
        c = StepRule("c", effects=[Effect("c", True)])
        orderings = Planner([a, b, c]).legal_orderings([c, b, a])
        self.assertTrue(orderings)
        self.assertTrue(all(o.index(a) < o.index(b) for o in orderings))


class InnovationTests(unittest.TestCase):
    def test_spec_net_exact_slots_mismatch_list_and_negative_space(self):
        good = Part("part-x", {"thread": "M8", "voltage": 12, "current": 30}, origin="brand-a")
        too_much = Part("part-y", {"thread": "M8", "voltage": 12, "current": 40}, origin="brand-b")
        banned = Part(
            "part-z",
            {"thread": "M8", "voltage": 12, "current": 30, "brand": "C", "year": 2021},
            negative_space=(Condition("brand", "eq", "C"),),
        )
        matches = SpecNet([good, too_much, banned]).match([
            Requirement("thread", "eq", "M8"),
            Requirement("voltage", "eq", 12),
            Requirement("current", "le", 30),
        ])
        self.assertTrue(matches[0].compatible)
        self.assertFalse(matches[1].compatible)
        self.assertIn("差值10", matches[1].mismatches[0])
        self.assertFalse(matches[2].compatible)
        self.assertIn("brand", matches[2].banned_by[0])

    def test_vertex_adjudication_returns_complete_plans_not_secret_scores(self):
        cheap = PlanCandidate("cheap", {"price": 18, "safety": 2, "emission": 6})
        safe = PlanCandidate("safe", {"price": 22, "safety": 8, "emission": 6})
        green = PlanCandidate("green", {"price": 20, "safety": 5, "emission": 9})
        illegal = PlanCandidate("illegal", {"price": 10, "safety": 1, "emission": 3})
        out = VertexAdjudicator().adjudicate(
            [cheap, safe, green, illegal],
            [Condition("emission", "ge", 6)],
            [Objective("最便宜", "price", True), Objective("最安全", "safety", False), Objective("最环保", "emission", False)],
        )
        self.assertIn("illegal", out["rejected"])
        self.assertEqual([v.plan.plan_id for v in out["vertices"]], ["cheap", "safe", "green"])
        self.assertEqual(out["judgment"], "user")
        self.assertTrue(any("舍弃" in t for v in out["vertices"] for t in v.tradeoffs))

    def test_mutation_budget_and_proposals_are_inert(self):
        engine = MutationEngine(verification_strength=1)
        failures = [FailureRecord("x", ("root",), "root", "missing gear", dead_edge="gear_ratio")]

        def mutator(failure, i):
            return Proposal(f"m{i}", "rule", {"failure": failure.reason}, "directed-mutation", failure.insertion_point)

        proposals = engine.directed_mutate(failures, mutator)
        self.assertEqual(len(proposals), 2)  # dead-edge neighborhood doubles density
        self.assertTrue(all(not p.active for p in proposals))
        self.assertEqual(engine.spent, 2)
        self.assertLessEqual(engine.spent, engine.mutation_budget)


class EdgeTests(unittest.TestCase):
    def test_o1_observation_and_signed_pack_roundtrip(self):
        secret = b"test-secret"
        edge = EdgeNode("mcu-1", secret)
        snap = edge.observe("temperature", 20.0)
        snap = edge.observe("temperature", 22.0)
        self.assertEqual(snap["count"], 2)
        self.assertEqual(snap["mean"], 21.0)
        center = ObservationCenter(secret)
        center.receive("mcu-1", "temperature", snap)
        pack = center.issue_pack("mcu-1", "v1", [{"rule_id": "r1"}])
        self.assertTrue(edge.load_pack(pack))
        self.assertEqual(edge.execute_rulepack()[0]["rule_id"], "r1")

    def test_wrong_target_or_bad_signature_never_executes(self):
        secret = b"test-secret"
        edge = EdgeNode("mcu-1", secret)
        wrong_target = RulePack.issue("mcu-2", "v1", [], secret)
        self.assertFalse(edge.load_pack(wrong_target))
        bad = RulePack.issue("mcu-1", "v1", [], b"other-secret")
        self.assertFalse(edge.load_pack(bad))
        self.assertEqual(edge.execute_rulepack(), [])
        self.assertEqual(len(edge.rejected_packs), 2)

    def test_edge_cannot_activate_proposal_on_its_own_authority(self):
        edge = EdgeNode("mcu-1", b"s")
        proposal = Proposal("p", "rule", {}, "shadow", "edge")
        proposal.active = True
        self.assertFalse(edge.activate_proposal(proposal))


if __name__ == "__main__":
    unittest.main()
