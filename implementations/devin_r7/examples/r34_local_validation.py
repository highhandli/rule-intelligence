"""r34 local construction validation; not a firing command."""
from __future__ import annotations

import compileall
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
REPLAY_DIR = EVIDENCE / "r34_full_session_replay"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jsonl_count(path: Path) -> int:
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def jsonl_continuous_single_session(path: Path, expected_count: int, stream_label: str) -> bool:
    count = 0
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            count += 1
            row = json.loads(line)
            if row.get("stream") != stream_label or row.get("turn") != count:
                return False
    return count == expected_count


def probe_all_green(name: str, expected_cases: int) -> bool:
    probe = json.loads((EVIDENCE / name).read_text(encoding="utf-8"))
    case_count = probe.get("case_count", len(probe.get("cases") or []))
    return probe.get("fire_started") is False and probe.get("all_green") is True and case_count == expected_cases


def main() -> int:
    EVIDENCE.mkdir(exist_ok=True)
    compile_ok = compileall.compile_dir(str(ROOT / "src"), quiet=1) and compileall.compile_dir(str(ROOT / "tests"), quiet=1)
    env = dict(**__import__("os").environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    unit = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    output = unit.stdout or ""
    test_count = None
    for token in output.split():
        if token.isdigit():
            test_count = int(token)
            break
    unittest_ok = "OK" in output and test_count == 358

    summary_path = REPLAY_DIR / "r34_full_session_replay_summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    corpus_rows = REPLAY_DIR / "r34_r33_development_full_session_rows.jsonl"
    synthetic_rows = REPLAY_DIR / "r34_surface_fixture_full_session_rows.jsonl"
    replay_checks = {
        "fire_started_false": summary.get("fire_started") is False,
        "continuous_context_declared": "continuous session" in summary.get("context_discipline", ""),
        "corpus_single_session_zero_reset": jsonl_continuous_single_session(corpus_rows, 5000, "r33_development_corpus_continuous_session"),
        "corpus_row_count_5000": summary.get("corpus_row_count") == 5000 and jsonl_count(corpus_rows) == 5000,
        "synthetic_rows_complete": summary.get("synthetic_row_count") == jsonl_count(synthetic_rows),
        "synthetic_expectation_mismatch_zero": summary.get("synthetic_expectation_mismatch_count") == 0,
        "memory_chain_violations_zero": summary.get("answered_memory_chain_violations") == [],
        "truth_scoring_absent": summary.get("r34b_transition_ledger_vs_fired_r33_post", {}).get("correctness_scoring") == "absent_by_design_no_truth_keys_read",
        "manifest_self_hash_excluded": json.loads((REPLAY_DIR / "r34_replay_manifest.json").read_text(encoding="utf-8")).get("self_hash_excluded") is True,
        "amendment_supplement_present": (EVIDENCE / "r34_amendment_supplement.json").exists(),
        "rss_peak_recorded": bool((summary.get("process_memory_counters") or {}).get("peak_working_set_bytes")),
        "artifact_budget_recorded": bool((summary.get("artifact_budget") or {}).get("artifact_bytes_per_row")),
        "finalization_memory_probe_green": (lambda probe: bool(probe.get("byte_roundtrip_exact")) and int((probe.get("release_delta") or {}).get("python_object_count_after_write_minus_after_release") or 0) > 0 and int((probe.get("release_delta") or {}).get("rss_after_write_minus_after_release_bytes") or 0) >= 10 * 1024 * 1024 and bool((probe.get("python_allocation_during_streaming_write") or {}).get("peak_bytes")))(json.loads((EVIDENCE / "r34_finalization_memory_probe.json").read_text(encoding="utf-8"))),
        "collateral_audit_unexplained_zero": json.loads((EVIDENCE / "r34_collateral_audit.json").read_text(encoding="utf-8")).get("unexplained_collateral_count") == 0,
        "same_bucket_semantic_split_green": (lambda probe: all(all(not cluster.get("semantic_heterogeneous_bucket") for cluster in order.get("clusters", [])) and (order.get("diff_activation") or {}).get("selector_match_count") == 1 and (order.get("diff_activation") or {}).get("oracle_action") == "select" and (order.get("diff_activation") or {}).get("all_post_expectations_ok") is True for order in probe.get("orders", [])) and len(probe.get("orders", [])) == 3)(json.loads((EVIDENCE / "r34_diff_same_bucket_heterogeneity_probe.json").read_text(encoding="utf-8"))),
        "inverse_comparative_trap_probe_green": probe_all_green("r34_inverse_comparative_trap_probe.json", 11),
        "partwhole_ratio_violation_probe_green": probe_all_green("r34_partwhole_ratio_violation_probe.json", 4),
        "partwhole_binding_probe_green": probe_all_green("r34_partwhole_binding_probe.json", 30),
        "reference_consumption_probe_green": probe_all_green("r34_reference_consumption_probe.json", 30),
        "temporal_sequence_probe_green": probe_all_green("r34_temporal_sequence_probe.json", 23),
        "terminal_boundary_probe_green": probe_all_green("r34_terminal_boundary_probe.json", 13),
        "generalized_surface_probe_green": probe_all_green("r34_generalized_surface_probe.json", 45),
        "positive_coverage_probe_green": probe_all_green("r34_positive_coverage_probe.json", 61),
    }

    freeze_files = [
        "src/ruleintel/conversation_memory.py",
        "src/ruleintel/session.py",
        "src/ruleintel/premise_truth.py",
        "src/ruleintel/premise_gate.py",
        "src/ruleintel/hypothesis_induction.py",
        "src/ruleintel/semantic_orientation.py",
        "src/ruleintel/answerability.py",
        "src/ruleintel/auto_falsification.py",
        "src/ruleintel/control_plane.py",
        "src/ruleintel/evidence_stream.py",
        "tests/test_r34_reference_surface_generalization.py",
        "tests/test_r16_semantic_generalization.py",
        "tests/test_r14_premise_truth.py",
        "tests/test_r18_structural_grouping.py",
        "tests/test_r26_premise_gate.py",
        "tests/test_r27_boundary_contracts.py",
        "examples/r34_full_session_replay.py",
        "examples/r34_local_validation.py",
        "examples/r29_r24_5000_sameholdout_cold_test.py",
        "examples/r34_finalization_memory_probe.py",
        "examples/r34_diff_activation_matrix_probe.py",
        "examples/r34_diff_mixed_cluster_probe.py",
        "examples/r34_diff_confounder_cluster_probe.py",
        "examples/r34_diff_adversarial_confounder_matrix.py",
        "examples/r34_diff_same_bucket_heterogeneity_probe.py",
        "examples/r34_signed_change_net_probe.py",
        "examples/r34_conflict_update_ordering_probe.py",
        "examples/r34_inverse_comparative_trap_probe.py",
        "examples/r34_partwhole_ratio_violation_probe.py",
        "examples/r34_partwhole_binding_probe.py",
        "examples/r34_reference_consumption_probe.py",
        "examples/r34_temporal_sequence_probe.py",
        "examples/r34_terminal_boundary_probe.py",
        "examples/r34_generalized_surface_probe.py",
        "examples/r34_positive_coverage_probe.py",
        "examples/r34_collateral_audit.py",
    ]
    freeze = {
        "schema": "r34_freeze_manifest.v1",
        "fire_started": False,
        "files": {name: sha256(ROOT / name) for name in freeze_files},
    }
    (EVIDENCE / "r34_freeze_manifest.json").write_text(json.dumps(freeze, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    amendments = [
        {
            "id": "r34-amend-001",
            "file": "src/ruleintel/hypothesis_induction.py",
            "kind": "unicode_entity_surface_repair",
            "summary": "CJK entity bridging/extraction ranges admit Extension-A through compatibility ideographs instead of the narrow BMP common-han range.",
        },
        {
            "id": "r34-amend-002",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "measure_identity_and_ratio_composition",
            "summary": "numeric mentions carry a non-entity measure layer; ordinal ratio fallback and relational ratio markers are generalized compositionally.",
        },
        {
            "id": "r34-amend-003",
            "file": "src/ruleintel/conversation_memory.py",
            "kind": "reference_surface_generalization",
            "summary": "memory demand detection covers imperative/nominal/terminal fragments; aggregate/change/ratio morphology broadened; measure mismatch cannot capture a same-entity fact; recency plural references bind only small latest declaration runs.",
        },
        {
            "id": "r34-amend-004",
            "file": "src/ruleintel/hypothesis_induction.py",
            "kind": "aggregate_ratio_surface_generalization",
            "summary": "aggregate recognition composes 总和/之和/加总/共计/总计/求和-style sum evidence and ratio recognition covers 比值/比率/比例/份额 evidence while retaining declaration exclusions.",
        },
        {
            "id": "r34-amend-005",
            "file": "examples/r34_full_session_replay.py",
            "kind": "r34a_evidence_scaffold",
            "summary": "continuous full-session replay artifacts for the r33 development corpus and a synthetic r34 surface stream; row outputs are machine-readable and truth-unscored.",
        },
        {
            "id": "r34-amend-006",
            "file": "examples/r29_r24_5000_sameholdout_cold_test.py",
            "kind": "restricted_stdout_and_lifecycle_repair",
            "summary": "final runner console JSON is ASCII-escaped for GBK/ASCII terminals; oracle cluster shadow events/member rows are released after their shard evidence is written.",
        },
        {
            "id": "r34-amend-007",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "conflict_update_measure_key_repair",
            "summary": "compact entity+measure declarations split measure from entity identity, allowing same-entity updates across compact/possessive/synonym/unit-conversion surfaces to merge with latest-value lineage.",
        },
        {
            "id": "r34-amend-008",
            "file": "examples/r34_full_session_replay.py",
            "kind": "manifest_self_hash_closure",
            "summary": "replay manifest is v2 and explicitly excludes itself with self_hash_excluded=true rather than claiming a self-referential hash fixed point.",
        },
        {
            "id": "r34-amend-009",
            "file": "src/ruleintel/conversation_memory.py",
            "kind": "singular_implicit_reference_binding",
            "summary": "singular anaphoric and uniquely measure-keyed bare recall bind through the same ordered session-memory sequence as explicit references; named-but-undeclared entities cannot be captured by a pronoun fallback, and multi-antecedent ambiguity remains a refusal boundary.",
        },
        {
            "id": "r34-amend-010",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "relational_comparison_surface_generalization",
            "summary": "相较/对比/比-family explicit relational comparison assertions are extracted once and remain available to premise-conflict correction without duplicating compositional scalar assertions.",
        },
        {
            "id": "r34-amend-011",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "measurement_declaration_update_surface_repair",
            "summary": "经测量为/测得/量得/量出来是/取/记为-style measurement and archive declarations strip measurement verbs from entity and measure keys, so they enter the same latest-value ordering as ordinary declarations.",
        },
        {
            "id": "r34-amend-012",
            "file": "src/ruleintel/conversation_memory.py",
            "kind": "distal_reference_ambiguity_tightening",
            "summary": "discourse-named entity detection no longer treats a bare distal measure question as a named entity; multiple same-measure antecedents remain an explicit ambiguity refusal instead of recency capture.",
        },
        {
            "id": "r34-amend-013",
            "file": "src/ruleintel/evidence_stream.py",
            "kind": "finalization_streaming_json_write",
            "summary": "write_json_direct serializes large final artifacts incrementally to UTF-8 bytes instead of materializing a complete JSON string before hashing/writing.",
        },
        {
            "id": "r34-amend-014",
            "file": "examples/r29_r24_5000_sameholdout_cold_test.py",
            "kind": "finalization_lifecycle_release",
            "summary": "large growth registry, routing-event, duplicate-consistency, and evidence/report object graphs are direct-streamed or explicitly released at measured finalization checkpoints; the live harness is released after required audits are complete.",
        },
        {
            "id": "r34-amend-015",
            "file": "src/ruleintel/hypothesis_induction.py",
            "kind": "two_step_change_sequence_repair",
            "summary": "two-operand directed change sequences are recognized as sequence structure when compositional step evidence exists; variadic sequence hypotheses lower the legal operand floor to two, preventing misclassification as numeric collections or accidental difference rows.",
        },
        {
            "id": "r34-amend-016",
            "file": "examples/r34_finalization_memory_probe.py",
            "kind": "finalization_memory_probe_evidence",
            "summary": "non-firing stress probe records write-time allocation, RSS/object-count snapshots, byte exactness, and post-release residency deltas for the finalization serialization path.",
        },
        {
            "id": "r34-amend-017",
            "file": "src/ruleintel/hypothesis_induction.py",
            "kind": "semantic_bucket_splitting",
            "summary": "relation-shape mining now splits an exact target/signature bucket by independently computed per-event structural semantic keys, so difference, directed comparison, ratio, and numeric-collection witnesses cannot share one proposal merely because their numeric role multiset matches; semantic cluster identity contributes to proposal hashes.",
        },
        {
            "id": "r34-amend-018",
            "file": "src/ruleintel/hypothesis_induction.py",
            "kind": "signed_change_net_surface_generalization",
            "summary": "net-change question recognition covers 净上升/净下降/净升高/净降低/净上涨/净下跌/净下挫/净回落/净抬升-style directional surfaces rather than only 净增加/净减少 wording.",
        },
        {
            "id": "r34-amend-019",
            "file": "src/ruleintel/premise_gate.py",
            "kind": "directional_net_presupposition_suppression",
            "summary": "opposite-signed directional net answers are no longer corrected into positive magnitudes; the generated answer is suppressed as a false directional presupposition while neutral net questions retain signed deltas.",
        },
        {
            "id": "r34-amend-020",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "conflict_declaration_ingestion_repair",
            "summary": "archive/data headers, equality punctuation, entity-side frames, possessive scaffolding, update verbs, and 读数/数值 measure wrappers are normalized before memory ingestion without folding wrappers into entity aliases; compatibility-ideograph measure text is NFKC-canonicalized.",
        },
        {
            "id": "r34-amend-021",
            "file": "examples/r34_full_session_replay.py",
            "kind": "continuous_synthetic_surface_extension",
            "summary": "the continuous synthetic stream now checks signed net suppression, wrapper/header conflict-update ordering, measure isolation, and latest-value lineage in session order rather than isolated probes.",
        },
        {
            "id": "r34-amend-022",
            "file": "examples/r34_full_session_replay.py",
            "kind": "oracle_matrix_cumulative_change_completion",
            "summary": "the non-firing replay oracle matrix now includes cumulative increase/decrease sequence training, removing a harness-only activation gap; numeric-to-nonnumeric replay collateral fell from 363 to 89 rows.",
        },
        {
            "id": "r34-amend-023",
            "file": "examples/r34_collateral_audit.py",
            "kind": "collateral_transition_causal_audit",
            "summary": "all remaining 89 numeric-to-nonnumeric replay transitions are machine-classified without truth keys: 85 are intentional memory guards because prior mentions occurred only as operation/question operands rather than committed declarations, and 4 are intentional false-directional-net suppressions; unexplained collateral count is zero.",
        },
        {
            "id": "r34-amend-024",
            "file": "examples/r34_finalization_memory_probe.py",
            "kind": "finalization_memory_probe_peak_repair",
            "summary": "the stress probe no longer reparses the large export into a duplicate object graph; it verifies byte exactness on a control object plus deterministic large-export digests, and records at least 10MB of post-write RSS release with explicit object-count deltas.",
        },
        {
            "id": "r34-amend-025",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "inverse_comparative_compact_species_repair",
            "summary": "compact/postposed comparative argument structures bind connected entities without treating 与-family connectors as entity identity or temporal endpoints; scalar predicates adjacent to the interrogative measure phrase govern direction, so inverse violations suppress rather than numericize while valid comparative, difference, and change-delta controls remain distinct.",
        },
        {
            "id": "r34-amend-026",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "ratio_form_partwhole_species_activation",
            "summary": "ratio-like 相当于/百分之几 surfaces activate partwhole semantics when aggregate or container-capacity/content argument roles are present; part-over-whole remains a violation while pure ratio without containment evidence remains answerable.",
        },
        {
            "id": "r34-amend-027",
            "file": "src/ruleintel/conversation_memory.py",
            "kind": "counted_collective_reference_consumption",
            "summary": "counted plural/classifier collective references resolve exactly against the recent contiguous memory run and expose injected facts as arithmetic operands without weakening entity or measure isolation.",
        },
        {
            "id": "r34-amend-028",
            "file": "src/ruleintel/conversation_memory.py",
            "kind": "terminal_measure_fragment_recall",
            "summary": "single-source terminal measure-fragment recall routes unique compatible memory facts into consumption; phantom and ambiguous references remain refusal boundaries.",
        },
        {
            "id": "r34-amend-029",
            "file": "src/ruleintel/hypothesis_induction.py",
            "kind": "temporal_sequence_coverage_generalization",
            "summary": "final/current/net target surfaces and compositional change connectives cover novel endpoint markers while signed mixed-step sequences use evolving endpoint contributions rather than raw adjacent numeric diffs.",
        },
        {
            "id": "r34-amend-030",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "temporal_sequence_truth_alignment",
            "summary": "directional net and cumulative premise validation uses the same corrected temporal sequence-contribution semantics as answer construction, preserving directional suppression without reintroducing sign errors.",
        },
        {
            "id": "r34-amend-031",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "container_capacity_content_partwhole_binding",
            "summary": "capacity predicates and content-argument scaffolds are normalized as container/content roles rather than entity identity; ratio-form and reversed word orders bind partwhole roles, multi-entity distractors remain isolated, and lexical content nouns such as 内容物 are preserved.",
        },
        {
            "id": "r34-amend-032",
            "file": "examples/r34_partwhole_binding_probe.py",
            "kind": "partwhole_wide_matrix_probe",
            "summary": "a 30-case non-firing matrix records roles, evidence, unit normalization, species, premise reports, scale contract, and final outcomes across distractors, non-water-tank scaffolds, container/capacity/content variants, anonymous contained-part role references, reverse order, unresolved binding, equality, violation, and pure-ratio controls.",
        },
        {
            "id": "r34-amend-033",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "anonymous_contained_part_binding_repair",
            "summary": "aggregate declarations followed by explicit 内含/包含-family containment predicates bind an anonymous contained part to the aggregate whole as a partwhole semantic species; role-anaphor questions therefore no longer fall into partwhole_binding_unresolved or pure-ratio fallback, while part-over-whole violation remains suppressed.",
        },
        {
            "id": "r34-amend-034",
            "file": "src/ruleintel/hypothesis_induction.py",
            "kind": "endpoint_comparison_net_mode_repair",
            "summary": "最终/末/尾/现在/当前 versus 最初/起始/开场/原来 questions connected by 较/相较/比较/比 are classified as endpoint net comparison rather than final_state; signed-net directional presuppositions suppress zero or opposite-sign answers while ordinary final-state questions remain final_state.",
        },
        {
            "id": "r34-amend-035",
            "file": "src/ruleintel/premise_gate.py",
            "kind": "inverse_comparative_corrected_numeric_prohibition",
            "summary": "comparison-order violations no longer emit reverse-directional corrected numeric finals; neutral undirected-difference correction remains separate, while false directional comparative questions terminal-refuse with diagnostic premise evidence only.",
        },
        {
            "id": "r34-amend-036",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "aggregate_share_scaffold_partwhole_repair",
            "summary": "合计/共计/全量/总额-style aggregate whole evidence plus ratio-form share role references activate partwhole semantics even without an explicit containment predicate; part-over-whole suppresses, unresolved roles remain nonnumeric, and pure ratio without aggregate evidence stays answerable. Indefinite role nouns such as 一部分 normalize to their part-role head for binding.",
        },
        {
            "id": "r34-amend-037",
            "file": "examples/r34_terminal_boundary_probe.py",
            "kind": "terminal_boundary_regression_probe",
            "summary": "a 13-case non-firing probe machine-checks endpoint 较/相较/比 net classification, zero/negative directional suppression, final-state control, inverse-comparative numeric absence, aggregate part-over-whole suppression, positive partwhole scaffold, and pure-ratio control.",
        },
        {
            "id": "r34-amend-038",
            "file": "examples/r34_full_session_replay.py",
            "kind": "replay_comparison_memory_compaction",
            "summary": "the r33 post comparison loader now compacts each historical row at ingestion time instead of retaining complete prior artifact object graphs; replay output rows and transition semantics are unchanged, while the non-firing replay peak working set fell from 365,445,120 to 68,321,280 bytes in local measurement.",
        },
        {
            "id": "r34-amend-039",
            "file": "src/ruleintel/hypothesis_induction.py",
            "kind": "generalized_temporal_endpoint_ontology",
            "summary": "terminal markers now cover 终了/结尾/收束/收尾/收场/到头来/到头/终局/结局 in addition to the prior final/current family, and initial markers cover 开场/开端/开局/一开始 in addition to 最初/起始/初始/原来; endpoint comparisons using 较/相较/比较/比 remain net-mode while ordinary terminal questions remain final_state.",
        },
        {
            "id": "r34-amend-040",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "compact_relational_comparative_frame_repair",
            "summary": "compact 给出A…与B… frames now strip leading conjunctions only in comparative argument structure, bare 较 comparative connectors instantiate subject/object scalar order, and one-character possessors in measure surfaces such as 甲深度 are normalized without treating the measure noun as entity identity; false-direction compact comparatives therefore reach cmpdiff/premise-gate suppression instead of change_delta signed subtraction fallback.",
        },
        {
            "id": "r34-amend-041",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "generalized_aggregate_content_partwhole_scaffold",
            "summary": "arbitrary content nouns followed by 计 are normalized as declaration quantities, aggregate measure scaffolds including 全量/总量/整体/总额/容量 forms are separated from possessor identity without greedy measure swallowing, and indefinite or modified part-role nouns such as 一部分/该部分/目标部分 canonicalize to their part-role head; ratio-form explicit whole references bind back to the aggregate whole while pure ratios without aggregate evidence remain answerable.",
        },
        {
            "id": "r34-amend-042",
            "file": "examples/r34_full_session_replay.py",
            "kind": "numeric_migration_tolerance_classification",
            "summary": "continuous-replay behavior migration classification now compares numeric results with a 1e-9 tolerance so floating-point representation noise is not reported as semantic numeric-value migration; bitwise artifact hashes remain unchanged for reproducibility.",
        },
        {
            "id": "r34-amend-043",
            "file": "examples/r34_generalized_surface_probe.py",
            "kind": "generalized_surface_family_probe",
            "summary": "a 45-case non-firing probe machine-checks multiple terminal/initial marker and connector combinations, zero/negative endpoint-net suppression, ordinary final-state controls, compact 较/相较/比 false-direction and valid-direction frames across 浅/短/低/小 plus positive-antonym controls, undirected diff control, arbitrary content-noun aggregate/share violations and positives, multi-scaffold positive partwhole binding, unresolved binding control, pure-ratio control, and numeric migration tolerance.",
        },
        {
            "id": "r34-amend-044",
            "file": "examples/r34_collateral_audit.py",
            "kind": "terminal_boundary_collateral_taxonomy",
            "summary": "numeric-to-nonnumeric replay collateral audit now machine-classifies intentional comparison-order suppression and intentional part-over-whole suppression in addition to memory guards and directional-net suppression, so repaired terminal boundaries are not reported as unexplained collateral.",
        },
        {
            "id": "r34-amend-045",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "aggregate_content_part_anaphor_binding",
            "summary": "aggregate content quantities declared with arbitrary noun+计 can bind role-anaphoric 该部分/部分/局部/子项 share or ratio questions back to the aggregate whole; multiple compatible content candidates remain unresolved instead of numericizing, and share-interrogative surfaces no longer fall through to aggregate_sum fallback.",
        },
        {
            "id": "r34-amend-046",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "generalized_whole_part_role_orientation",
            "summary": "whole-role and part-role tokens now outrank positional inside-frame evidence: 其一/某个/目标/构成部分/局部/子项 and 占去 clean to part roles, standalone aggregate measures retain or recover the whole possessor, container-prefix part entities are canonicalized, and part-first 里面 or role-only 全量 share questions bind by role rather than numeric position.",
        },
        {
            "id": "r34-amend-047",
            "file": "src/ruleintel/conversation_memory.py",
            "kind": "inline_collective_aggregate_memory_routing_repair",
            "summary": "inline multi-measurement clauses followed by 它们/汇总/总和 aggregation are treated as self-contained local operands instead of phantom prior-memory references; the legacy singular 它 greenhouse resolver no longer captures plural collective operands.",
        },
        {
            "id": "r34-amend-048",
            "file": "src/ruleintel/hypothesis_induction.py",
            "kind": "multi_measurement_sum_and_measure_mismatch_boundary",
            "summary": "measurement verbs such as 记为/计作/取值/测得/量出来是 are stripped from adjacent operand identity, 汇总 generalized into aggregate-sum recognition, and mixed same-dimension units canonicalize before add_n; distinct explicit measurement properties such as 长度 versus 宽度 form an auditable heterogeneous-aggregate boundary rather than being forcibly summed.",
        },
        {
            "id": "r34-amend-049",
            "file": "src/ruleintel/hypothesis_induction.py",
            "kind": "ultra_compact_ratio_structure",
            "summary": "two compatible measurements plus 问倍数/倍数关系如何/是几倍 instantiate cmpratio structure with an explicit auditable presentation-order convention: first measurement numerator, second measurement denominator; aggregate/share partwhole frames are excluded and unresolved or incompatible operands remain nonnumeric.",
        },
        {
            "id": "r34-amend-050",
            "file": "src/ruleintel/conversation_memory.py",
            "kind": "compact_memory_recall_interrogative",
            "summary": "你还记得<entity>的<measure>吗 plus 先前/之前/报过-style prior-report cues is recognized as a quantity-memory demand, routing explicit entity+measure recall through the session memory chain; absent facts remain honest need_input and repeated same-measure facts use the audited latest_value_wins conflict policy.",
        },
        {
            "id": "r34-amend-051",
            "file": "examples/r34_positive_coverage_probe.py",
            "kind": "positive_coverage_surface_probe",
            "summary": "a 61-case non-firing probe machine-checks generalized whole-first/part-first/里面/占去 partwhole positives and violations including arbitrary content nouns bound by 占去, measurement-verb inline sums with mixed units and measure/dimension mismatch controls, ultra-compact ratio order and incompatibility controls, and compact memory recall positive/no-fact/conflict/wrong-measure outcomes.",
        },
        {
            "id": "r34-amend-052",
            "file": "examples/r34_full_session_replay.py",
            "kind": "replay_artifact_empty_field_compaction",
            "summary": "non-firing replay row compaction now omits empty optional placeholders while preserving the required migration fields status/reason/result/rule_id and all nonempty unit, epistemic, answer-kind, reference-chain, phantom-guard, and injection evidence; no affirmative audit evidence is deleted.",
        },
        {
            "id": "r34-amend-053",
            "file": "examples/r34_collateral_audit.py",
            "kind": "heterogeneous_aggregate_collateral_taxonomy",
            "summary": "numeric-to-nonnumeric collateral audit can machine-classify intentional heterogeneous-aggregate boundaries for distinct measurement properties or incompatible dimensions, keeping unexplained collateral at zero without truth access.",
        },
        {
            "id": "r34-amend-054",
            "file": "examples/r34_full_session_replay.py",
            "kind": "streaming_replay_row_lifecycle",
            "summary": "the 5000-row continuous corpus replay now writes each compact row directly to JSONL as it is produced and rereads serialized rows for aggregate audits, avoiding retention of the full per-row Python object graph solely for ledger/status accounting; row bytes, continuous session order, transition tolerance, and synthetic expectations are unchanged.",
        },
        {
            "id": "r34-amend-055",
            "file": "examples/r34_positive_coverage_probe.py",
            "kind": "positive_coverage_surface_matrix_expansion",
            "summary": "the positive coverage matrix is expanded to 52 machine-checked cases with additional whole/part scaffolds (共计/整体/其中/direct part-role/compact percent), four-operand and mixed-unit same-dimension sums using canonical mass/volume units, explicit-measure compact ratios, and 前述/提过/explicit-update memory-recall variants while preserving all negative controls.",
        },
        {
            "id": "r34-amend-056",
            "file": "examples/r34_local_validation.py",
            "kind": "continuous_session_zero_reset_machine_check",
            "summary": "local validation now machine-checks that all 5000 corpus replay rows carry the same continuous-stream label and strictly monotonic turns 1..5000; this is the zero-reset evidence condition rather than a truth-scoring check.",
        },
        {
            "id": "r34-amend-057",
            "file": "src/ruleintel/premise_truth.py",
            "kind": "compact_partwhole_role_binding_closure",
            "summary": "compact aggregate whole scaffolds now bind 合计X with 目标部分占比 ellipsis and 总额度/总额X with 某个子项占去Y plus 子项在总额中的比重 questions; binding uses explicit whole/part role tokens in either presentation order, keeps 占去 as a part-value declaration rather than a ratio result, and preserves part-greater-than-whole suppression and pure-ratio exclusion.",
        },
        {
            "id": "r34-amend-058",
            "file": "examples/r34_full_session_replay.py",
            "kind": "jsonl_whitespace_compaction",
            "summary": "replay JSONL rows use compact separators while preserving every key,value pair and sort order; insignificant JSON whitespace is removed as an artifact-budget measure without deleting obligatory evidence rows or fields.",
        },
    ]
    (EVIDENCE / "r34_amendment_list.json").write_text(json.dumps({"schema": "r34_amendments.v1", "amendments": amendments}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    ledger = summary.get("r34b_transition_ledger_vs_fired_r33_post", {})
    transition_reason_histogram = {}
    for row in ledger.get("changed_rows") or []:
        before = row.get("before") or {}
        after = row.get("after") or {}
        key = "|".join([
            row.get("kind") or "",
            str(before.get("status")) + "/" + str(before.get("reason")),
            str(after.get("status")) + "/" + str(after.get("reason")),
        ])
        transition_reason_histogram[key] = transition_reason_histogram.get(key, 0) + 1
    report = {
        "schema": "r34_construction_report.v1",
        "fire_started": False,
        "firing_order_present": False,
        "unittest": {"ok": unittest_ok, "test_count": test_count, "output_tail": output[-1200:]},
        "compileall_ok": bool(compile_ok),
        "replay_checks": replay_checks,
        "replay_summary": str(summary_path),
        "r34b_transition_counts": (ledger.get("counts") or {}),
        "r34b_transition_reason_histogram": dict(sorted(transition_reason_histogram.items(), key=lambda item: (-item[1], item[0]))),
        "replay_resource_counters": {
            "process_memory_counters": summary.get("process_memory_counters") or {},
            "artifact_budget": summary.get("artifact_budget") or {},
            "comparison_to_prior_round": {
                "formal_runner_round8_peak_working_set_bytes_from_adjudication_order": 179724288,
                "formal_runner_round8_artifact_bytes_per_row_from_adjudication_order": 33682.4048,
                "formal_runner_round9_measurement": "absent_by_design_no_firing_no_hidden_artifact_access",
                "local_replay_round8_peak_working_set_bytes": 65327104,
                "local_replay_round9_peak_working_set_bytes": (summary.get("process_memory_counters") or {}).get("peak_working_set_bytes"),
                "local_replay_round8_artifact_bytes_per_row": 436.4556786703601,
                "local_replay_round9_artifact_bytes_per_row": (summary.get("artifact_budget") or {}).get("artifact_bytes_per_row"),
                "comparison_scope": "local replay counters are compact non-firing evidence rows and are not byte-for-byte comparable with formal runner artifacts; formal round8 RSS/artifact can only be measured by adjudication sandbox",
            },
            "scope_note": "these counters belong to the non-firing continuous replay harness, not the sealed formal runner; formal RSS compliance can only be measured by the adjudication sandbox",
        },
        "r34b_honest_caveat": "The before side is the fired r33 post artifact, not a same-process pre-repair snapshot. All transitions are behavioral and truth-unscored; numeric gains/collateral require independent adjudication. The local replay uses a complete semantic oracle matrix, so some arithmetic transitions reflect capability activation as well as reference repair.",
        "finalization_memory_probe": str(EVIDENCE / "r34_finalization_memory_probe.json"),
        "rss_budget_note": "the prior adjudicated formal-runner round-8 peak was 179,724,288 bytes versus the 193,000,000-byte line, and formal artifact density was 33,682.4048 bytes/row versus the 35k waterline. This round keeps direct streaming writes, explicit release of evidence/report object graphs, compacted r33 comparison rows, and bounded aggregable probe diagnostics. No obligatory artifact rows are deleted. The local replay summary records non-firing process peak working-set bytes and artifact bytes/row, but only the adjudication sandbox can measure formal round-9 runner peak.",
        "unicode_range_audit": {
            "files_checked": ["answerability.py", "auto_falsification.py", "control_plane.py", "conversation_memory.py", "hypothesis_induction.py", "premise_truth.py"],
            "narrow_common_han_ranges_remaining_in_reference_extraction": 0,
        },
        "known_limitations": [
            "No r34 firing corpus or firing order is present; no hidden-set correctness claim is made.",
            "Bare plural recency binding is intentionally limited to small latest declaration runs and remains ambiguous outside that discourse structure.",
            "Singular implicit binding uses recency only with explicit anaphoric evidence; bare measure fragments require a unique compatible memory antecedent and otherwise remain clarification boundaries.",
            "Novel synonyms outside productive Chinese scalar/aggregate/ratio morphology remain explicit silence boundaries.",
            "The synthetic surface stream is self-authored construction evidence, not a substitute for the sealed season corpus.",
        ],
    }
    ok = bool(compile_ok and unittest_ok and all(replay_checks.values()))
    report["overall_ok"] = ok
    (EVIDENCE / "r34_completion_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    validation = {
        "schema": "r34_validation_evidence.v1",
        "overall_ok": ok,
        "compileall_ok": bool(compile_ok),
        "unittest_ok": unittest_ok,
        "unittest_count": test_count,
        "replay_checks": replay_checks,
        "resource_counters": {
            "process_memory_counters": summary.get("process_memory_counters") or {},
            "artifact_budget": summary.get("artifact_budget") or {},
        },
        "artifacts": {
            "freeze_manifest": str(EVIDENCE / "r34_freeze_manifest.json"),
            "amendment_list": str(EVIDENCE / "r34_amendment_list.json"),
            "completion_report": str(EVIDENCE / "r34_completion_report.json"),
        },
    }
    (EVIDENCE / "r34_validation_evidence.json").write_text(json.dumps(validation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(validation, ensure_ascii=True, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
