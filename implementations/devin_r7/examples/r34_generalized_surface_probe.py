"""r34 generalized terminal/comparative/partwhole surface-family probe; non-firing."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService, structural_relation_analysis
from ruleintel.premise_truth import ComparisonSemanticsExtractor

spec = importlib.util.spec_from_file_location("replay", ROOT / "examples/r34_full_session_replay.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)
specr = importlib.util.spec_from_file_location("r24", ROOT / "examples/r24_holdout_5000_cold_test.py")
r24 = importlib.util.module_from_spec(specr)
specr.loader.exec_module(r24)

system, _, _ = replay.combined_oracle_system()
cmp_system, graph, controller, proposals = prepare_induction_from_texts([
    "旗绳3米，晾衣绳2米，旗绳比晾衣绳长多少",
    "罐头750克，包装袋600克，罐头比包装袋重多少",
])
for proposal in proposals:
    desired = r24.desired_hypothesis(proposal)
    if not desired:
        continue
    matches = [
        item for item in proposal.payload["hypothesis_space"]
        if item["operation"] == desired["operation"] and item["scale"] == 1
        and item.get("left") == desired.get("left") and item.get("right") == desired.get("right")
    ]
    if len(matches) == 1:
        OracleSelectionService(graph).select(proposal.proposal_id, matches[0]["hypothesis_id"], "r34-generalized-surface-probe")
cmp_system.new_session()
extractor = ComparisonSemanticsExtractor()


def numeric_equal(actual, expected):
    if actual is None or expected is None:
        return actual is expected
    return abs(float(actual) - float(expected)) <= 1e-9


# system: base=combined oracle, cmp=comparative-trained oracle.
CASES = [
    ("endpoint_zhongliao_jiao_positive", "base", "水位开场10米，先上升2米，再下降1米，终了较开场上升多少", "numeric", 1, "change_sequence_net", {}),
    ("endpoint_jiewei_bi_positive", "base", "水位一开始10米，先上升2米，再下降1米，结尾比一开始上升了多少", "numeric", 1, "change_sequence_net", {}),
    ("endpoint_daotoulai_xiangjiao_positive", "base", "水位最初10米，先上升2米，再下降1米，到头来相较最初上升多少", "numeric", 1, "change_sequence_net", {}),
    ("endpoint_shoushu_jiao_positive", "base", "水位起始10米，先上升2米，再下降1米，收束时较起始上升多少", "numeric", 1, "change_sequence_net", {}),
    ("endpoint_xianzai_bijiao_positive", "base", "水位原来10米，先上升2米，再下降1米，现在比较原来上升多少", "numeric", 1, "change_sequence_net", {}),
    ("endpoint_dangqian_bi_positive", "base", "水位初始10米，先上升2米，再下降1米，当前比初始上升多少", "numeric", 1, "change_sequence_net", {}),
    ("endpoint_zero_terminal_suppression", "base", "水位开场10米，先上升2米，再下降2米，终了较开场上升多少", "reject", None, "change_sequence_net", {"gate": "suppress_answer"}),
    ("endpoint_negative_terminal_suppression", "base", "水位一开始10米，先上升1米，再下降2米，结尾比一开始上升了多少", "reject", None, "change_sequence_net", {"gate": "suppress_answer"}),
    ("endpoint_zero_wide_marker_suppression", "base", "水位最初10米，先上升2米，再下降2米，到头来相较最初上升多少", "reject", None, "change_sequence_net", {"gate": "suppress_answer"}),
    ("ordinary_final_zhongliao_control", "base", "水位开场10米，先上升2米，再下降1米，终了是多少", "numeric", 11, "change_sequence_final_state", {}),
    ("ordinary_final_shoushu_control", "base", "水位起始10米，先上升2米，再下降1米，收束时是多少", "numeric", 11, "change_sequence_final_state", {}),
    ("compact_false_direction_jiao", "cmp", "给出甲深度8米，与乙深度5米，甲较乙浅多少", "reject", None, "cmpdiff", {"gate": "suppress_answer", "gate_reason": "comparison_order_contradiction"}),
    ("compact_false_direction_xiangjiao", "cmp", "给出甲深度8米，与乙深度5米，甲相较乙浅多少", "reject", None, "cmpdiff", {"gate": "suppress_answer", "gate_reason": "comparison_order_contradiction"}),
    ("compact_false_direction_bi", "cmp", "给出甲深度8米，与乙深度5米，甲比乙浅多少", "reject", None, "cmpdiff", {"gate": "suppress_answer", "gate_reason": "comparison_order_contradiction"}),
    ("compact_valid_direction_jiao", "cmp", "给出甲深度5米，与乙深度8米，甲较乙浅多少", "numeric", 3, "cmpdiff", {}),
    ("compact_valid_direction_xiangjiao", "cmp", "给出甲深度5米，与乙深度8米，甲相较乙浅多少", "numeric", 3, "cmpdiff", {}),
    ("compact_valid_direction_bi", "cmp", "给出甲深度5米，与乙深度8米，甲比乙浅多少", "numeric", 3, "cmpdiff", {}),
    ("compact_false_direction_short", "cmp", "给出甲长度8米，与乙长度5米，甲较乙短多少", "reject", None, "cmpdiff", {"gate": "suppress_answer", "gate_reason": "comparison_order_contradiction"}),
    ("compact_valid_direction_short", "cmp", "给出甲长度5米，与乙长度8米，甲较乙短多少", "numeric", 3, "cmpdiff", {}),
    ("compact_false_direction_low", "cmp", "给出甲高度8米，与乙高度5米，甲相较乙低多少", "reject", None, "cmpdiff", {"gate": "suppress_answer", "gate_reason": "comparison_order_contradiction"}),
    ("compact_valid_direction_low", "cmp", "给出甲高度5米，与乙高度8米，甲相较乙低多少", "numeric", 3, "cmpdiff", {}),
    ("compact_false_direction_small", "cmp", "给出甲体量8米，与乙体量5米，甲比乙小多少", "reject", None, "cmpdiff", {"gate": "suppress_answer", "gate_reason": "comparison_order_contradiction"}),
    ("compact_valid_direction_small", "cmp", "给出甲体量5米，与乙体量8米，甲比乙小多少", "numeric", 3, "cmpdiff", {}),
    ("compact_false_positive_deep", "cmp", "给出甲深度5米，与乙深度8米，甲较乙深多少", "reject", None, "cmpdiff", {"gate": "suppress_answer", "gate_reason": "comparison_order_contradiction"}),
    ("compact_valid_positive_deep", "cmp", "给出甲深度8米，与乙深度5米，甲较乙深多少", "numeric", 3, "cmpdiff", {}),
    ("undirected_diff_control", "base", "甲4米，乙9米，二者相差多少", "numeric", 5, "difference_magnitude", {}),
    ("aggregate_violation_heji_lushui", "base", "已知玄库合计5升，卤水计8升；卤水相当于玄库的百分之几", "reject", None, "partwhole_ratio", {"gate": "suppress_answer", "gate_reason": "part_whole_contradiction", "partwhole": True}),
    ("aggregate_violation_gongji_chenzha", "base", "已知玄库共计5升，沉渣计8升；沉渣相当于玄库的百分之几", "reject", None, "partwhole_ratio", {"gate": "suppress_answer", "gate_reason": "part_whole_contradiction", "partwhole": True}),
    ("aggregate_violation_quanliang_yexin", "base", "已知玄库全量5升，液芯计8升；液芯相当于玄库的百分之几", "reject", None, "partwhole_ratio", {"gate": "suppress_answer", "gate_reason": "part_whole_contradiction", "partwhole": True}),
    ("aggregate_violation_zongliang_jingjiang", "base", "已知玄库总量5升，净浆计8升；净浆相当于玄库的百分之几", "reject", None, "partwhole_ratio", {"gate": "suppress_answer", "gate_reason": "part_whole_contradiction", "partwhole": True}),
    ("aggregate_positive_arbitrary_content_a", "base", "已知玄库合计8升，卤水计5升；卤水相当于玄库的百分之几", "numeric", 0.625, "partwhole_ratio", {"partwhole": True}),
    ("aggregate_positive_arbitrary_content_b", "base", "已知玄库共计16升，沉渣计4升；沉渣相当于玄库的百分之几", "numeric", 0.25, "partwhole_ratio", {"partwhole": True}),
    ("aggregate_violation_zonge_cost", "base", "已知玄账总额5元，运费计8元；运费相当于玄账的百分之几", "reject", None, "partwhole_ratio", {"gate": "suppress_answer", "gate_reason": "part_whole_contradiction", "partwhole": True}),
    ("aggregate_positive_zonge_cost", "base", "已知玄账总额20元，运费计5元；运费相当于玄账的百分之几", "numeric", 0.25, "partwhole_ratio", {"partwhole": True}),
    ("pure_ratio_no_aggregate_control", "base", "玄库8升，卤水5升，卤水相当于玄库的百分之几", "numeric", 0.625, "cmpratio", {"no_partwhole": True}),
    ("aggregate_violation_part_anaphor", "base", "已知玄库合计5升，卤水计8升；该部分相当于玄库的百分之几", "reject", None, "partwhole_ratio", {"gate": "suppress_answer", "gate_reason": "part_whole_contradiction", "partwhole": True}),
    ("positive_partwhole_content_anaphor_ratio", "base", "已知玄库合计20升，卤水计5升；该部分相当于玄库的百分之几", "numeric", 0.25, "partwhole_ratio", {"partwhole": True}),
    ("positive_partwhole_content_anaphor_share", "base", "已知玄库合计20升，卤水计5升；该部分占整体的多少", "numeric", 0.25, "partwhole_ratio", {"partwhole": True}),
    ("ambiguous_part_anaphor_no_numeric", "base", "已知玄库合计20升，卤水计5升，净水计4升，该部分占整体的多少", "reject", None, None, {}),
    ("positive_partwhole_quanliang_target_part", "base", "已知玄库全量20升，目标部分计5升；目标部分相当于玄库的百分之几", "numeric", 0.25, "partwhole_ratio", {"partwhole": True}),
    ("positive_partwhole_zongliang_zixiang", "base", "已知玄库总量20升，子项计5升；子项占玄库的多少", "numeric", 0.25, "partwhole_ratio", {"partwhole": True}),
    ("positive_partwhole_qizhong_constituent", "base", "玄库共计20升，其中构成部分5升，该部分占整体的多少", "numeric", 0.25, "partwhole_ratio", {"partwhole": True}),
    ("positive_partwhole_zhengti_local", "base", "玄库整体20升，局部计5升，局部占玄库的多少", "numeric", 0.25, "partwhole_ratio", {"partwhole": True}),
    ("positive_partwhole_indefinite_part", "base", "玄库总量20升，一部分计5升，该部分占整体的多少", "numeric", 0.25, "partwhole_ratio", {"partwhole": True}),
    ("unresolved_part_reference_control", "base", "水箱共8升，原液5升，液体在水箱中占多少", "reject", None, "ratio", {"no_partwhole": True}),
]


def run_case(label, system_name, text, outcome, expected, kind, extra):
    active = cmp_system if system_name == "cmp" else system
    analysis = structural_relation_analysis(text) or {}
    semantics = extractor.extract(text)
    response = active.ask(text)
    result = response.payload.get("result")
    gate = (response.epistemology or {}).get("premise_gate") or {}
    outcome_ok = response.status.value == "answered" and numeric_equal(result, expected) if outcome == "numeric" else result is None
    checks = {
        "outcome_ok": bool(outcome_ok),
        "kind_ok": analysis.get("kind") == kind,
    }
    if extra.get("gate"):
        checks["gate_ok"] = gate.get("action") == extra["gate"]
    if extra.get("gate_reason"):
        checks["gate_reason_ok"] = extra["gate_reason"] in (gate.get("blocking_reason") or "")
    if extra.get("partwhole"):
        checks["partwhole_assertion_present"] = bool(semantics.part_whole_assertions)
    if extra.get("no_partwhole"):
        checks["partwhole_assertion_absent"] = not semantics.part_whole_assertions
    ok = all(checks.values())
    row = {
        "label": label,
        "input": text,
        "system": system_name,
        "structural_kind": analysis.get("kind"),
        "status": response.status.value,
        "result": result,
        "reason": response.reason,
        "premise_gate": gate,
        "partwhole_assertions": [
            {"part": item.part, "whole": item.whole, "part_value": item.part_value, "whole_value": item.whole_value, "evidence": item.evidence}
            for item in semantics.part_whole_assertions
        ],
        "expected": {"outcome": outcome, "result": expected, "kind": kind, **extra},
        "checks": checks,
        "ok": ok,
    }
    active.new_session()
    return row


rows = [run_case(*case) for case in CASES]

before_rows = {"tol-row": {"status": "answered", "reason": "", "result": 0.1 + 0.2, "rule_id": "tolerance-fixture"}}
after_rows = [{"id": "tol-row", "turn": 1, "status": "answered", "reason": "", "result": 0.3, "rule_id": "tolerance-fixture"}]
tolerance_ledger = replay.transition_ledger(after_rows, before_rows)
tolerance_check = {
    "fixture_delta": abs((0.1 + 0.2) - 0.3),
    "classification_counts": tolerance_ledger.get("counts") or {},
    "numeric_value_changed_count": (tolerance_ledger.get("counts") or {}).get("numeric_value_changed_requires_independent_adjudication", 0),
    "ok": (tolerance_ledger.get("counts") or {}).get("unchanged") == 1 and not (tolerance_ledger.get("counts") or {}).get("numeric_value_changed_requires_independent_adjudication"),
}

report = {
    "fire_started": False,
    "case_count": len(rows),
    "cases": rows,
    "numeric_transition_tolerance_check": tolerance_check,
    "all_green": all(row["ok"] for row in rows) and tolerance_check["ok"],
}
path = ROOT / "evidence/r34_generalized_surface_probe.json"
path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"all_green": report["all_green"], "case_count": len(rows), "failed": [row["label"] for row in rows if not row["ok"]], "tolerance_ok": tolerance_check["ok"]}, ensure_ascii=True))
