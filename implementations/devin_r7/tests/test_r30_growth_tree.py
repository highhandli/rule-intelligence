import unittest

from ruleintel.core import ResponseStatus
from ruleintel.hypothesis_induction import enumerate_hypotheses, evaluate_hypothesis, extract_numeric_slots, structural_relation_analysis
from ruleintel.system import RuleIntelligenceSystem
from tests.test_r29_delegation_tree import activate_difference


class R30GrowthTreeTests(unittest.TestCase):
    def test_oracle_witnesses_become_real_session_event_nodes(self):
        train = ["玄杆8米，仑杆5米，两者相差多少米", "珂绳7米，珀绳4米，二者相差多少米"]
        system, generator, proposal = activate_difference(train)
        response = system.ask(train[0])
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        path = response.payload["delegation_path"]
        self.assertIn("/evt001_", path)
        self.assertIn("8米", path)
        growth = response.payload["delegation_growth"]["growth"]
        self.assertEqual(growth["origin"], "oracle_selected_shadow_witness_event")
        self.assertIn("8米", growth["quantity_anchor_surfaces"])
        self.assertIn("玄杆", growth["adjacent_identity_cues"])

        endpoint_text = "栀灏初始为17度，随后变为20度，接着变为18度，最终比最初高多少"
        slots = extract_numeric_slots(endpoint_text)
        analysis = structural_relation_analysis(endpoint_text, slots)
        self.assertEqual(analysis["kind"], "change_sequence_net")
        self.assertEqual(analysis["evidence"]["sequence_encoding"], "endpoint_states")
        values = {role: slots[index].value for index, role in enumerate(analysis["roles"])}
        hypothesis = next(row for row in enumerate_hypotheses(analysis["roles"], "result", (endpoint_text,)) if row["operation"] == "sequence_net" and row["scale"] == 1)
        self.assertEqual(evaluate_hypothesis(hypothesis, values, analysis["evidence"]), 1)

    def test_identical_post_input_path_changes_after_runtime_growth(self):
        train = ["玄杆8米，仑杆5米，两者相差多少米", "珂绳7米，珀绳4米，二者相差多少米"]
        system, _generator, _proposal = activate_difference(train)
        novel = "珑杆11米，璨杆6米，两者相差多少米"
        first = system.ask(novel)
        second = system.ask(novel)
        self.assertEqual(first.status, ResponseStatus.ANSWERED)
        self.assertEqual(second.status, ResponseStatus.ANSWERED)
        self.assertIn("/unanchored_structural", first.payload["delegation_path"])
        self.assertIn("/runtime", second.payload["delegation_path"])
        self.assertNotEqual(first.payload["delegation_path"], second.payload["delegation_path"])
        growth = second.payload["delegation_growth"]["growth"]
        self.assertEqual(growth["origin"], "runtime_session_input_event")
        self.assertIn("11米", growth["quantity_anchor_surfaces"])

    def test_control_memory_and_need_input_rows_receive_real_path_accounting(self):
        system = RuleIntelligenceSystem()
        system.ask("玄杆8米")
        direct = system.ask("玄杆多少米")
        self.assertEqual(direct.status, ResponseStatus.ANSWERED)
        self.assertIn("root/control_plane_boundary/session_control/session_quantity_memory", direct.payload["delegation_path"])
        self.assertIn("玄杆_8米", direct.payload["delegation_path"])
        self.assertEqual((direct.payload.get("route_accounting") or {}).get("terminal_path"), direct.payload["delegation_path"])
        unresolved = system.ask("那根杆多少米")
        self.assertEqual(unresolved.status, ResponseStatus.NEED_INPUT)
        self.assertIn("root/control_plane_boundary/session_control/", unresolved.payload["delegation_path"])
        self.assertEqual((unresolved.payload.get("route_accounting") or {}).get("missing_slot_need_input"), 1)


if __name__ == "__main__":
    unittest.main()
