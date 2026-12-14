import unittest

from ruleintel.core import Response, ResponseStatus
from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService
from ruleintel.system import RuleIntelligenceSystem
from ruleintel.tree import DelegationTree, ExpertNode


def answered_if(marker):
    def handler(text, context):
        if marker in text:
            return Response(ResponseStatus.ANSWERED, text="hit", payload={"result": 1})
        return Response(ResponseStatus.NOT_APPLICABLE, reason="foreign branch input")
    return handler


def activate_difference(train):
    system, gate, clusters, proposals = prepare_induction_from_texts(train)
    assert len(clusters) == 1
    proposal = proposals[0]
    row = next(item for item in proposal.payload["hypothesis_space"] if item["operation"] == "absdiff" and item.get("scale") == 1)
    OracleSelectionService(gate).select(proposal.proposal_id, row["hypothesis_id"], "r29-tree-test-oracle")
    return system, gate, proposal


class R29TreePrimitiveTests(unittest.TestCase):
    def test_three_way_redirection_accounting_is_machine_distinct(self):
        root = ExpertNode("root")
        first = root.add(ExpertNode("alpha", lambda text, context: Response(ResponseStatus.NOT_APPLICABLE, reason="wrong branch")))
        second = root.add(ExpertNode("beta", lambda text, context: Response(ResponseStatus.NEED_INPUT, text="need", missing=["x"], reason="missing slot")))
        tree = DelegationTree(root, redirect_budget=3)
        result = tree.route("input", {})
        accounting = result.accounting.as_dict()
        self.assertEqual(result.response.status, ResponseStatus.NEED_INPUT)
        self.assertEqual(accounting["misdispatch_not_applicable"], 1)
        self.assertEqual(accounting["missing_slot_need_input"], 1)
        self.assertEqual(accounting["missing_evidence_no_evidence"], 0)
        self.assertEqual(accounting["three_way_split"], {"misdispatch": 1, "need_input": 1, "no_evidence": 0})
        self.assertEqual(accounting["redirections"], 1)
        self.assertEqual(result.response.payload["delegation_path"], "root/beta")

        no_evidence_root = ExpertNode("root")
        no_evidence_root.add(ExpertNode("alpha", lambda text, context: Response(ResponseStatus.NOT_APPLICABLE, reason="wrong branch")))
        no_evidence_root.add(ExpertNode("gamma", lambda text, context: Response(ResponseStatus.NO_EVIDENCE, text="no evidence", reason="no evidence")))
        no_evidence_result = DelegationTree(no_evidence_root, redirect_budget=3).route("input", {})
        no_evidence_accounting = no_evidence_result.accounting.as_dict()
        self.assertEqual(no_evidence_accounting["missing_slot_need_input"], 0)
        self.assertEqual(no_evidence_accounting["missing_evidence_no_evidence"], 1)
        self.assertEqual(no_evidence_accounting["misdispatch_not_applicable"], 1)

    def test_route_isolation_and_terminal_path_do_not_cross_branches(self):
        root = ExpertNode("root")
        alpha = root.add(ExpertNode("alpha", answered_if("alpha")))
        root.add(ExpertNode("beta", answered_if("beta")))
        tree = DelegationTree(root, redirect_budget=3)
        result = tree.route("foreign beta-looking input", {}, start_path=alpha.address)
        self.assertNotEqual(result.response.status, ResponseStatus.ANSWERED)
        self.assertEqual(result.response.payload["delegation_path"], "root/alpha")
        self.assertFalse(any(path.startswith("root/beta") for path in result.visited))

    def test_degenerate_chain_audit_is_honest_self_identification(self):
        root = ExpertNode("root")
        branch = root.add(ExpertNode("generated_quantitative"))
        family = branch.add(ExpertNode("family"))
        family.add(ExpertNode("rule", lambda text, context: Response(ResponseStatus.ANSWERED, text="x")))
        audit = DelegationTree(root).degenerate_chain_audit()
        self.assertTrue(audit["self_reported"])
        self.assertGreaterEqual(audit["degenerate_chain_count"], 1)
        self.assertTrue(any(row["terminal_path"] == "root/generated_quantitative/family/rule" for row in audit["chains"]))


class R29GeneratedRuleTreeIntegrationTests(unittest.TestCase):
    def test_generated_rule_ownership_path_oracle_address_shadow_fields_and_binding(self):
        train = [
            "玄杆8米，仑杆5米，两者相差多少米",
            "珂绳7米，珀绳4米，二者相差多少米",
        ]
        system, gate, proposal = activate_difference(train)
        self.assertTrue(proposal.payload["tree_attachment_address"].startswith("root/generated_quantitative/"))
        self.assertEqual(proposal.payload["tree_attachment_parent"], proposal.payload["tree_attachment_address"].rsplit("/", 1)[0])
        self.assertTrue(proposal.payload["shadow_attachment_witnesses"])
        for witness in proposal.payload["shadow_attachment_witnesses"]:
            self.assertTrue(witness["path"])
            self.assertIn("parent_node", witness)
            self.assertTrue(witness["unclaimed_reason"])
        for event in system.control_plane.shadow.events:
            if event.text in train:
                self.assertTrue(event.parent_node)
                self.assertTrue(event.unclaimed_reason)
                self.assertTrue(event.attachment_address.startswith("root/generated_quantitative/"))

        registration = system.control_plane.generated_rule_registry[proposal.proposal_id]
        response = system.ask("珑杆11米，璨杆6米，两者相差多少米")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 5)
        self.assertTrue(response.payload["delegation_path"].startswith(registration["tree_branch_address"] + "/"))
        self.assertTrue(response.payload["delegation_path"].startswith(registration["owning_branch_address"] + "/"))
        self.assertEqual((response.payload.get("approval_causal_chain") or {}).get("tree_attachment_address"), proposal.payload["tree_attachment_address"])
        accounting = response.payload["route_accounting"]
        self.assertIn("three_way_split", accounting)
        self.assertEqual(accounting["terminal_path"], response.payload["delegation_path"])

        for name, binding in response.evidence.bindings.items():
            if name == "result":
                continue
            self.assertEqual(binding.provenance.kind, "input", name)
            self.assertIsNotNone(binding.provenance.span)
        # Exact slice verification is done against the original input, not response text.
        for binding in response.evidence.bindings.values():
            if binding.provenance.kind == "input" and binding.provenance.span is not None:
                span = binding.provenance.span
                self.assertEqual("珑杆11米，璨杆6米，两者相差多少米"[span.start:span.end], span.text)

        foreign = system.control_plane.detailed.match(registration["domain"], "完全没有该规则所需数量结构的异支输入", {})
        self.assertNotEqual(foreign.status, ResponseStatus.ANSWERED)
        self.assertEqual(foreign.payload.get("delegation_path"), registration["tree_branch_address"])
        self.assertEqual((foreign.payload.get("route_accounting") or {}).get("redirections"), 0)

        tree_report = response.payload["delegation_tree_self_report"]
        self.assertTrue(tree_report["self_reported"])
        self.assertIn("degenerate_chain_count", tree_report)

    def test_every_control_plane_answer_carries_delegation_path(self):
        system = RuleIntelligenceSystem()
        response = system.ask("1+1=?")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertTrue(response.payload.get("delegation_path"))
        self.assertIn("delegation", response.payload)
        self.assertIn("route_accounting", response.payload)


if __name__ == "__main__":
    unittest.main()
