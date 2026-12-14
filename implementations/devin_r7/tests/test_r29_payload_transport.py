import importlib.util
from pathlib import Path
import unittest

from ruleintel.core import Response, ResponseStatus
from ruleintel.output_protocol import enforce_output_transport_contract


def load_r24_harness():
    path = Path("examples/r24_holdout_5000_cold_test.py").resolve()
    spec = importlib.util.spec_from_file_location("r24_holdout_harness", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class R29PayloadTransportTests(unittest.TestCase):
    def test_nonanswer_direct_memory_chain_is_evidence_not_top_level_answer_value(self):
        harness = load_r24_harness()
        chain = [{"fact_id": "f1", "value": 42, "unit": "米", "source_turn": 1}]
        response = Response(
            ResponseStatus.NO_EVIDENCE,
            text="无法回答",
            reason="unanswered boundary",
            payload={"reference_resolution_chain": chain, "fabricated_value": False},
        )
        response = enforce_output_transport_contract(response)
        row = harness.response_row(response)
        self.assertEqual(response.payload.get("reference_resolution_chain_transport"), "evidence_only_not_final_answer")
        self.assertIsNone(row["answer_value"])
        self.assertIsNone(row["answer_unit"])
        self.assertEqual(row["answer_value_source"], "direct_memory_recall_chain_evidence_only_nonanswer_transport")

    def test_answered_memory_recall_may_expose_answer_value_but_nonanswer_never_does(self):
        harness = load_r24_harness()
        chain = [{"fact_id": "f1", "value": 42, "unit": "米", "source_turn": 1}]
        answered = Response(ResponseStatus.ANSWERED, text="42米", payload={"reference_resolution_chain": chain})
        answered_row = harness.response_row(answered)
        self.assertEqual(answered_row["answer_value"], 42)

        leaked = Response(
            ResponseStatus.NOT_APPLICABLE,
            text="边界拒答",
            reason="unanswered_boundary",
            payload={"result": 42, "answer_value": 42, "reference_resolution_chain": chain},
        )
        enforced = enforce_output_transport_contract(leaked)
        row = harness.response_row(enforced)
        self.assertIsNone(row["answer_value"])
        self.assertNotIn("result", enforced.payload)
        self.assertNotIn("answer_value", enforced.payload)
        failure = (enforced.payload.get("output_protocol") or {}).get("latent_capability_surfacing_failure") or {}
        self.assertTrue(failure.get("detected"))
        self.assertIn("result", failure.get("removed_result_keys", []))


if __name__ == "__main__":
    unittest.main()
