import unittest
from ruleintel.hypothesis_induction import extract_numeric_slots, target_key
from ruleintel.premise_truth import PremiseTruthReporter

class R15BatchValidationTests(unittest.TestCase):
    def test_part_whole_violation_and_clean_controls(self):
        reporter=PremiseTruthReporter()
        self.assertEqual([r.report_type for r in reporter.inspect('全班29人，其中男生43人，男生占多少')],['part_whole_contradiction'])
        self.assertEqual(reporter.inspect('全班43人，其中男生29人，男生占多少'),[])
        self.assertEqual(reporter.inspect('全班29人，其中男生29人，男生占多少'),[])

    def test_change_direction_violation_and_clean_controls(self):
        reporter=PremiseTruthReporter()
        self.assertEqual([r.report_type for r in reporter.inspect('产量从500增加到300')],['change_direction_contradiction'])
        self.assertEqual([r.report_type for r in reporter.inspect('产量从300减少到500')],['change_direction_contradiction'])
        self.assertEqual(reporter.inspect('产量从300增加到500'),[])
        self.assertEqual(reporter.inspect('产量从500减少到300'),[])

    def test_default_registry_is_framework_not_single_patch(self):
        self.assertEqual([d.detector_id for d in PremiseTruthReporter().detectors],['comparison_order.v1','part_whole.v1','change_direction.v1'])

    def test_same_unit_distractor_has_distinct_semantic_roles(self):
        roles=[s.role for s in extract_numeric_slots('甲原身高150厘米，现身高165厘米，乙150厘米，甲比乙高多少')]
        self.assertIn('u:厘米@甲原身高',roles); self.assertIn('u:厘米@现身高',roles); self.assertIn('u:厘米@乙',roles)

    def test_surface_variants_have_same_slot_signature_in_supported_subset(self):
        base='甲165厘米，乙150厘米，甲比乙高多少'
        variants=['甲165厘米,乙150厘米,甲比乙高多少?','甲比乙高多少？甲165厘米，乙150厘米。','已知甲的身高是165厘米，乙的身高是150厘米，甲比乙高多少？']
        def sig(text):
            slots=extract_numeric_slots(text)
            return target_key(text,slots),[(s.value,s.unit,s.role) for s in slots]
        for text in variants:
            self.assertEqual(sig(text),sig(base),text)

    def test_compact_numeric_sequence_boundary_is_visible_not_silent(self):
        roles=[s.role for s in extract_numeric_slots('甲比乙高多少，甲165厘米乙150厘米')]
        self.assertEqual(roles,['u:厘米#1','u:厘米#2'])

if __name__=='__main__': unittest.main()
