import unittest

from ruleintel.answerability import inspect_answerability
from ruleintel.core import Response, ResponseStatus
from ruleintel.output_protocol import enforce_output_transport_contract, inspect_output_protocol
from ruleintel.system import RuleIntelligenceSystem


class R28OutputTemporalTests(unittest.TestCase):
    def ask_sequence(self, rows):
        system = RuleIntelligenceSystem()
        return [system.ask(text) for text in rows]

    def test_cross_version_change_has_source_binding_and_direction(self):
        *_prefix, response = self.ask_sequence(["甲温30度", "甲温35度", "甲温增加了多少"])
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 5)
        semantics = response.payload["temporal_delta_semantics"]
        self.assertEqual(semantics["question_direction"], "increase")
        self.assertEqual(semantics["observed_direction"], "increase")
        self.assertTrue(semantics["source_binding_complete"])
        self.assertTrue(semantics["requested_step_present"])
        self.assertEqual(len(response.payload["reference_resolution_chain"]), 2)

    def test_opposite_direction_is_not_reported_as_requested_change(self):
        *_prefix, response = self.ask_sequence(["甲温35度", "甲温30度", "甲温增加了多少"])
        self.assertNotEqual(response.status, ResponseStatus.ANSWERED)
        self.assertIsNone(response.payload.get("result"))
        self.assertEqual(response.reason, "requested_change_direction_missing")
        semantics = response.payload["temporal_delta_semantics"]
        self.assertEqual(semantics["question_direction"], "increase")
        self.assertEqual(semantics["observed_direction"], "decrease")
        self.assertFalse(semantics["requested_step_present"])
        self.assertIn("没有可绑定的增加步骤", response.render())
        protocol = response.payload["output_protocol"]
        self.assertTrue(protocol["valid"])
        self.assertFalse(protocol["latent_final_answer_in_nonanswer"])
        self.assertNotIn("latent_capability_surfacing_failure", protocol)

    def test_positive_direction_is_not_reported_as_decrease(self):
        *_prefix, response = self.ask_sequence(["甲温30度", "甲温35度", "甲温减少了多少"])
        self.assertNotEqual(response.status, ResponseStatus.ANSWERED)
        self.assertIsNone(response.payload.get("result"))
        self.assertEqual(response.payload["temporal_delta_semantics"]["observed_direction"], "increase")
        self.assertIn("没有可绑定的减少步骤", response.render())

    def test_duplicate_static_measurements_do_not_create_temporal_series(self):
        system = RuleIntelligenceSystem()
        system.ask("甲温30度")
        system.ask("甲温30度")
        response = system.ask("甲温变化了多少")
        self.assertEqual(response.status, ResponseStatus.NEED_INPUT)
        self.assertIsNone(response.payload.get("result"))
        issues = response.payload["answerability"]["issues"]
        self.assertEqual(issues[0]["issue_type"], "static_measure_not_temporal_change")
        self.assertEqual(issues[0]["details"]["nodata_subtype"], "static_non_temporal")
        self.assertIn("没有所需的变化方向", response.render())

    def test_single_current_value_is_not_a_change(self):
        system = RuleIntelligenceSystem()
        system.ask("甲温30度")
        response = system.ask("甲温变化了多少")
        self.assertEqual(response.status, ResponseStatus.NEED_INPUT)
        self.assertIsNone(response.payload.get("result"))
        self.assertEqual(response.payload["answerability"]["issues"][0]["details"]["nodata_subtype"], "static_non_temporal")

    def test_trap_nodata_structural_subtypes_are_explicit(self):
        rows = {
            "no_data": inspect_answerability("甲管有多长？"),
            "static_non_temporal": inspect_answerability("甲温30度，甲温30度，温度变化了多少"),
            "incomparable": inspect_answerability("甲杆8米，乙物4千克，甲杆相对于乙物是多少倍"),
            "answerable_shape": inspect_answerability("甲温从30度上升到35度，变化多少"),
        }
        self.assertEqual(rows["no_data"][0].details["nodata_subtype"], "no_data")
        self.assertEqual(rows["static_non_temporal"][0].details["nodata_subtype"], "static_non_temporal")
        self.assertEqual(rows["incomparable"][0].details["nodata_subtype"], "incomparable")
        self.assertEqual(rows["answerable_shape"], [])
        for row in rows.values():
            families = [issue.family for issue in row]
            self.assertEqual(len(families), len(set(families)), "one probe row must not receive duplicate overlapping scan labels")
        self.assertNotIn("partwhole", {issue.family for issue in rows["no_data"] + rows["static_non_temporal"]})

    def test_output_transport_last_line_is_auditable_not_cosmetic(self):
        leaky = Response(ResponseStatus.NO_EVIDENCE, text="边界拒答", payload={"result": 42})
        enforced = enforce_output_transport_contract(leaky)
        self.assertIsNone(enforced.payload.get("result"))
        failure = enforced.payload["output_protocol"].get("latent_capability_surfacing_failure")
        self.assertTrue(failure and failure["detected"])
        self.assertIn("浮出水面失败", enforced.render())

    def test_normal_nonanswer_payload_species_have_no_final_answer(self):
        system = RuleIntelligenceSystem()
        rows = [
            system.ask("甲管有多长？"),
            system.ask("甲杆8米，乙物4千克，甲杆相对于乙物是多少倍"),
            system.ask("12个苹果和3升水一共多少"),
        ]
        for response in rows:
            inspection = inspect_output_protocol(response)
            self.assertTrue(inspection["valid"], inspection)
            self.assertFalse(inspection["latent_final_answer_in_nonanswer"])
            self.assertEqual(inspection["final_result_keys_present"], [])
            self.assertTrue(response.render().strip())


if __name__ == "__main__":
    unittest.main()
