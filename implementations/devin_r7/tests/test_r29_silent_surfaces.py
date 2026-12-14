import unittest

from ruleintel.core import ResponseStatus
from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService, extract_numeric_slots, structural_relation_analysis


def role_for(proposal, abstract_role):
    if proposal.payload.get("role_binding_mode") == "structural_abstract":
        return abstract_role
    reverse = {abstract: legacy for legacy, abstract in proposal.payload.get("structural_legacy_role_aliases", {}).items()}
    return reverse.get(abstract_role, abstract_role)


def activate(train, operation, left=None, right=None):
    system, gate, clusters, proposals = prepare_induction_from_texts(train)
    assert len(clusters) == 1, [(cluster.get("structural_group_key"), len(cluster["events"])) for cluster in clusters]
    proposal = proposals[0]
    expected_left = role_for(proposal, left) if left is not None else None
    expected_right = role_for(proposal, right) if right is not None else None
    matches = [
        row for row in proposal.payload["hypothesis_space"]
        if row["operation"] == operation
        and row.get("scale") == 1
        and (expected_left is None or row.get("left") == expected_left)
        and (expected_right is None or row.get("right") == expected_right)
    ]
    assert len(matches) == 1, (operation, left, right, len(matches), proposal.payload.get("structural_group_key"))
    OracleSelectionService(gate).select(proposal.proposal_id, matches[0]["hypothesis_id"], "r29-silent-surface-oracle")
    return system, proposal


class R29SilentSurfaceCompressionTests(unittest.TestCase):
    def test_relative_multiple_form_is_structurally_recognized_and_learnable(self):
        text = "若洇澍的容积为12升，泮涔的容积为6升，求洇澍相对于泮涔的倍数"
        analysis = structural_relation_analysis(text, extract_numeric_slots(text))
        self.assertEqual(analysis["kind"], "cmpratio")
        self.assertEqual(analysis["evidence"]["ratio_surface_form"], "explicit_entity_relative_ratio")

        system, proposal = activate(
            [
                "若洇澍的容积为12升，泮涔的容积为6升，求洇澍相对于泮涔的倍数",
                "若榍燿的容积为18升，汞烨的容积为9升，求榍燿相对于汞烨的倍数",
            ],
            "divide",
            "u:quantity@cmp_ratio_numerator",
            "u:quantity@cmp_ratio_denominator",
        )
        response = system.ask("若樟燿的容积为24升，榀燿的容积为8升，求樟燿相对于榀燿的倍数")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 3)
        self.assertEqual(proposal.payload["structural_group_key"], "struct:cmpratio:units=compatible_dimension")

    def test_change_net_actual_sequence_form_is_in_hypothesis_space_and_fires(self):
        analysis = structural_relation_analysis(
            "柟燿的初始值取17度，之后增加了8度，之后减少了2度，接着增加了5度，再上升了4度，最终比最初高多少",
            None,
        )
        self.assertEqual(analysis["kind"], "change_sequence_net")
        system, proposal = activate(
            [
                "柟燿的初始值取17度，之后增加了8度，之后减少了2度，接着增加了5度，再上升了4度，最终比最初高多少",
                "桁淄初始为24度，接着升高了7度，随后减少了3度，再减少了1度，接着升高了5度，随后下降了2度，最终比最初高多少",
            ],
            "sequence_net",
        )
        response = system.ask("湘滇的初始值取16度，接着增加了12度，再下降了5度，再增加了4度，最终比最初高多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 11)
        self.assertEqual(proposal.payload["structural_group_key"], "struct:change_sequence_net:units=compatible_dimension")

    def test_change_final_last_value_surface_is_in_hypothesis_space_and_fires(self):
        analysis = structural_relation_analysis(
            "柟燿的初始值取39度，随后下降了3度，接着升高了8度，随后升高了4度，之后增加了3度，最后数值是多少",
            None,
        )
        self.assertEqual(analysis["kind"], "change_sequence_final_state")
        system, proposal = activate(
            [
                "柟燿的初始值取39度，随后下降了3度，接着升高了8度，随后升高了4度，之后增加了3度，最后数值是多少",
                "桁淄初始为36度，再减少了4度，再上升了7度，随后又一次增加了7度，之后下降了3度，最后数值是多少",
            ],
            "sequence_final_state",
        )
        response = system.ask("湘滇的初始值取27度，接着上升了2度，随后又一次降低了1度，再下降了2度，随后升高了1度，接着增加了5度，最后数值是多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 32)
        self.assertEqual(proposal.payload["structural_group_key"], "struct:change_sequence_final_state:units=compatible_dimension")


if __name__ == "__main__":
    unittest.main()
