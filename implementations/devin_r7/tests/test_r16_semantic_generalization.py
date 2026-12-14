import unittest
from pathlib import Path
from ruleintel.hypothesis_induction import extract_numeric_slots, find_change_endpoint_pattern
from ruleintel.premise_truth import ComparisonSemanticsExtractor, PremiseTruthReporter
from ruleintel.semantic_orientation import CompositionalPolarityResolver

class R16SemanticGeneralizationTests(unittest.TestCase):
    def test_reverse_comparison_composes_inverse_polarity(self):
        sem=ComparisonSemanticsExtractor().extract('甲140厘米，乙160厘米，乙比甲矮小多少')
        self.assertEqual(len(sem.comparative_assertions),1)
        a=sem.comparative_assertions[0]
        self.assertEqual((a.subject,a.object,a.asserted_order,a.scale_orientation),('乙','甲','subject_lt_object','inverse'))
        self.assertEqual([r.report_type for r in PremiseTruthReporter().inspect('甲140厘米，乙160厘米，乙比甲矮小多少')],['comparison_order_contradiction'])

    def test_compound_change_direction_is_not_whole_word_lookup(self):
        resolver=CompositionalPolarityResolver()
        self.assertEqual(resolver.change('攀升').orientation,'positive')
        self.assertEqual(resolver.change('回落').orientation,'inverse')
        self.assertEqual(resolver.change('反弹').orientation,'positive')
        self.assertNotIn('攀升',resolver.change_positive_morphemes)
        self.assertNotIn('回落',resolver.change_inverse_morphemes)

    def test_bare_change_endpoints_become_two_structural_slots(self):
        slots=extract_numeric_slots('库存从180攀升到300，攀升了多少')
        self.assertEqual([(s.value,s.role) for s in slots],[(180,'u:1@change_start'),(300,'u:1@change_end')])

    def test_explicit_unit_division_shape_is_not_changed_to_change_endpoints(self):
        slots=extract_numeric_slots('4组分200升，每组多少')
        self.assertEqual([(s.value,s.unit,s.role) for s in slots],[(4,'组','u:组'),(200,'升','u:升')])

    def test_partwhole_containment_and_ellipsis_with_overgeneralization_guard(self):
        reporter=PremiseTruthReporter()
        self.assertEqual([r.report_type for r in reporter.inspect('公司共120人，工程师200人，工程师在公司中占多少')],['part_whole_contradiction'])
        self.assertEqual([r.report_type for r in reporter.inspect('车间总共9台设备，故障机80台，故障机所占比例是多少')],['part_whole_contradiction'])
        self.assertEqual(reporter.inspect('公司共10人，工程师20人，工程师在会议上占了多少便宜'),[])

    def test_nonnumeric_change_like_trap_is_silent(self):
        self.assertEqual(PremiseTruthReporter().inspect('团队士气提升了很多'),[])

    def test_container_capacity_content_ratioform_is_partwhole_species(self):
        sem=ComparisonSemanticsExtractor().extract('容器的容量为8升，内容物为5升，内容物相当于容器的百分之几')
        self.assertEqual(len(sem.part_whole_assertions),1)
        assertion=sem.part_whole_assertions[0]
        self.assertEqual((assertion.part,assertion.whole),('内容物','容器'))
        self.assertEqual((assertion.part_value,assertion.whole_value),(5,8))
        self.assertIn('container_capacity_content_share_argument_structure',assertion.evidence)

    def test_part_before_whole_ratioform_binds_reverse_orientation_and_violation(self):
        extractor=ComparisonSemanticsExtractor();reporter=PremiseTruthReporter()
        positive=extractor.extract('原液5升，水箱共8升，原液相当于水箱的百分之几').part_whole_assertions[0]
        self.assertEqual((positive.part,positive.whole),('原液','水箱'))
        self.assertIn('part_before_whole',positive.evidence)
        violation_text='原液8升，水箱共5升，原液相当于水箱的百分之几'
        violation=extractor.extract(violation_text).part_whole_assertions[0]
        self.assertEqual((violation.part_value,violation.whole_value),(8,5))
        self.assertEqual([r.report_type for r in reporter.inspect(violation_text)],['part_whole_contradiction'])

    def test_capacity_content_entity_normalization_preserves_content_noun(self):
        extractor=ComparisonSemanticsExtractor()
        content=extractor.extract('容器容量8升，内容物5升，内容物在容器中占多少').part_whole_assertions[0]
        self.assertEqual(content.part,'内容物')
        box=extractor.extract('箱子可容纳8升，装入液体5升，液体在箱子中占多少').part_whole_assertions[0]
        self.assertEqual((box.part,box.whole),('液体','箱子'))

    def test_ratio_without_containment_or_binding_remains_pure_or_unresolved(self):
        extractor=ComparisonSemanticsExtractor()
        self.assertEqual(extractor.extract('甲箱8升，乙液5升，乙液相当于甲箱的百分之几').part_whole_assertions,())
        self.assertEqual(extractor.extract('水箱共8升，原液5升，液体在水箱中占多少').part_whole_assertions,())

    def test_anonymous_contained_part_binds_aggregate_whole_without_entity_name_reuse(self):
        extractor=ComparisonSemanticsExtractor();reporter=PremiseTruthReporter()
        positive=extractor.extract('玄库总量17升；内含一部分2升，求该部分占整体的几分之几').part_whole_assertions[0]
        self.assertEqual((positive.part,positive.whole),('部分','玄库'))
        self.assertEqual((positive.part_value,positive.whole_value),(2,17))
        self.assertIn('containment_predicate:whole_contains_part',positive.evidence)
        violation_text='玄库总量5升；内含一部分8升，求该部分占整体的几分之几'
        self.assertEqual([r.report_type for r in reporter.inspect(violation_text)],['part_whole_contradiction'])

    def test_task_example_surface_phrases_are_not_hardcoded(self):
        phrases=['乙比甲矮多少','占总数几分之几','提升到了','占了便宜','提升士气','几分之几','攀升到','回落至','矮小多少']
        hits=[]
        for path in Path('src/ruleintel').glob('*.py'):
            text=path.read_text(encoding='utf-8')
            hits += [(str(path),p) for p in phrases if p in text]
        self.assertEqual(hits,[])

if __name__=='__main__': unittest.main()
