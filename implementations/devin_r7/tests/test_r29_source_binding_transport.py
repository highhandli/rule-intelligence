# -*- coding: utf-8 -*-
"""r29 source-binding transport tests.

The runtime may preprocess an input (strip a prefix or prepend explicit memory
assertions), but serialized evidence spans must always be verifiable against the
user-visible current input.  Memory-injected numbers must not masquerade as
current-input literals.
"""
import unittest

from ruleintel.core import Evidence, Provenance, Response, ResponseStatus, SlotBinding, Span
from ruleintel.system import RuleIntelligenceSystem


class R29SourceBindingTransportTests(unittest.TestCase):
    def test_prefix_preprocessing_spans_are_rebased_to_user_visible_input(self):
        original = "先查别的，珑异杆12米，珂异杆7米，两者相差多少米"
        prepared = "珑异杆12米，珂异杆7米，两者相差多少米"
        response = Response(
            ResponseStatus.ANSWERED,
            text="5米",
            evidence=Evidence(bindings={
                "left": SlotBinding("left", 12, "米", Provenance("input", span=Span(0, 3, 6, "12米"))),
                "result": SlotBinding("result", 5, "米", Provenance("derived", parents=("left",))),
            }),
        )
        RuleIntelligenceSystem._rebase_response_bindings_to_input(response, original, prepared, {})
        span = response.evidence.bindings["left"].provenance.span
        self.assertEqual(original[span.start:span.end], "12米")
        self.assertEqual(response.payload["source_binding_transport"]["coordinate_shift"], len("先查别的，"))

    def test_memory_injected_literal_is_inherited_and_reference_anchor_is_current_input(self):
        original = "珑异杆比珂异杆的7米相差多少米"
        assertion = "珑异杆12米"
        prepared = assertion + "。" + original
        response = Response(
            ResponseStatus.ANSWERED,
            text="5米",
            evidence=Evidence(bindings={
                "memory_operand": SlotBinding("memory_operand", 12, "米", Provenance("input", span=Span(0, 3, 6, "12米"))),
                "current_operand": SlotBinding("current_operand", 7, "米", Provenance("input", span=Span(0, len(assertion) + 1 + 9, len(assertion) + 1 + 11, "7米"))),
            }),
        )
        context = {
            "reference_injected_assertions": assertion,
            "quantity_reference_resolution": [{
                "fact_id": "qmf-test",
                "entity": "珑异杆",
                "entity_key": "珑异杆",
                "match_key": "珑异杆",
                "value": 12,
                "unit": "米",
            }],
        }
        RuleIntelligenceSystem._rebase_response_bindings_to_input(response, original, prepared, context)
        self.assertEqual(response.evidence.bindings["memory_operand"].provenance.kind, "inherited")
        current_span = response.evidence.bindings["current_operand"].provenance.span
        self.assertEqual(original[current_span.start:current_span.end], "7米")
        anchor = response.evidence.bindings["reference_anchor::qmf-test"]
        anchor_span = anchor.provenance.span
        self.assertEqual(anchor.provenance.kind, "input")
        self.assertEqual(original[anchor_span.start:anchor_span.end], "珑异杆")
        transport = response.payload["source_binding_transport"]
        self.assertEqual(transport["format"], "current_input_source_binding_transport.v1")
        self.assertEqual(transport["inherited_memory_bindings"], ["memory_operand"])
        self.assertEqual(transport["reference_anchor_bindings"], ["reference_anchor::qmf-test"])


if __name__ == "__main__":
    unittest.main()
