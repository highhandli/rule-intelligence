import unittest
from pathlib import Path
from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService, enumerate_hypotheses, extract_numeric_slots
from ruleintel.premise_truth import PremiseTruthReporter
from ruleintel.units import UnitConversionResolver, extract_text_conversions

def activate(text,operation,left,right):
    system,gate,clusters,proposals=prepare_induction_from_texts([text,text])
    proposal=proposals[0]
    matches=[h for h in proposal.payload['hypothesis_space'] if h['operation']==operation and h['left']==left and h['right']==right and h['scale']==1]
    OracleSelectionService(gate).select(proposal.proposal_id,matches[0]['hypothesis_id'],'test-oracle')
    return system.ask(text)

class R17CrossUnitTests(unittest.TestCase):
    def test_builtin_cross_unit_difference_has_conversion_provenance(self):
        r=activate('甲180厘米，乙1.7米，甲比乙高多少','subtract','u:厘米','u:米')
        self.assertEqual(r.payload['result'],0.1)
        self.assertEqual(r.payload['unit'],'米')
        rows=r.payload['unit_normalization']
        self.assertTrue(any(x['source']=='builtin_unit_library' and x['rate']==0.01 for x in rows))

    def test_text_conversion_overrides_builtin_and_discloses_conflict(self):
        r=activate('按本题换算，1米等于200厘米。甲220厘米，乙1米，甲比乙高多少','subtract','u:厘米','u:米')
        self.assertEqual(r.payload['result'],0.1)
        row=next(x for x in r.payload['unit_normalization'] if x['source']=='text_stated_conversion')
        self.assertTrue(row['conflicts_with_builtin'])
        self.assertEqual(len(r.payload['text_conversion_declarations']),1)
        self.assertEqual([(s.value,s.unit) for s in extract_numeric_slots('按本题换算，1米等于200厘米。甲180厘米，乙1米，甲比乙高多少')],[(180,'厘米'),(1,'米')])

    def test_incompatible_dimensions_do_not_get_additive_hypotheses(self):
        space=enumerate_hypotheses(('u:米','u:秒'),'target:x')
        self.assertFalse(any(h['operation'] in {'add','subtract','absdiff'} for h in space))
        self.assertEqual(len(space),20)

    def test_simultaneous_mass_units_do_not_share_collapsed_role(self):
        text='甲1吨，乙500千克，甲比乙重多少'
        slots=extract_numeric_slots(text)
        self.assertEqual([slot.role for slot in slots],['u:t','u:kg'])
        r=activate(text,'subtract','u:t','u:kg')
        self.assertEqual(r.status.value,'answered')
        self.assertEqual((r.payload['result'],r.payload['unit']),(500,'kg'))

    def test_cross_dimension_text_conversion_is_rejected_and_audited(self):
        text='按本题换算，1米等于100秒。甲路程1米，用时50秒，路程和用时一共多少'
        resolver=UnitConversionResolver(text)
        self.assertIsNone(resolver.step('米','秒'))
        audits=resolver.audit_rows()
        self.assertEqual(audits[0]['resolution_status'],'rejected_cross_dimension_builtin_units')
        slots=extract_numeric_slots(text)
        roles=tuple(slot.role for slot in slots)
        hyps=enumerate_hypotheses(roles,'target:一共',(text,))
        self.assertFalse(any(h['operation'] in {'add','subtract','absdiff'} for h in hyps))

    def test_conflicting_text_declarations_for_same_pair_are_rejected(self):
        text='按本题换算，1米等于100厘米；又声明1米等于200厘米。甲180厘米，乙1米，甲比乙高多少'
        resolver=UnitConversionResolver(text)
        self.assertIsNone(resolver.step('厘米','米'))
        audits=resolver.audit_rows()
        self.assertEqual(len(audits),2)
        self.assertTrue(all(row['resolution_status']=='rejected_conflicting_text_declarations' for row in audits))

    def test_cross_unit_comparison_premise_normalizes_order(self):
        reporter=PremiseTruthReporter()
        self.assertEqual(reporter.inspect('甲180厘米，乙1.7米，甲比乙高多少'),[])
        reports=reporter.inspect('甲500克，乙0.6千克，甲比乙重多少')
        self.assertEqual([x.report_type for x in reports],['comparison_order_contradiction'])
        self.assertEqual((reports[0].subject_value,reports[0].object_value,reports[0].unit),(0.5,0.6,'kg'))
        self.assertTrue(any(row['source']=='builtin_unit_library' and row['rate']==0.001 for row in reports[0].unit_normalization))

    def test_reverse_cross_unit_comparison_and_incompatible_silence(self):
        reporter=PremiseTruthReporter()
        self.assertEqual(reporter.inspect('甲1.9米，乙180厘米，乙比甲矮多少'),[])
        self.assertEqual(reporter.inspect('甲1米，乙2秒，甲比乙高多少'),[])

    def test_cross_unit_part_whole_and_change_detection(self):
        reporter=PremiseTruthReporter()
        self.assertEqual([x.report_type for x in reporter.inspect('水箱共1升，盐水2000毫升，盐水在水箱中占多少')],['part_whole_contradiction'])
        self.assertEqual(reporter.inspect('水箱共1升，盐水500毫升，盐水在水箱中占多少'),[])
        self.assertEqual([x.report_type for x in reporter.inspect('水位从1升增至500毫升，增加了多少')],['change_direction_contradiction'])

    def test_task_example_surface_phrases_not_hardcoded(self):
        phrases=['甲 180 厘米，乙 1.8 米','甲180厘米，乙1.8米','厘米/米','克/千克','毫升/升','秒/分']
        hits=[]
        for path in Path('src/ruleintel').glob('*.py'):
            text=path.read_text(encoding='utf-8')
            hits += [(path.name,p) for p in phrases if p in text]
        self.assertEqual(hits,[])

if __name__=='__main__': unittest.main()
