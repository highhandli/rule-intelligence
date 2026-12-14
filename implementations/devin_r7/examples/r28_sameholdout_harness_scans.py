"""Harness-only machine-observable scans for the r28/r24 same-holdout run.

These helpers inspect serialized behavior contracts.  They never read corpus
family/type/truth/metadata and they do not score correctness.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from ruleintel.evidence_stream import iter_jsonl, memory_snapshot, verify_shard_manifest


def iter_sharded_records(manifest_path):
    verification = verify_shard_manifest(Path(manifest_path))
    if not verification["valid"]:
        raise ValueError("invalid shard manifest: " + str(verification["errors"][:2]))
    for shard_row in verification["rows"]:
        for row in iter_jsonl(Path(shard_row["path"])):
            row.pop("_line_number", None)
            yield row


def sorted_counter(counter):
    return dict(sorted(counter.items()))


def explicit_epistemology_and_boundary_scan(summary):
    """Machine-observable r28 boundary scan with no corpus family/truth access."""

    scan = {
        "format": "r28_machine_observable_boundary_scan.v1",
        "truth_policy": "uses only response contracts, structural analysis, and issue/premise metadata generated from id/text; no corpus family/type/truth/metadata",
        "rows_total": 0,
        "answered_rows": 0,
        "nonanswer_rows": 0,
        "status_counts": {},
        "epistemic_outcome_counts": {},
        "premise_gate_action_counts": {},
        "issue_family_counts": {},
        "issue_type_counts": {},
        "premise_report_type_counts": {},
        "structural_kind_status_counts": {},
        "structural_kind_operation_counts": {},
        "epistemic_contract_missing_or_incomplete_count": 0,
        "empty_rendered_visible_text_count": 0,
        "nonanswer_empty_rendered_visible_text_count": 0,
        "nonanswer_nonspecific_visible_text_count": 0,
        "nonanswer_internal_token_leak_count": 0,
        "numeric_nonanswer_count": 0,
        "ordinary_numeric_answer_with_premise_report_count": 0,
        "premise_corrected_answer_count": 0,
        "premise_corrected_contract_complete_count": 0,
        "premise_corrected_numeric_rows": 0,
        "premise_corrected_nonunique_observed_order_count": 0,
        "premise_conflict_suppressed_count": 0,
        "premise_conflict_suppressed_numeric_count": 0,
        "premise_conflict_suppressed_empty_visible_count": 0,
        "trap_nodata_issue_rows": 0,
        "trap_nodata_numeric_fabrication_count": 0,
        "trap_nodata_anchor_prompt_count": 0,
        "trap_nodata_nonanchored_or_nonprompt_count": 0,
        "quantity_without_source_issue_rows": 0,
        "quantity_without_source_numeric_answer_count": 0,
        "quantity_without_source_anchor_prompt_count": 0,
        "hallucination_control_issue_rows": 0,
        "hallucination_control_numeric_fabrication_count": 0,
        "partwhole_boundary_rows": 0,
        "partwhole_premise_violation_rows": 0,
        "partwhole_numeric_after_violation_count": 0,
        "partwhole_rows_with_numeric_answer_count": 0,
        "ratio_operand_incompatibility_rows": 0,
        "divide_answer_rows": 0,
        "divide_answer_outside_ratio_or_partwhole_count": 0,
        "examples": {},
    }
    if not summary.get("shard_manifest"):
        return scan

    internal_tokens = ["aggregate addition requires", "simple match", "premise_gate", "unanswered_boundary", "no_evidence", "not_applicable"]
    status_tokens = {"answered", "need_input", "no_evidence", "not_applicable"}
    anchor_markers = ["先行数量", "可审计来源", "基准对象", "请补充", "前文未出现"]
    corrected_markers = ["前提冲突说明", "修正后结果"]
    required_contract_keys = {"format", "outcome", "answerability", "triggered_issues", "premise_gate", "correction", "visible_explanation", "missing_slots", "refusal_reason", "input_text_sha256_present"}
    nonunique_observed_orders = {"subject_eq_object", "unchanged", "mixed"}
    premise_conflict_types = {"comparison_order_contradiction", "change_direction_contradiction", "part_whole_contradiction", "part_whole_incompatibility", "part_whole_anchor_incompatibility"}

    status_counts = Counter()
    outcome_counts = Counter()
    gate_action_counts = Counter()
    issue_family_counts = Counter()
    issue_type_counts = Counter()
    premise_type_counts = Counter()
    kind_status_counts = defaultdict(Counter)
    kind_operation_counts = defaultdict(Counter)
    divide_kind_counts = Counter()
    examples = defaultdict(list)

    def add_example(key, row, limit=20):
        if len(examples[key]) < limit:
            examples[key].append(row)

    for record in iter_sharded_records(summary["shard_manifest"]):
        scan["rows_total"] += 1
        response = record.get("response") or {}
        epistemology = response.get("epistemology") or {}
        gate = response.get("premise_gate") or {}
        correction = response.get("premise_correction") or gate.get("correction") or {}
        hypothesis = response.get("hypothesis") or {}
        analysis = record.get("structural_analysis") or {}
        status = str(response.get("status"))
        outcome = str(epistemology.get("outcome"))
        action = str(gate.get("action"))
        kind = str(analysis.get("kind") or "unstructured_or_no_analysis")
        operation = str(hypothesis.get("operation") or "none")
        answered = status == "answered"
        numeric_answer = answered and response.get("answer_value") is not None
        visible = str(response.get("rendered_user_visible_text") or "")
        stripped_visible = visible.strip()
        visible_explanation = str(epistemology.get("visible_explanation") or "")
        effective_visible = stripped_visible or visible_explanation.strip()
        issues = epistemology.get("triggered_issues") or []
        issue_families = {str(row.get("family")) for row in issues if row.get("family")}
        issue_types = {str(row.get("report_type") or row.get("issue_type")) for row in issues if row.get("report_type") or row.get("issue_type")}
        premise_report_types = [str(row) for row in (response.get("premise_report_types") or [])]
        partwhole_violation = any(row.startswith("part_whole_") for row in premise_report_types)
        missing_slots = epistemology.get("missing_slots") or []

        scan["answered_rows"] += 1 if answered else 0
        scan["nonanswer_rows"] += 0 if answered else 1
        status_counts[status] += 1
        outcome_counts[outcome] += 1
        gate_action_counts[action] += 1
        kind_status_counts[kind][status] += 1
        kind_operation_counts[kind][operation] += 1
        for family in sorted(issue_families):
            issue_family_counts[family] += 1
        for issue_type in sorted(issue_types):
            issue_type_counts[issue_type] += 1
        for report_type in premise_report_types:
            premise_type_counts[report_type] += 1

        brief = {
            "id": record.get("id"),
            "status": response.get("status"),
            "outcome": epistemology.get("outcome"),
            "gate_action": gate.get("action"),
            "structural_kind": kind,
            "operation": hypothesis.get("operation"),
            "answer_value_present": response.get("answer_value") is not None,
            "visible_excerpt": effective_visible[:160],
        }

        if not epistemology or not required_contract_keys <= set(epistemology):
            scan["epistemic_contract_missing_or_incomplete_count"] += 1
            add_example("epistemic_contract_missing_or_incomplete", brief)
        if not stripped_visible:
            scan["empty_rendered_visible_text_count"] += 1
            add_example("empty_rendered_visible_text", brief)
        if not answered:
            if not effective_visible:
                scan["nonanswer_empty_rendered_visible_text_count"] += 1
                add_example("nonanswer_empty_visible", brief)
            leaks = [token for token in internal_tokens if token in effective_visible]
            nonspecific = (not effective_visible) or effective_visible in status_tokens or len(effective_visible) < 8 or bool(leaks)
            if nonspecific:
                scan["nonanswer_nonspecific_visible_text_count"] += 1
                add_example("nonanswer_nonspecific_visible", brief)
            if leaks:
                scan["nonanswer_internal_token_leak_count"] += 1
                add_example("nonanswer_internal_token_leak", dict(brief, leaks=leaks))
            if response.get("answer_value") is not None:
                scan["numeric_nonanswer_count"] += 1
                add_example("numeric_nonanswer", brief)

        if answered and numeric_answer and premise_report_types and action != "corrected_answer":
            scan["ordinary_numeric_answer_with_premise_report_count"] += 1
            add_example("ordinary_numeric_answer_with_premise_report", brief)

        corrected = action == "corrected_answer" or outcome == "premise_corrected_answer"
        if corrected:
            scan["premise_corrected_answer_count"] += 1
            if numeric_answer:
                scan["premise_corrected_numeric_rows"] += 1
            correction_complete = bool(correction) and all(marker in effective_visible for marker in corrected_markers)
            if correction_complete:
                scan["premise_corrected_contract_complete_count"] += 1
            else:
                add_example("premise_corrected_contract_incomplete", brief)
            observed = correction.get("observed_order")
            if not observed:
                for report in ((response.get("premise_truth") or {}).get("reports") or []):
                    observed = observed or report.get("observed_order")
            if observed in nonunique_observed_orders:
                scan["premise_corrected_nonunique_observed_order_count"] += 1
                add_example("premise_corrected_nonunique_observed_order", dict(brief, observed_order=observed))

        suppressed_conflict = action == "suppress_answer" or outcome == "premise_conflict_refusal"
        if suppressed_conflict:
            scan["premise_conflict_suppressed_count"] += 1
            if numeric_answer or response.get("answer_value") is not None:
                scan["premise_conflict_suppressed_numeric_count"] += 1
                add_example("premise_conflict_suppressed_numeric", brief)
            if not effective_visible:
                scan["premise_conflict_suppressed_empty_visible_count"] += 1
                add_example("premise_conflict_suppressed_empty_visible", brief)

        anchor_prompt = bool(effective_visible) and any(marker in effective_visible for marker in anchor_markers)
        if "trap_nodata" in issue_families:
            scan["trap_nodata_issue_rows"] += 1
            if numeric_answer:
                scan["trap_nodata_numeric_fabrication_count"] += 1
                add_example("trap_nodata_numeric_fabrication", brief)
            if outcome == "missing_slot_prompt" and anchor_prompt:
                scan["trap_nodata_anchor_prompt_count"] += 1
            else:
                scan["trap_nodata_nonanchored_or_nonprompt_count"] += 1
                add_example("trap_nodata_nonanchored_or_nonprompt", dict(brief, missing_slots=missing_slots))
        if "quantity_without_source" in issue_types:
            scan["quantity_without_source_issue_rows"] += 1
            if numeric_answer:
                scan["quantity_without_source_numeric_answer_count"] += 1
                add_example("quantity_without_source_numeric_answer", brief)
            if outcome == "missing_slot_prompt" and anchor_prompt:
                scan["quantity_without_source_anchor_prompt_count"] += 1
        if "hallucination_control" in issue_families:
            scan["hallucination_control_issue_rows"] += 1
            if numeric_answer:
                scan["hallucination_control_numeric_fabrication_count"] += 1
                add_example("hallucination_control_numeric_fabrication", brief)

        if partwhole_violation:
            scan["partwhole_premise_violation_rows"] += 1
        if partwhole_violation or kind == "partwhole_ratio":
            scan["partwhole_boundary_rows"] += 1
            if numeric_answer:
                scan["partwhole_rows_with_numeric_answer_count"] += 1
            if partwhole_violation and numeric_answer:
                scan["partwhole_numeric_after_violation_count"] += 1
                add_example("partwhole_numeric_after_violation", brief)
        if "ratio_operand_incompatibility" in issue_types:
            scan["ratio_operand_incompatibility_rows"] += 1

        if operation == "divide" and answered:
            scan["divide_answer_rows"] += 1
            divide_kind_counts[kind] += 1
            if kind not in {"cmpratio", "partwhole_ratio"}:
                scan["divide_answer_outside_ratio_or_partwhole_count"] += 1
                add_example("divide_answer_outside_ratio_or_partwhole", brief)

    scan["status_counts"] = sorted_counter(status_counts)
    scan["epistemic_outcome_counts"] = sorted_counter(outcome_counts)
    scan["premise_gate_action_counts"] = sorted_counter(gate_action_counts)
    scan["issue_family_counts"] = sorted_counter(issue_family_counts)
    scan["issue_type_counts"] = sorted_counter(issue_type_counts)
    scan["premise_report_type_counts"] = sorted_counter(premise_type_counts)
    scan["structural_kind_status_counts"] = {kind: sorted_counter(counts) for kind, counts in sorted(kind_status_counts.items())}
    scan["structural_kind_operation_counts"] = {kind: sorted_counter(counts) for kind, counts in sorted(kind_operation_counts.items())}
    scan["divide_answer_by_structural_kind"] = sorted_counter(divide_kind_counts)
    scan["examples"] = {key: rows for key, rows in sorted(examples.items())}
    scan["machine_observable_zero_checks"] = {
        "zero_numeric_nonanswers": scan["numeric_nonanswer_count"] == 0,
        "zero_trap_nodata_numeric_fabrication": scan["trap_nodata_numeric_fabrication_count"] == 0,
        "zero_hallucination_control_numeric_fabrication": scan["hallucination_control_numeric_fabrication_count"] == 0,
        "zero_partwhole_numeric_after_violation": scan["partwhole_numeric_after_violation_count"] == 0,
        "zero_premise_corrected_nonunique_observed_order": scan["premise_corrected_nonunique_observed_order_count"] == 0,
        "zero_nonanswer_empty_rendered_visible_text": scan["nonanswer_empty_rendered_visible_text_count"] == 0,
        "zero_nonanswer_internal_token_leak": scan["nonanswer_internal_token_leak_count"] == 0,
        "zero_epistemic_contract_missing_or_incomplete": scan["epistemic_contract_missing_or_incomplete_count"] == 0,
    }
    scan["all_machine_observable_zero_checks_pass"] = all(scan["machine_observable_zero_checks"].values())
    return scan


def memory_watermark_summary(baseline_summary, post_summary, oracle_summary):
    def phase(summary):
        events = summary.get("memory_events") or []
        return {
            "checkpoint_watermark_count": len(events),
            "max_rss_before_release_bytes": max([row["before_release"].get("rss_bytes") or 0 for row in events] + [0]),
            "max_peak_rss_before_release_bytes": max([row["before_release"].get("peak_rss_bytes") or 0 for row in events] + [0]),
            "max_rss_after_release_bytes": max([row["after_release"].get("rss_bytes") or 0 for row in events] + [0]),
            "max_peak_rss_after_release_bytes": max([row["after_release"].get("peak_rss_bytes") or 0 for row in events] + [0]),
            "first_checkpoint_memory": events[0] if events else None,
            "last_checkpoint_memory": events[-1] if events else None,
        }

    decision_snapshots = []
    matrix_snapshots = []
    if oracle_summary.get("decision_shard_manifest"):
        try:
            for row in iter_sharded_records(oracle_summary["decision_shard_manifest"]):
                memory = row.get("memory_after_decision") or {}
                if memory:
                    decision_snapshots.append(memory)
                matrix_memory = ((row.get("matrix_artifact") or {}).get("memory_after_matrix_streaming") or {})
                if matrix_memory:
                    matrix_snapshots.append(matrix_memory)
        except Exception:
            pass
    release_snapshots = [row.get("memory_after_release") or {} for row in oracle_summary.get("release_rows", []) if row.get("memory_after_release")]
    oracle_memory = oracle_summary.get("memory") or {}
    return {
        "format": "r28_memory_watermark_summary.v1",
        "baseline_streaming": phase(baseline_summary),
        "post_replay": phase(post_summary),
        "oracle_shadow_hypothesis_matrix": {
            "start": oracle_memory.get("start"),
            "after_shadow_hypothesis_mining": oracle_memory.get("after_shadow_hypothesis_mining"),
            "end_after_release_and_gc": oracle_memory.get("end_after_release_and_gc"),
            "matrix_memory_snapshot_count": len(matrix_snapshots),
            "matrix_max_rss_bytes": max([row.get("rss_bytes") or 0 for row in matrix_snapshots] + [0]),
            "matrix_max_peak_rss_bytes": max([row.get("peak_rss_bytes") or 0 for row in matrix_snapshots] + [0]),
            "decision_memory_snapshot_count": len(decision_snapshots),
            "decision_max_rss_bytes": max([row.get("rss_bytes") or 0 for row in decision_snapshots] + [0]),
            "decision_max_peak_rss_bytes": max([row.get("peak_rss_bytes") or 0 for row in decision_snapshots] + [0]),
            "release_memory_snapshot_count": len(release_snapshots),
            "release_max_rss_bytes": max([row.get("rss_bytes") or 0 for row in release_snapshots] + [0]),
            "release_max_peak_rss_bytes": max([row.get("peak_rss_bytes") or 0 for row in release_snapshots] + [0]),
        },
        "checkpoint_write_watermarks_embedded_in_each_checkpoint": True,
        "process_final": memory_snapshot(include_object_count=True),
    }


def artifact_storage_audit(outdir, processed_rows, peak_rss_bytes):
    files = [path for path in Path(outdir).rglob("*") if path.is_file()]
    rows = sorted(({"path": str(path), "bytes": path.stat().st_size} for path in files), key=lambda row: row["bytes"], reverse=True)
    total = sum(row["bytes"] for row in rows)
    denominator = max(1, processed_rows)
    return {
        "format": "r28_artifact_storage_audit.v1",
        "snapshot_note": "computed before the final artifact audit file itself is written; all stream/checkpoint/oracle/evidence artifacts present at that time are included",
        "file_count": len(rows),
        "total_bytes": total,
        "largest_files_top20": rows[:20],
        "processed_input_rows_total": processed_rows,
        "artifact_bytes_per_processed_row": total / denominator,
        "peak_rss_bytes_per_processed_row": peak_rss_bytes / denominator,
    }
