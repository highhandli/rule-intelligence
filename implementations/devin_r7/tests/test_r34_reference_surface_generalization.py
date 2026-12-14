import unittest

from ruleintel.core import ResponseStatus
from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import extract_numeric_slots, sequence_contributions, structural_relation_analysis
from ruleintel.system import RuleIntelligenceSystem
try:
    from test_r32_semantic_boundary import activate
except ImportError:  # allow both discovery and package-style direct unittest loading
    from tests.test_r32_semantic_boundary import activate


class R34ReferenceSurfaceGeneralizationTests(unittest.TestCase):
    def declare_pair(self, system):
        system.ask("甲物的长度为8米。")
        system.ask("乙物的长度为4米。")

    def test_rare_extension_a_entities_recall_latest_and_refuse_phantom(self):
        system = RuleIntelligenceSystem()
        system.ask("说一下，㐓㐼的长度为6.6米。")
        system.ask("告诉你一个数据：㐓㐼的长度等于6.5米。")
        response = system.ask("此前提到的㐓㐼，它当前的长度是多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 6.5)
        self.assertEqual(response.payload["reference_resolution_chain"][0]["entity_key"], "㐓㐼")

        phantom = system.ask("此前提到的㐜㐱，它当前的长度是多少")
        self.assertEqual(phantom.status, ResponseStatus.NEED_INPUT)
        self.assertEqual(phantom.reason, "referenced_entity_without_memory_declaration")
        self.assertIsNone(phantom.payload.get("result"))

    def test_imperative_and_nominal_recall_surfaces_read_same_memory_fact(self):
        for text in (
            "请给出甲物当前的长度",
            "甲物现在的长度报一下",
            "把甲物的长度数值告诉我",
            "甲物的长度现在为何值",
            "甲物的长度现今数值",
            "甲物长度报数",
            "前述甲物的长度",
            "甲物的长度",
        ):
            system = RuleIntelligenceSystem()
            system.ask("甲物的长度为8米。")
            response = system.ask(text)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertEqual(response.payload["result"], 8, text)
            self.assertTrue(response.payload["reference_resolution_chain"], text)

    def test_aggregate_surface_variants_share_memory_injection_and_sum_semantics(self):
        train = [
            "甲绳10米，乙绳5米，两条绳一共多少",
            "丙绳6米，丁绳3米，两条绳一共多少",
        ]
        for text in (
            "求甲物与乙物的长度总和",
            "甲物与乙物的长度加总",
            "甲物和乙物长度之和",
        ):
            system, _proposal = activate(train, "add_n")
            self.declare_pair(system)
            response = system.ask(text)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertEqual(response.payload["result"], 12, text)

    def test_ratio_surface_variants_bind_numerator_and_denominator_semantically(self):
        train = [
            "玄杆8米，仑杆4米，前者相当于后者的几倍",
            "珂绳6米，珀绳3米，前者相当于后者的几倍",
        ]
        for text in (
            "甲物的长度是乙物的几倍",
            "甲物相较乙物的长度比值",
            "甲物相较于乙物的长度比率",
        ):
            system, _proposal = activate(
                train,
                "divide",
                "u:quantity@cmp_ratio_numerator",
                "u:quantity@cmp_ratio_denominator",
            )
            self.declare_pair(system)
            response = system.ask(text)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertEqual(response.payload["result"], 2, text)

    def test_bare_change_surface_is_temporal_delta_not_latest_value_recall(self):
        system = RuleIntelligenceSystem()
        system.ask("甲物的长度为8米。")
        system.ask("甲物的长度为9米。")
        response = system.ask("甲物的长度变了多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 1)
        self.assertNotEqual(response.payload["result"], 9)
        self.assertEqual(len(response.payload["reference_resolution_chain"]), 2)

    def test_same_entity_measure_mismatch_does_not_reuse_wrong_quantity_fact(self):
        system = RuleIntelligenceSystem()
        system.ask("甲物的硬度为8度。")
        response = system.ask("甲物的甜度是多少")
        self.assertEqual(response.status, ResponseStatus.NEED_INPUT)
        self.assertIsNone(response.payload.get("result"))
        self.assertEqual(response.reason, "referenced_entity_without_memory_declaration")

    def test_collective_reference_without_measure_wording_still_injects_all_facts(self):
        system = RuleIntelligenceSystem()
        system.ask("红管长2米。")
        system.ask("蓝管长150厘米。")
        response = system.ask("那两根管子相差多少？")
        routed = system.control_plane.buffer.items[-1].text
        self.assertIn("红管2米", routed)
        self.assertIn("蓝管150厘米", routed)
        self.assertEqual(response.payload.get("preprocessing"), "reference_resolution")
    def test_compact_measure_declaration_updates_merge_and_chain_superseded_values(self):
        system = RuleIntelligenceSystem()
        system.ask("甲物长8米。")
        system.ask("甲物长度9米。")
        response = system.ask("甲物的长度是多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 9)
        chain = response.payload["reference_resolution_chain"]
        self.assertEqual(chain[0]["conflict_policy"], "latest_value_wins")
        self.assertEqual(chain[0]["superseded"][0]["value"], 8)
        self.assertEqual(chain[0]["superseded"][0]["source_turn"], 1)

    def test_measure_synonym_and_unit_conversion_do_not_block_conflict_merge(self):
        system = RuleIntelligenceSystem()
        system.ask("甲物重2000克。")
        system.ask("甲物质量3千克。")
        response = system.ask("甲物的重量是多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 3)
        self.assertIn(response.payload["unit"], {"千克", "kg"})
        self.assertEqual(response.payload["reference_resolution_chain"][0]["superseded"][0]["value"], 2000)

    def test_singular_implicit_reference_uses_recency_measure_and_refuses_ambiguity(self):
        for text in (
            "它现在的长度是多少",
            "其长度报数",
            "该物长度是多少",
            "刚才那个长度是多少",
            "它长度呢",
            "长度报数",
            "当前长度为何值",
        ):
            system = RuleIntelligenceSystem()
            system.ask("甲物的长度为8米。")
            response = system.ask(text)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertEqual(response.payload["result"], 8, text)
            self.assertTrue(response.payload["reference_resolution_chain"], text)

        system = RuleIntelligenceSystem()
        system.ask("甲物的长度为8米。")
        system.ask("乙物的长度为4米。")
        latest = system.ask("它长度呢")
        self.assertEqual(latest.status, ResponseStatus.ANSWERED)
        self.assertEqual(latest.payload["result"], 4)
        ambiguous = system.ask("长度是多少")
        self.assertEqual(ambiguous.status, ResponseStatus.NEED_INPUT)
        self.assertEqual(ambiguous.reason, "singular_reference_ambiguous_between_memory_entities")

        system = RuleIntelligenceSystem()
        system.ask("甲物的重量为8千克。")
        system.ask("乙物的长度为4米。")
        measured = system.ask("它的重量是多少")
        self.assertEqual(measured.status, ResponseStatus.ANSWERED)
        self.assertEqual(measured.payload["result"], 8)
        self.assertEqual(measured.payload["reference_resolution_chain"][0]["entity_key"], "甲物")

    def test_measurement_and_archive_update_surfaces_share_latest_value_ordering(self):
        cases = (
            (
                ("㐎㐶的重量经测量为18.3千克，存档。", "㐎㐶的重量测得24千克。"),
                "㐎㐶的重量是多少",
                24,
                18.3,
            ),
            (
                ("㐍㴔的长度量得3米。", "㐍㴔的长度量出来是4米。"),
                "㐍㴔的长度是多少",
                4,
                3,
            ),
            (
                ("㐊㵔的浓度取13度。", "㐊㵔的浓度记为36度。"),
                "㐊㵔的浓度是多少",
                36,
                13,
            ),
        )
        for declarations, question, expected, superseded in cases:
            system = RuleIntelligenceSystem()
            for declaration in declarations:
                system.ask(declaration)
            response = system.ask(question)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, declarations)
            self.assertEqual(response.payload["result"], expected, declarations)
            chain = response.payload["reference_resolution_chain"]
            self.assertEqual(chain[0]["conflict_policy"], "latest_value_wins")
            self.assertEqual(chain[0]["superseded"][0]["value"], superseded)
            self.assertEqual(chain[0]["superseded"][0]["source_turn"], 1)

    def test_distal_reference_does_not_uniquefy_multiple_same_measure_candidates(self):
        system = RuleIntelligenceSystem()
        system.ask("甲物的长度为8米。")
        system.ask("乙物的长度为4米。")
        distal = system.ask("前述长度是多少")
        self.assertEqual(distal.status, ResponseStatus.NEED_INPUT)
        self.assertEqual(distal.reason, "singular_reference_ambiguous_between_memory_entities")
        self.assertIsNone(distal.payload.get("result"))

    def test_report_count_and_nominal_memory_fragments_are_consumed_without_measure_leak(self):
        positive = (
            "㐓㐼长度报个数",
            "把㐓㐼长度报个数",
            "㐓㐼长度值",
            "㐓㐼的长度数",
            "前面提到的㐓㐼，它长度报个数",
            "长度报个数",
            "当前长度报个数",
            "长度值报个数",
        )
        for text in positive:
            system = RuleIntelligenceSystem()
            system.ask("说一下，㐓㐼的长度为6.5米。")
            response = system.ask(text)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertEqual(response.payload["result"], 6.5, text)
            self.assertEqual(response.domain, "conversation_memory", text)
            self.assertEqual(len(response.payload["reference_resolution_chain"]), 1, text)

        for text in ("癸管长度报个数", "㐓㐼重量报个数", "㐓㐼参数"):
            system = RuleIntelligenceSystem()
            system.ask("说一下，㐓㐼的长度为6.5米。")
            response = system.ask(text)
            self.assertNotEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertIsNone(response.payload.get("result"), text)

    def test_imperative_add_together_memory_operands_enter_add_n_activation(self):
        train = [
            "甲绳10米，乙绳5米，两条绳一共多少",
            "丙绳6米，丁绳3米，两条绳一共多少",
        ]
        system, _proposal = activate(train, "add_n")
        self.declare_pair(system)
        response = system.ask("把甲物和乙物加起来")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 12)
        self.assertEqual(response.payload.get("reference_injected_fact_count"), 2)
        self.assertEqual(len(response.payload["reference_resolution_chain"]), 2)

    def test_counted_plural_memory_references_exactly_bind_contiguous_run(self):
        train = [
            "甲绳10米，乙绳5米，丙绳2米，三条绳一共多少",
            "丁绳6米，戊绳3米，己绳1米，三条绳一共多少",
        ]
        for text in ("三者一共多少", "这三个一共多少"):
            system, _proposal = activate(train, "add_n")
            system.ask("甲物的长度为8米。")
            system.ask("乙物的长度为4米。")
            system.ask("丙物的长度为3米。")
            response = system.ask(text)
            self.assertEqual(response.status, ResponseStatus.ANSWERED, text)
            self.assertEqual(response.payload["result"], 15, text)
            self.assertEqual(response.payload.get("reference_injected_fact_count"), 3, text)

        system, _proposal = activate(train, "add_n")
        system.ask("甲物的长度为8米。")
        system.ask("乙物的长度为4米。")
        mismatch = system.ask("三者一共多少")
        self.assertNotEqual(mismatch.status, ResponseStatus.ANSWERED)
        self.assertIsNone(mismatch.payload.get("result"))

        system, _proposal = activate(train, "add_n")
        for entity in ("甲物", "乙物", "丙物", "丁物", "戊物"):
            system.ask(f"{entity}的长度为3米。")
        overbroad = system.ask("这些一共多少")
        self.assertNotEqual(overbroad.status, ResponseStatus.ANSWERED)
        self.assertIsNone(overbroad.payload.get("result"))

    def test_finalization_streaming_write_and_release_hooks_are_present(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        runner = (root / "examples" / "r29_r24_5000_sameholdout_cold_test.py").read_text(encoding="utf-8")
        evidence_stream = (root / "src" / "ruleintel" / "evidence_stream.py").read_text(encoding="utf-8")
        self.assertIn("def write_json_direct", evidence_stream)
        self.assertIn("write_json_direct(outdir / \"growth_node_registry.json\"", runner)
        self.assertIn("write_json_direct(outdir / \"routing_effect_events.json\"", runner)
        self.assertIn("finalization_memory", runner)
        self.assertIn("after_evidence_object_release", runner)
        self.assertIn("gc.collect()", runner)

        import hashlib
        import json
        import tempfile
        from ruleintel.evidence_stream import write_json_direct
        value = {"㐓㐼": [{"measure": "长度", "values": [1, 2.5, None]}], "ascii": "ok"}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "direct.json"
            digest = write_json_direct(path, value)
            expected = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            self.assertEqual(path.read_bytes(), expected)
            self.assertEqual(digest["sha256"], hashlib.sha256(expected).hexdigest())
            self.assertEqual(digest["bytes"], len(expected))

    def test_two_step_directed_change_sequence_is_net_not_difference_or_collection(self):
        text = "水位先上升2米，又下降3米，净变化多少"
        analysis = structural_relation_analysis(text)
        self.assertEqual(analysis["kind"], "change_sequence_net")
        self.assertEqual(analysis["evidence"]["sequence_encoding"], "directed_step_magnitudes")
        system, _proposal = activate([
            text,
            "库存先增加10千克，又减少4千克，净变化多少",
        ], "sequence_net")
        response = system.ask("油温先上升5度，又下降2度，净变化多少")
        self.assertEqual(response.status, ResponseStatus.ANSWERED)
        self.assertEqual(response.payload["result"], 3)

    def test_hybrid_step_then_endpoint_sequence_tracks_running_state(self):
        text = "水位初始10米，接着上升2米，随后回落到11米，首尾相抵是多少"
        analysis = structural_relation_analysis(text)
        self.assertEqual(analysis["kind"], "change_sequence_net")
        self.assertEqual(analysis["evidence"]["transition_kinds"], ("directed_step_magnitude", "endpoint_state"))
        values = [slot.value for slot in extract_numeric_slots(text)]
        self.assertEqual(sequence_contributions(values, analysis["evidence"]), [2, -1])

    def test_terminal_position_morphemes_cover_nonfixed_final_state_surfaces(self):
        for ending in ("收尾时是多少", "末了是多少", "现在是多少"):
            text = "水位起初10米，随后上升2米，接着下降3米，" + ending
            analysis = structural_relation_analysis(text)
            self.assertEqual(analysis["kind"], "change_sequence_final_state", ending)
            self.assertEqual(analysis["evidence"]["question_mode"], "final_state", ending)

    def test_same_exact_bucket_is_split_by_per_event_structural_semantics(self):
        positive = "㐀㐁长度8米，㐂㐃长度5米，两者差量"
        positive2 = "㐀㐁长度8米，㐂㐃长度5米，二者相差几何"
        ratio = "㐀㐁长度8米，㐂㐃长度5米，前者是后者几倍"
        collection = "㐀㐁长度8米，㐂㐃长度5米，记录两个数据"
        inverse = "㐀㐁长度8米，㐂㐃长度5米，㐀㐁比㐂㐃少"
        _system, _gate, clusters, proposals = prepare_induction_from_texts([
            positive, positive2, ratio, ratio, collection, collection, inverse, inverse,
        ])
        keys = sorted(cluster["structural_group_key"] for cluster in clusters)
        self.assertEqual(len(clusters), 4)
        self.assertIn("struct:difference_magnitude:units=compatible_dimension", keys)
        self.assertIn("struct:cmpdiff:units=compatible_dimension", keys)
        self.assertIn("struct:cmpratio:units=compatible_dimension", keys)
        self.assertTrue(any(key.startswith("struct:numeric_collection") for key in keys))
        self.assertEqual(len({proposal.proposal_id for proposal in proposals}), 4)
        diff = next(cluster for cluster in clusters if cluster["structural_group_key"].startswith("struct:difference_magnitude"))
        self.assertEqual(len(diff["events"]), 2)

    def test_wrapped_and_header_conflict_surfaces_share_latest_ordering(self):
        cases = (
            ("㐀㐁这边的长度是5米。", "㐀㐁这边的长度更新为7米。"),
            ("㐀㐁的长度读数是5米。", "㐀㐁的读数长度更新为7米。"),
            ("存档：㐀㐁长度=5米。", "数据，㐀㐁长度：7米。"),
        )
        for old, new in cases:
            system = RuleIntelligenceSystem()
            system.ask(old)
            system.ask(new)
            response = system.ask("㐀㐁的长度是多少")
            self.assertEqual(response.status, ResponseStatus.ANSWERED, old)
            self.assertEqual(response.payload["result"], 7)
            chain = response.payload["reference_resolution_chain"][0]
            self.assertEqual(chain["conflict_policy"], "latest_value_wins")
            self.assertEqual(chain["superseded"][0]["value"], 5)
            self.assertEqual(chain["superseded"][0]["source_turn"], 1)

    def test_console_json_reporting_is_ascii_safe_for_extended_cjk(self):
        import json
        payload = {"entity": "㐓㐼", "status": "ok"}
        rendered = json.dumps(payload, ensure_ascii=True)
        rendered.encode("gbk")
        rendered.encode("ascii")
        self.assertIn("\\u3413", rendered)
        self.assertNotIn("㐓㐼", rendered)


if __name__ == "__main__":
    unittest.main()
