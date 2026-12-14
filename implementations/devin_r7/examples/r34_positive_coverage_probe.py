"""r34 positive-coverage surface-family probe; non-firing.

Covers generalized positive structure formation ordered after devin7:
whole/part binding, inline multi-measurement sums, compact ratio interrogatives,
and compact memory recall.  All rows are synthetic local construction inputs;
no hidden corpus, truth, or adjudication artifact is read.
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ruleintel.hypothesis_induction import structural_relation_analysis
from ruleintel.premise_truth import ComparisonSemanticsExtractor
from ruleintel.system import RuleIntelligenceSystem

spec = importlib.util.spec_from_file_location("replay", ROOT / "examples/r34_full_session_replay.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)
base_system, _, _ = replay.combined_oracle_system()
extractor = ComparisonSemanticsExtractor()


def numeric_equal(actual, expected):
    if actual is None or expected is None:
        return actual is expected
    return abs(float(actual) - float(expected)) <= 1e-9


# label, text, outcome, expected, expected structural kind, setup declarations, extra checks
CASES = [
    # Generalized whole/part role binding: whole-first, part-first, inside frames, and 占去.
    ("pw_quanliang_compact_positive", "已知玄库全量计20升，其一局部只有5升，局部相当于全量的几分之几", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_zongedu_occupy_positive", "玄账总额度为20元，目标部分占去5元，目标部分占玄账比重是多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_inside_part_first_positive", "玄库里面局部为5升，全量为20升，局部占全量的几分之几", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_inside_declared_part_first_positive", "局部为5升，玄库里面全量为20升，局部占玄库的几分之几", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_plain_part_first_positive", "局部为5升，全量为20升，局部占全量的几分之几", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_inside_whole_first_positive", "玄库里面全量为20升，局部为5升，局部占全量的几分之几", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_gongji_constituent_positive", "已知玄库共计20升，其一构成部分只有5升，构成部分占整体比重是多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_integral_target_positive", "玄库整体为20升，目标部分只有5升，目标部分占玄库的比重是多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_percent_share_positive", "玄库全量为20升，局部为5升，局部相当于全量的百分之几", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_compact_percent_positive", "玄库全量20升，局部5升，局部占全量百分之几", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_qizhong_content_positive", "玄库全量20升，其中卤水计5升，卤水占玄库比重是多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_direct_part_role_positive", "玄库全量20升，该部分为5升，该部分占玄库多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_target_share_compact_whole_first", "珞库合计20升，目标部分为5升，目标部分占比是多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_target_share_compact_part_first", "目标部分为5升，珞库合计20升，目标部分占比是多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_target_share_compact_violation_whole_first", "珞库合计20升，目标部分为25升，目标部分占比是多少", "reject", None, "partwhole_ratio", (), {"partwhole": True, "gate": "suppress_answer"}),
    ("pw_target_share_compact_violation_part_first", "目标部分为25升，珞库合计20升，目标部分占比是多少", "reject", None, "partwhole_ratio", (), {"partwhole": True, "gate": "suppress_answer"}),
    ("pw_indefinite_occupy_total_share_whole_first", "霁账总额度20元；某个子项占去5元，子项在总额中的比重是多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_indefinite_occupy_total_share_part_first", "某个子项占去5元，霁账总额度20元，子项在总额中的比重是多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_indefinite_occupy_total_share_violation_whole_first", "霁账总额度20元；某个子项占去25元，子项在总额中的比重是多少", "reject", None, "partwhole_ratio", (), {"partwhole": True, "gate": "suppress_answer"}),
    ("pw_indefinite_occupy_total_share_violation_part_first", "某个子项占去25元，霁账总额度20元，子项在总额中的比重是多少", "reject", None, "partwhole_ratio", (), {"partwhole": True, "gate": "suppress_answer"}),
    ("pw_occupy_without_whole_control", "某个子项占去5元，子项在总额中的比重是多少", "reject", None, None, (), {"no_partwhole": True}),
    ("pw_occupy_part_first_positive", "子项占去5升，玄库全量20升，子项占玄库的多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_occupy_whole_first_positive", "玄库全量20升，子项占去5升，子项占玄库的多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_occupy_arbitrary_content_anaphor", "玄库全量20升，卤水占去5升，该部分占玄库的多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_occupy_arbitrary_content_violation", "玄库全量20升，卤水占去25升，该部分占玄库的多少", "reject", None, "partwhole_ratio", (), {"partwhole": True, "gate": "suppress_answer"}),
    ("pw_indefinite_child_positive", "已知玄库合计20升，某个子项计5升，某个子项占玄库比重是多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_constituent_integral_positive", "玄库总量20升，构成部分为5升，构成部分占整体的多少", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("pw_inside_violation_control", "玄库里面局部为25升，全量为20升，局部占全量的几分之几", "reject", None, "partwhole_ratio", (), {"partwhole": True, "gate": "suppress_answer"}),
    ("pw_occupy_violation_control", "玄库全量20升，子项占去25升，子项占玄库的多少", "reject", None, "partwhole_ratio", (), {"partwhole": True, "gate": "suppress_answer"}),
    ("pw_unresolved_roles_control", "玄库20升，液体5升，液体占多少", "reject", None, None, (), {"no_partwhole": True}),
    ("pw_pure_ratio_no_aggregate_control", "玄库20升，卤水5升，卤水相当于玄库的几分之几", "numeric", 0.25, "cmpratio", (), {"no_partwhole": True}),

    # Inline multi-measurement aggregate sums, including mixed units and negative controls.
    ("sum_measurement_verbs_jiwei_jizuo_quzhi", "甲长度记为2米，乙长度计作3米，丙长度取值4米，求它们的总和", "numeric", 9, "aggregate_sum", (), {}),
    ("sum_measurement_verbs_cede_liangchu_liangde", "甲杆测得2米，乙杆量出来是3米，丙杆量得4米，汇总起来是多少", "numeric", 9, "aggregate_sum", (), {}),
    ("sum_measurement_verbs_copolymeric", "甲绳为2米，乙绳3米，丙绳计作4米，合计多少", "numeric", 9, "aggregate_sum", (), {}),
    ("sum_mixed_units_canonicalized", "甲长度记为200厘米，乙长度计作1米，丙长度取值50厘米，求它们的总和", "numeric", 3.5, "aggregate_sum", (), {"unit": "米"}),
    ("sum_four_operands_mixed_verbs", "甲长度测得2米，乙长度量得3米，丙长度计作4米，丁长度取值1米，求它们的总和", "numeric", 10, "aggregate_sum", (), {}),
    ("sum_volume_mixed_units", "甲瓶容积记为2升，乙瓶容积计作500毫升，丙瓶容积取值300毫升，汇总起来是多少", "numeric", 2.8, "aggregate_sum", (), {"unit": "升"}),
    ("sum_mass_mixed_units", "甲袋重量测得2000克，乙袋重量量得1千克，求它们的总和", "numeric", 3, "aggregate_sum", (), {"unit": "kg"}),
    ("sum_measure_record_verb_variants", "甲长度测量为2米，乙长度记录为3米，丙长度测得为4米，求它们的总和", "numeric", 9, "aggregate_sum", (), {}),
    ("sum_decimal_positive", "甲长度记为1.5米，乙长度计作2.25米，求它们的总和", "numeric", 3.75, "aggregate_sum", (), {}),
    ("sum_dimension_mismatch_control", "甲长度记为2米，乙重量计作3千克，求它们的总和", "reject", None, "heterogeneous_aggregate", (), {}),
    ("sum_measure_mismatch_control", "甲长度2米，乙宽度3米，求它们的总和", "reject", None, "heterogeneous_aggregate", (), {}),
    ("sum_unmeasured_compatible_entities_control", "甲绳2米，乙绳3米，丙绳4米，求它们的总和", "numeric", 9, "aggregate_sum", (), {}),

    # Ultra-compact ratio interrogatives.  Presentation order is an explicit audit convention.
    ("ratio_wen_beishu", "甲管8米，乙管4米，问倍数", "numeric", 2, "cmpratio", (), {"binding_basis": "auditable_presentation_order"}),
    ("ratio_beishu_relation", "甲管8米，乙管4米，倍数关系如何", "numeric", 2, "cmpratio", (), {"binding_basis": "auditable_presentation_order"}),
    ("ratio_shi_jibei", "甲管8米，乙管4米，是几倍", "numeric", 2, "cmpratio", (), {"binding_basis": "auditable_presentation_order"}),
    ("ratio_reverse_presentation_order_audit", "乙管4米，甲管8米，问倍数", "numeric", 0.5, "cmpratio", (), {"binding_basis": "auditable_presentation_order"}),
    ("ratio_relation_zenyang_variant", "甲管8米，乙管4米，倍数关系怎样", "numeric", 2, "cmpratio", (), {"binding_basis": "auditable_presentation_order"}),
    ("ratio_explicit_measure_nouns", "甲管长度8米，乙管长度4米，问倍数", "numeric", 2, "cmpratio", (), {"binding_basis": "auditable_presentation_order"}),
    ("ratio_volume_measurements", "甲瓶容积8升，乙瓶容积4升，倍数关系如何", "numeric", 2, "cmpratio", (), {"binding_basis": "auditable_presentation_order"}),
    ("ratio_does_not_absorb_partwhole_share", "已知玄库全量20升，局部5升，局部占全量的几分之几", "numeric", 0.25, "partwhole_ratio", (), {"partwhole": True}),
    ("ratio_one_operand_unresolved_control", "甲管8米，问倍数", "reject", None, None, (), {}),
    ("ratio_incompatible_dimension_control", "甲管8米，乙袋4千克，问倍数", "reject", None, None, (), {}),

    # Compact memory recall with prior-report cue, no-fact honesty, and conflict/ wrong-measure controls.
    ("recall_possessive_prior_report", "你还记得玄杆的长度吗，先前报过的那个", "numeric", 7, None, ("玄杆的长度为7米",), {"memory": True}),
    ("recall_compact_prior_report", "你还记得玄杆长度吗，之前报过的那个", "numeric", 7, None, ("玄杆长度7米",), {"memory": True}),
    ("recall_no_fact_control", "你还记得癸杆的长度吗，先前报过的那个", "reject", None, None, (), {"memory_guard": True}),
    ("recall_conflicting_facts_control", "你还记得玄杆的长度吗，先前报过的那个", "numeric", 8, None, ("玄杆的长度为7米", "玄杆的长度为8米"), {"memory": True, "memory_conflict_latest": True}),
    ("recall_explicit_update_control", "你还记得玄杆的长度吗，先前报过的那个", "numeric", 8, None, ("玄杆的长度为7米", "玄杆的长度更新为8米"), {"memory": True, "memory_conflict_latest": True}),
    ("recall_qianshu_variant", "你还记得玄杆的长度吗，前述那个", "numeric", 7, None, ("玄杆的长度为7米",), {"memory": True}),
    ("recall_tiguo_variant", "你还记得玄杆的长度吗，之前提过的那个", "numeric", 7, None, ("玄杆的长度为7米",), {"memory": True}),
    ("recall_wrong_measure_control", "你还记得玄杆的重量吗，先前报过的那个", "reject", None, None, ("玄杆的长度为7米",), {"memory_guard": True}),
]


def run_case(label, text, outcome, expected, kind, setup, extra):
    system = base_system
    for declaration in setup:
        system.ask(declaration)
    analysis = structural_relation_analysis(text) or {}
    semantics = extractor.extract(text)
    response = system.ask(text)
    result = response.payload.get("result")
    gate = (response.epistemology or {}).get("premise_gate") or {}
    outcome_ok = response.status.value == "answered" and numeric_equal(result, expected) if outcome == "numeric" else result is None
    checks = {"outcome_ok": bool(outcome_ok)}
    if kind is not None:
        checks["kind_ok"] = analysis.get("kind") == kind
    if extra.get("unit"):
        checks["unit_ok"] = response.payload.get("unit") == extra["unit"]
    if extra.get("gate"):
        checks["gate_ok"] = gate.get("action") == extra["gate"]
    if extra.get("partwhole"):
        checks["partwhole_assertion_present"] = bool(semantics.part_whole_assertions)
    if extra.get("no_partwhole"):
        checks["partwhole_assertion_absent"] = not semantics.part_whole_assertions
    if extra.get("binding_basis"):
        checks["binding_basis_ok"] = extra["binding_basis"] in str((analysis.get("evidence") or {}).get("ratio_binding_basis", ""))
    if extra.get("memory"):
        chain = response.payload.get("reference_resolution_chain") or []
        checks["memory_chain_ok"] = response.domain == "conversation_memory" and len(chain) == 1
    if extra.get("memory_conflict_latest"):
        chain = response.payload.get("reference_resolution_chain") or []
        checks["memory_conflict_latest_ok"] = bool(chain) and chain[0].get("conflict_policy") == "latest_value_wins" and bool(chain[0].get("superseded"))
    if extra.get("memory_guard"):
        checks["memory_guard_ok"] = response.domain == "conversation_memory" and result is None
    ok = all(checks.values())
    row = {
        "label": label,
        "input": text,
        "setup": list(setup),
        "structural_kind": analysis.get("kind"),
        "structural_evidence": analysis.get("evidence") or {},
        "status": response.status.value,
        "domain": response.domain,
        "result": result,
        "unit": response.payload.get("unit"),
        "reason": response.reason,
        "reference_resolution_chain": response.payload.get("reference_resolution_chain") or [],
        "premise_gate": gate,
        "partwhole_assertions": [
            {"part": item.part, "whole": item.whole, "part_value": item.part_value, "whole_value": item.whole_value, "evidence": item.evidence}
            for item in semantics.part_whole_assertions
        ],
        "expected": {"outcome": outcome, "result": expected, "kind": kind, **extra},
        "checks": checks,
        "ok": ok,
    }
    system.new_session()
    return row


rows = [run_case(*case) for case in CASES]
report = {
    "fire_started": False,
    "case_count": len(rows),
    "families": {
        "partwhole": sum(1 for row in rows if row["label"].startswith("pw_")),
        "inline_multi_measurement_sum": sum(1 for row in rows if row["label"].startswith("sum_")),
        "compact_ratio": sum(1 for row in rows if row["label"].startswith("ratio_")),
        "compact_memory_recall": sum(1 for row in rows if row["label"].startswith("recall_")),
    },
    "cases": rows,
    "all_green": all(row["ok"] for row in rows),
}
path = ROOT / "evidence/r34_positive_coverage_probe.json"
path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"all_green": report["all_green"], "case_count": len(rows), "failed": [row["label"] for row in rows if not row["ok"]]}, ensure_ascii=True))
