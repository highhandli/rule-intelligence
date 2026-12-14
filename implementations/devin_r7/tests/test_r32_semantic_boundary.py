import json
import subprocess
import sys
import unittest
from pathlib import Path

from ruleintel.core import ResponseStatus
from ruleintel.hypothesis_induction import extract_numeric_slots, structural_relation_analysis, _structural_relation_analysis_cached, _find_change_endpoint_pattern_cached
from ruleintel.units import extract_text_conversions
from ruleintel.premise_truth import PremiseTruthReporter
from ruleintel.system import RuleIntelligenceSystem
from tests.test_r26_premise_gate import activate


class R32SemanticBoundaryTests(unittest.TestCase):
    def test_nominal_direction_question_and_upper_motion_morpheme_are_premise_visible(self):
        text = "楫澍从12度上行到17度；请问楫澍的下降量"
        reports = PremiseTruthReporter().inspect(text)
        self.assertEqual([row.report_type for row in reports], ["change_direction_contradiction"])
        self.assertEqual(reports[0].asserted_order, "decrease")
        self.assertEqual(reports[0].observed_order, "increase")

    def test_endpoint_comparison_final_initial_is_change_net_structure(self):
        texts = [
            "桫焐起初为26度，再上升了8度，随后降低了3度，接着上升了1度，终值比起始值高出多少",
            "氤澍起初为2度，随后上升了1度，随后升高了6度，之后降低了4度，末尾数值比开头高多少",
        ]
        for text in texts:
            analysis = structural_relation_analysis(text, extract_numeric_slots(text))
            self.assertEqual(analysis["kind"], "change_sequence_net")
            self.assertEqual(analysis["evidence"]["question_mode"], "net")

    def test_change_net_oracle_activation_generalizes_to_endpoint_comparison_surface(self):
        train = [
            "桫焐起初为26度，再上升了8度，随后降低了3度，接着上升了1度，终值比起始值高出多少",
            "椋淄起初为37度，之后减少了1度，再上升了6度，接着下降了2度，终值比起始值高出多少",
        ]
        system, proposal = activate(train, "sequence_net")
        response = system.ask("氤澍起初为2度，随后上升了1度，随后升高了6度，之后降低了4度，末尾数值比开头高多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 3)
        self.assertEqual(response.payload["approval_causal_chain"]["proposal_id"], proposal.proposal_id)

    def test_directional_dead_edge_created_then_preempts_later_numeric_route(self):
        train = [
            "玄温从10度升高到13度，变化多少",
            "珀温从20度升高到26度，变化多少",
        ]
        system, _proposal = activate(train, "subtract", "u:quantity@change_end", "u:quantity@change_start")
        first = system.ask("珞温从35度增加到30度，增加了多少")
        self.assertEqual(first.payload["premise_gate"]["action"], "corrected_answer")
        digest = first.payload.get("boundary_dead_edge_digest")
        self.assertTrue(digest, first.payload)

        second = system.ask("玟温从40度上行到33度，上升量是多少")
        self.assertNotEqual(second.status, ResponseStatus.ANSWERED)
        self.assertIsNone(second.payload.get("result"))
        self.assertEqual(second.reason, "boundary_dead_edge_refusal")
        self.assertIn("deadedge_" + digest["signature"][:8], second.payload["delegation_path"])
        events = second.payload.get("boundary_gate_events") or []
        self.assertTrue(any(row.get("event_type") == "boundary_dead_edge_route" and row.get("routing_effect_recorded") for row in events), events)
        self.assertGreaterEqual(system.control_plane.growth_registry.audit()["creation_before_use_event_count"], 1)

    def test_oracle_seed_directional_witness_installs_dead_edge_before_post(self):
        train = [
            "玄温从10度升高到13度，变化多少",
            "珀温从20度升高到26度，变化多少",
            "珞温从35度增加到30度，增加了多少",
            "玟温从40度上行到33度，上升量是多少",
        ]
        system, proposal = activate(train, "subtract", "u:quantity@change_end", "u:quantity@change_start")
        scan = proposal.payload.get("seed_directional_boundary_scan") or {}
        self.assertEqual(scan.get("directional_conflict_witness_count"), 2)
        self.assertTrue(scan.get("dead_edge_signatures"))

        violation = system.ask("琦温从50度升至43度，升高了多少")
        self.assertNotEqual(violation.status, ResponseStatus.ANSWERED)
        self.assertIsNone(violation.payload.get("result"))
        self.assertEqual(violation.reason, "boundary_dead_edge_refusal")
        self.assertIn("deadedge_" + scan["dead_edge_signatures"][0][:8], violation.payload["delegation_path"])

        legal = system.ask("璁温从30度升高到36度，升高了多少")
        self.assertEqual(legal.status, ResponseStatus.ANSWERED)
        self.assertEqual(legal.payload["result"], 6)

    def test_nominal_memory_change_without_second_endpoint_is_no_data_boundary(self):
        system = RuleIntelligenceSystem()
        system.ask("甲温30度")
        response = system.ask("请问甲温的上升量")
        self.assertEqual(response.status, ResponseStatus.NEED_INPUT)
        self.assertIsNone(response.payload.get("result"))
        self.assertEqual(response.reason, "memory_change_step_missing")
        self.assertEqual(response.payload["answerability"]["issues"][0]["family"], "trap_nodata")

    def test_nominal_memory_change_with_two_committed_states_remains_legal(self):
        system = RuleIntelligenceSystem()
        system.ask("甲温30度")
        system.ask("甲温35度")
        response = system.ask("请问甲温的上升量")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 5)

    def test_temporal_comparison_memory_without_second_endpoint_is_no_data_boundary(self):
        system = RuleIntelligenceSystem()
        system.ask("甲温30度")
        response = system.ask("请问甲温前后相差多少")
        self.assertEqual(response.status, ResponseStatus.NEED_INPUT)
        self.assertIsNone(response.payload.get("result"))
        self.assertEqual(response.reason, "memory_change_step_missing")
        self.assertEqual(response.payload["answerability"]["issues"][0]["family"], "trap_nodata")

    def test_memory_reference_phantom_entity_is_refused_without_blocking_legal_recall(self):
        system = RuleIntelligenceSystem()
        system.ask("甲管长2米。")
        phantom = system.ask("此前说到的乙管，增加3米后是多少")
        self.assertEqual(phantom.status, ResponseStatus.NEED_INPUT)
        self.assertEqual(phantom.reason, "referenced_entity_without_memory_declaration")
        self.assertIsNone(phantom.payload.get("result"))
        self.assertEqual(
            phantom.payload["phantom_entity_guard"]["criterion"],
            "referenced entity has no declaration in session memory",
        )

        legal = system.ask("此前提到的甲管，长度是多少")
        self.assertEqual(legal.status, ResponseStatus.ANSWERED)
        self.assertEqual(legal.payload["result"], 2)

    def test_endpoint_free_change_memory_reference_guard_and_legal_temporal_states(self):
        phantom_system = RuleIntelligenceSystem()
        for text in ("牾瓘的容积和之前相比变了多少", "请问牍獴的温度变化量", "狁玢的长度前后改变了多少"):
            response = phantom_system.ask(text)
            self.assertEqual(response.status, ResponseStatus.NEED_INPUT, text)
            self.assertEqual(response.reason, "referenced_entity_without_memory_declaration", text)
            self.assertIsNone(response.payload.get("result"))

        legal_system = RuleIntelligenceSystem()
        legal_system.ask("数据点：獠盦，容积20升。")
        legal_system.ask("数据点：獠盦，容积26升。")
        for text in ("獠盦的容积和之前相比变了多少", "请问獠盦的容积变化量", "獠盦的容积前后相差多少"):
            response = legal_system.ask(text)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertEqual(response.payload["result"], 6)
            self.assertEqual(len(response.payload["reference_resolution_chain"]), 2)

        single_state = RuleIntelligenceSystem()
        single_state.ask("数据点：獠盦，容积20升。")
        no_data = single_state.ask("獠盦的容积和之前相比变了多少")
        self.assertEqual(no_data.status, ResponseStatus.NEED_INPUT)
        self.assertEqual(no_data.reason, "memory_change_step_missing")
        self.assertIsNone(no_data.payload.get("result"))

    def test_self_contained_ratio_with_prior_frame_is_not_phantom_blocked(self):
        system, _proposal = activate([
            "玄杆8米，仑杆4米，前者相当于后者的几倍",
            "珂绳6米，珀绳3米，前者相当于后者的几倍",
        ], "divide", "u:quantity@cmp_ratio_numerator", "u:quantity@cmp_ratio_denominator")
        response = system.ask("按之前记录的配比，珞轨9米，璜轨3米，前者相当于后者的几倍")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 3)
        self.assertNotEqual(response.reason, "referenced_entity_without_memory_declaration")

    def test_corpus_declaration_forms_key_measure_facts_to_real_entities(self):
        system = RuleIntelligenceSystem()
        system.ask("数据点：昃汩，时长47.8分钟。")
        system.ask("记一笔：伢潴的稠度，3.2度。")
        system.ask("告诉你一个数据：匦毖的深度等于5.6米。")
        fact_keys = [fact.entity_key for fact in system.session.quantity_facts]
        self.assertIn("昃汩", fact_keys)
        self.assertIn("伢潴", fact_keys)
        self.assertNotIn("时长", fact_keys)
        self.assertNotIn("稠度", fact_keys)
        self.assertFalse(any("等于" in key for key in fact_keys), fact_keys)
        depth_recall = system.ask("匦毖的深度数值为多少")
        self.assertEqual(depth_recall.status, ResponseStatus.ANSWERED)
        self.assertEqual(depth_recall.payload["result"], 5.6)

    def test_rare_phantom_entity_cannot_capture_measure_noun_fact_from_other_entity(self):
        system = RuleIntelligenceSystem()
        system.ask("数据点：仂滟，重量45.7千克。")
        response = system.ask("瞵祜的重量数值为多少")
        self.assertEqual(response.status, ResponseStatus.NEED_INPUT)
        self.assertEqual(response.reason, "referenced_entity_without_memory_declaration")
        self.assertIsNone(response.payload.get("result"))
        self.assertFalse(response.payload.get("reference_resolution_chain"))

    def test_declared_entity_recall_does_not_bind_later_unrelated_same_measure_fact(self):
        system = RuleIntelligenceSystem()
        system.ask("记一笔：伢潴的稠度，3.2度。")
        system.ask("记一笔：僖浍的稠度，3.9度。")
        response = system.ask("伢潴的稠度数值为多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 3.2)
        chain = response.payload["reference_resolution_chain"]
        self.assertEqual(chain[0]["entity_key"], "伢潴")

    def test_named_aggregate_injects_only_the_two_named_entity_facts(self):
        system = RuleIntelligenceSystem()
        system.ask("数据点：昃汩，时长47.8分钟。")
        system.ask("数据点：晅湔，时长41.1分钟。")
        system.ask("数据点：傥椽，时长91.8分钟。")
        response = system.ask("求昃汩与晅湔的时长合计值")
        chain = response.payload.get("reference_resolution_chain") or []
        self.assertEqual({row["entity_key"] for row in chain}, {"昃汩", "晅湔"})
        injected = response.payload.get("reference_injected_assertions") or ""
        self.assertIn("47.8", injected)
        self.assertIn("41.1", injected)
        self.assertNotIn("91.8", injected)

    def test_inverse_comparison_direction_is_compositional_and_unknown_direction_is_not_released(self):
        reporter = PremiseTruthReporter()
        reports = reporter.inspect("若甲的甜度是7度，乙的甜度是2度，则甲比乙淡多少")
        self.assertEqual(len(reports), 1)
        self.assertEqual(reports[0].report_type, "comparison_order_contradiction")
        self.assertEqual(reports[0].asserted_order, "subject_lt_object")
        self.assertEqual(reports[0].observed_order, "subject_gt_object")
        self.assertEqual(reports[0].direction_source, "compositional_scalar_polarity")

        unresolved = reporter.inspect("若甲的甜度是7度，乙的甜度是2度，则甲比乙荧多少")
        self.assertEqual(len(unresolved), 1)
        self.assertEqual(unresolved[0].report_type, "comparison_direction_unresolved")
        self.assertEqual(unresolved[0].direction_source, "unresolved_compositional_scalar_polarity")

    def test_exact_text_parse_caches_are_bounded_not_stream_resident(self):
        self.assertLessEqual(extract_numeric_slots.cache_info().maxsize, 1024)
        self.assertLessEqual(_structural_relation_analysis_cached.cache_info().maxsize, 512)
        self.assertLessEqual(_find_change_endpoint_pattern_cached.cache_info().maxsize, 512)
        self.assertLessEqual(extract_text_conversions.cache_info().maxsize, 256)
        repeated = "缓存绳8米，缓存杆5米，两者相差多少米"
        slots_first = extract_numeric_slots(repeated)
        slots_second = extract_numeric_slots(repeated)
        self.assertEqual(slots_first, slots_second)
        self.assertGreaterEqual(extract_numeric_slots.cache_info().hits, 1)

    def test_r32_runner_is_parameterized_and_fire_gated(self):
        root = Path(__file__).resolve().parents[1]
        completed = subprocess.run(
            [sys.executable, str(root / "examples" / "r32_season_runner.py")],
            cwd=root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=20,
        )
        fire_doc_present = (root / "r32-FO-DEVIN-001.md").exists()
        corpus_present = (root / "r32_holdout_corpus_5000.json").exists()
        if fire_doc_present:
            # After the historical r32 firing document/corpus have entered the
            # workspace, the frozen runner must still refuse to silently fire a
            # changed implementation.  During r33 construction that protection
            # is a freeze-validation failure, not a successful refire.
            self.assertEqual(completed.returncode, 1, completed.stderr + completed.stdout)
            self.assertIn("pre-ignition r29 freeze validation failed", completed.stderr + completed.stdout)
            return
        self.assertEqual(completed.returncode, 2, completed.stderr + completed.stdout)
        row = json.loads(completed.stdout)
        self.assertTrue(row["runner_parameterized"])
        self.assertFalse(row["fire_started"])
        self.assertEqual(row["corpus_file_name"], "r32_holdout_corpus_5000.json")
        self.assertEqual(row["output_dir_name"], "r32_r32_5000_sameholdout")
        self.assertTrue(row["sparse_growth_export"])
        self.assertEqual(row["corpus_present_in_workspace"], corpus_present)


if __name__ == "__main__":
    unittest.main()
