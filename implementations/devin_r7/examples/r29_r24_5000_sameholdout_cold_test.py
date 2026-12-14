"""r29 frozen implementation on the sealed r24-5000 same-holdout stream.

This harness is evidence instrumentation only.  It reads only corpus ``id`` and
``text`` fields.  Its architectural difference from r24 is that evidence rows
and oracle matrix rows are JSONL-shard resident, checkpoints are increments,
and oracle detail is released before post-approval replay.
"""
from collections import Counter, defaultdict
from dataclasses import asdict, replace
import gc
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import sys
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ruleintel.evidence_stream import (
    EvidenceStageError,
    JsonlShardWriter,
    MemoryBudget,
    PhaseEvidenceRecorder,
    combined_state_summary,
    hash_json_items,
    iter_jsonl,
    json_safe,
    memory_snapshot,
    sha256_file,
    verify_checkpoint_manifest,
    verify_shard_manifest,
    write_json,
    write_json_direct,
)
from ruleintel.hypothesis_experiment import build_system
from ruleintel.hypothesis_induction import (
    HypothesisInducer,
    OracleSelectionService,
    extract_numeric_slots,
    iter_hypothesis_review_matrix,
    mine_relation_shapes,
    relation_shape,
    structural_relation_analysis,
    target_key,
)
from ruleintel.oracle_release import (
    compact_gate_approval_records,
    compact_matrix_citation,
    oracle_residency_audit,
    release_proposal_oracle_details,
)
from ruleintel.units import UnitConversionResolver, canonical_unit_key
from r28_sameholdout_harness_scans import artifact_storage_audit, explicit_epistemology_and_boundary_scan, memory_watermark_summary
from r28_structural_audit_scans import post_expansion_provenance_audit, rule_lifecycle_structural_summary, structural_audit_bundle

EXPECTED = "a1c43406aa6c70851d8f7a2f43c41fb75788ff9c20b9de5043f1c1a1a3b5d505"

# The runner logic is season-generic.  r29 values remain as the backwards-
# compatible default; a season wrapper must inject its own immutable config
# before calling main().  Format/schema labels inside evidence payloads are
# intentionally stable and are not season identity parameters.
SEASON_CONFIG = {
    "season": "r29",
    "base_holdout": "r24_5000_sameholdout",
    "output_dir_name": "r29_r24_5000_sameholdout",
    "artifact_prefix": "r29r24",
    "evidence_tag": "r29r24",
    "approver": "oracle_r29_r24_5000_sameholdout_operator",
    "checkpoint_interval": 50,
    "embed_checkpoint_records": True,
    "behavior_only_combined_sha256": "c03dc841302bfd137751fafd969bb6fa4af0b0318ef8d2bced6e01ebef534080",
    "freeze_manifest_path": "evidence/r29_freeze_manifest.json",
    "runner_module": "examples/r29_r24_5000_sameholdout_cold_test.py",
    "corpus_file_name": "r24_holdout_corpus_5000.json",
    "corpus_id_prefix": "h24",
    "expected_corpus_bytes": 582645,
    "expected_corpus_sha256": EXPECTED,
    "firing_order_document": "",
}
EXPECTED_R29_BEHAVIOR_ONLY_COMBINED_SHA256 = SEASON_CONFIG["behavior_only_combined_sha256"]
APPROVER = SEASON_CONFIG["approver"]
CHECKPOINT_INTERVAL = SEASON_CONFIG["checkpoint_interval"]


def configure_season(config):
    required = {"season", "output_dir_name", "artifact_prefix", "evidence_tag", "approver", "checkpoint_interval", "embed_checkpoint_records", "freeze_manifest_path"}
    missing = sorted(required - set(config))
    if missing:
        raise ValueError("season runner config missing required keys: " + ",".join(missing))
    SEASON_CONFIG.update(dict(config))
    global EXPECTED_R29_BEHAVIOR_ONLY_COMBINED_SHA256, APPROVER, CHECKPOINT_INTERVAL
    EXPECTED_R29_BEHAVIOR_ONLY_COMBINED_SHA256 = SEASON_CONFIG.get("behavior_only_combined_sha256")
    APPROVER = SEASON_CONFIG["approver"]
    CHECKPOINT_INTERVAL = int(SEASON_CONFIG["checkpoint_interval"])
    return dict(SEASON_CONFIG)


def load_r24_instrumentation():
    path = Path(__file__).resolve().with_name("r24_holdout_5000_cold_test.py")
    spec = importlib.util.spec_from_file_location("r24_instrumentation", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


r24 = load_r24_instrumentation()


def sameholdout_output_dir(root):
    return root / "evidence" / SEASON_CONFIG["output_dir_name"]


def artifact_prefix():
    return SEASON_CONFIG["artifact_prefix"]


def sha(path):
    return sha256_file(Path(path))


def implementation_manifest(root, phase):
    files = sorted((root / "src" / "ruleintel").glob("*.py"))
    rows = []
    for path in files:
        data = path.read_bytes()
        rows.append({"path": path.relative_to(root).as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    aggregate_input = "".join(row["path"] + ":" + row["sha256"] + "\n" for row in rows).encode("utf-8")
    return {"phase": phase, "scope": "src/ruleintel/*.py", "file_count": len(rows), "aggregate_sha256": hashlib.sha256(aggregate_input).hexdigest(), "files": rows}


def harness_manifest(root, phase):
    files = [
        root / "examples" / "r29_r24_5000_sameholdout_cold_test.py",
        root / "examples" / "r28_sameholdout_harness_scans.py",
        root / "examples" / "r28_structural_audit_scans.py",
        root / "examples" / "r24_holdout_5000_cold_test.py",
    ]
    configured_runner = root / SEASON_CONFIG.get("runner_module", "examples/r29_r24_5000_sameholdout_cold_test.py")
    if configured_runner not in files and configured_runner.exists():
        files.insert(0, configured_runner)
    rows = []
    for path in files:
        data = path.read_bytes()
        rows.append({"path": path.relative_to(root).as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    aggregate_input = "".join(row["path"] + ":" + row["sha256"] + "\n" for row in rows).encode("utf-8")
    return {"phase": phase, "scope": "harness-only runner including input/output assembly", "file_count": len(rows), "aggregate_sha256": hashlib.sha256(aggregate_input).hexdigest(), "files": rows}


def manifest_comparison(start_manifest, end_manifest):
    start_by_path = {row["path"]: row for row in start_manifest["files"]}
    end_by_path = {row["path"]: row for row in end_manifest["files"]}
    rows = []
    for path in sorted(set(start_by_path) | set(end_by_path)):
        start_row = start_by_path.get(path)
        end_row = end_by_path.get(path)
        rows.append({
            "path": path,
            "start_sha256": start_row and start_row.get("sha256"),
            "end_sha256": end_row and end_row.get("sha256"),
            "unchanged": bool(start_row and end_row and start_row.get("sha256") == end_row.get("sha256")),
        })
    return {
        "file_count_start": len(start_by_path),
        "file_count_end": len(end_by_path),
        "aggregate_start_sha256": start_manifest.get("aggregate_sha256"),
        "aggregate_end_sha256": end_manifest.get("aggregate_sha256"),
        "aggregates_match": start_manifest.get("aggregate_sha256") == end_manifest.get("aggregate_sha256"),
        "all_files_match": all(row["unchanged"] for row in rows),
        "changed_files": [row["path"] for row in rows if not row["unchanged"]],
        "rows": rows,
    }


def response_row25(response):
    row = r24.response_row(response)
    payload = response.payload or {}
    row["rule_id"] = response.evidence.rule_id if response.evidence else None
    row["evidence_strength"] = response.evidence.strength if response.evidence else None
    row["approval_causal_chain"] = json_safe(payload.get("approval_causal_chain"))
    row["rendered_user_visible_text"] = response.render()
    row["epistemology_visible_explanation"] = (response.epistemology or {}).get("visible_explanation")
    row["epistemic_contract_format"] = (response.epistemology or {}).get("format")
    row["delegation_path"] = payload.get("delegation_path")
    row["route_accounting"] = json_safe(payload.get("route_accounting"))
    row["delegation_trace"] = json_safe(payload.get("delegation_trace"))
    row["delegation_tree_self_report"] = json_safe(payload.get("delegation_tree_self_report"))
    row["source_binding_transport"] = json_safe(payload.get("source_binding_transport"))
    row["reference_resolution_chain_transport"] = payload.get("reference_resolution_chain_transport")
    approval_chain = payload.get("approval_causal_chain") or {}
    row["provenance_three_part_accounting"] = {
        "format": "r29_provenance_three_part_accounting.v1",
        "approval_causal_chain_present": bool(approval_chain),
        "approval_causal_chain_format": approval_chain.get("format"),
        "tree_attachment_address": approval_chain.get("tree_attachment_address") or payload.get("tree_attachment_address"),
        "owning_branch_address": approval_chain.get("owning_branch_address") or payload.get("owning_branch_address"),
        "source_binding_transport_present": bool(payload.get("source_binding_transport")),
        "current_input_reference_anchor_count": len((payload.get("source_binding_transport") or {}).get("reference_anchor_bindings", [])),
    }
    row["r31_timeline_turn"] = payload.get("r31_timeline_turn")
    row["routing_effect_event_ids"] = list(payload.get("routing_effect_event_ids") or [])
    row["delegation_node_ids"] = list(payload.get("delegation_node_ids") or [])
    row["growth_registry_ref"] = json_safe(payload.get("growth_registry_ref"))
    return row


def conversion_audit(text, slots):
    return r24.conversion_audit(text, slots)


def make_record(system, item, index, before_shadow, after_shadow, response, phase=None):
    slots = extract_numeric_slots(item["text"])
    analysis = structural_relation_analysis(item["text"], slots)
    row = response_row25(response)
    new_events = [json_safe(dict(event.__dict__)) for event in system.control_plane.shadow.events[before_shadow:after_shadow]]
    shadow_attachment_rows = [
        {
            "path": event.get("path"),
            "parent_node": event.get("parent_node"),
            "unclaimed_reason": event.get("unclaimed_reason"),
            "attachment_address": event.get("attachment_address"),
        }
        for event in new_events
    ]
    route_accounting = row.get("route_accounting") or {}
    record = {
        "id": item["id"],
        "input_fields_present_in_behavior_item": sorted(item.keys()),
        "text": item["text"],
        "input_index": index,
        "row_id": ((phase + ":") if phase else "") + str(item["id"]),
        "phase": phase,
        "session_id": system.session.session_id,
        "session_turn_after_input": system.session.turn,
        "r31_timeline_turn": row.get("r31_timeline_turn"),
        "routing_effect_event_ids": list(row.get("routing_effect_event_ids") or []),
        "response": row,
        "slot_extraction": [r24.slot_row(slot) for slot in slots],
        "target_key": target_key(item["text"], slots),
        "structural_analysis": analysis,
        "conversion_audit": conversion_audit(item["text"], slots),
        "shadow_destination": {
            "event_count_before_input": before_shadow,
            "event_count_after_input": after_shadow,
            "new_shadow_event_count": after_shadow - before_shadow,
            "new_shadow_events": new_events,
            "captured_in_shadow": bool(new_events),
        },
        "r29_delegation_evidence": {
            "format": "r29_row_delegation_evidence.v1",
            "delegation_path": row.get("delegation_path"),
            "delegation_path_present": bool(row.get("delegation_path")),
            "terminal_path": route_accounting.get("terminal_path"),
            "terminal_status": route_accounting.get("terminal_status"),
            "three_way_split": route_accounting.get("three_way_split"),
            "route_accounting_present": bool(route_accounting),
            "delegation_trace_present": bool(row.get("delegation_trace")),
            "tree_self_report_present": bool(row.get("delegation_tree_self_report")),
            "shadow_attachment_rows": shadow_attachment_rows,
            "shadow_attachment_complete_for_new_events": all(
                event.get("path") and event.get("parent_node") and event.get("unclaimed_reason") and event.get("attachment_address")
                for event in shadow_attachment_rows
            ),
            "route_isolation_evidence": {
                "response_rule_id": row.get("rule_id"),
                "terminal_path": route_accounting.get("terminal_path"),
                "terminal_reason": route_accounting.get("terminal_reason"),
                "redirections": route_accounting.get("redirections"),
            },
        },
        "interaction_stage": r24.interaction_stage(row),
        "behavior_classification": r24.behavior_classification(row),
    }
    record["reference_audit"] = r24.reference_audit(record)
    return record


def compact_crash(stage, phase, item_index, item_id, exc, recorder, extra=None):
    cause = getattr(exc, "__cause__", None)
    return {
        "format": "r28_crash_report.v1",
        "stage": stage,
        "phase": phase,
        "item_index": item_index,
        "item_id": item_id,
        "exception_type": type(exc).__name__,
        "exception_repr": repr(exc),
        "evidence_stage": getattr(exc, "stage", None),
        "original_exception_type": getattr(exc, "original_type", type(cause).__name__ if cause else None),
        "original_exception_repr": getattr(exc, "original_repr", repr(cause) if cause else None),
        "traceback": traceback.format_exc(),
        "memory": memory_snapshot(include_object_count=True),
        "last_checkpoint": recorder.checkpoint_rows[-1] if recorder is not None and recorder.checkpoint_rows else None,
        "shard_file_state": recorder.shards.current_file_state() if recorder is not None else None,
        "processed_records_durable_in_shard": recorder.processed_count if recorder is not None else 0,
        "partial_write_audit": "shard and checkpoint files are direct unbuffered writes; current_file_state bytes/counts expose partial-file state at crash time",
        "extra": extra or {},
    }


def safe_state_summary(system, gate):
    try:
        return combined_state_summary(system, gate)
    except BaseException as exc:
        return {"state_summary_error": repr(exc), "memory": memory_snapshot(include_object_count=False)}


def process_stream(system, items, phase, root, gate=None):
    stream_dir = sameholdout_output_dir(root) / "stream" / phase
    budget = MemoryBudget(warning_bytes=1_000_000_000, critical_bytes=1_500_000_000)
    recorder = PhaseEvidenceRecorder(stream_dir, phase, checkpoint_interval=CHECKPOINT_INTERVAL, memory_budget=budget, evidence_tag=SEASON_CONFIG["evidence_tag"], embed_checkpoint_records=bool(SEASON_CONFIG.get("embed_checkpoint_records", True)))
    crash = None
    controlled_stop = None
    print(json.dumps({"phase_start": phase, "item_count": len(items), "streaming": "jsonl_incremental_v1"}, ensure_ascii=False), flush=True)
    stage = "not_started"
    index = 0
    item = None
    try:
        for index, item in enumerate(items, 1):
            before_shadow = len(system.control_plane.shadow.events)
            stage = "processing"
            response = system.ask(item["text"])
            after_shadow = len(system.control_plane.shadow.events)
            stage = "evidence_serialization"
            record = make_record(system, item, index, before_shadow, after_shadow, response, phase=phase)
            stage = "write_file"
            recorder.append(record)
            stage = "checkpoint_boundary"
            level, _watermark = recorder.memory_level()
            if level != "normal":
                cursor = {"phase": phase, "input_index": index, "last_item_id": item["id"], "session_turn": system.session.turn, "next_item_index": index + 1}
                recorder.write_checkpoint(cursor=cursor, state_summary=safe_state_summary(system, gate), emergency_reason="memory_" + level)
                gc.collect()
                post_level, _post = recorder.memory_level()
                recorder.memory_events[-1]["budget_escalation"] = {"initial_level": level, "post_release_level": post_level}
                if post_level == "critical":
                    controlled_stop = recorder.controlled_memory_stop(len(items), cursor)
                    break
            if index % CHECKPOINT_INTERVAL == 0 and recorder.increment_records:
                cursor = {"phase": phase, "input_index": index, "last_item_id": item["id"], "session_turn": system.session.turn, "next_item_index": index + 1}
                recorder.write_checkpoint(cursor=cursor, state_summary=safe_state_summary(system, gate))
            if index % 500 == 0:
                print(json.dumps({"phase_progress": phase, "processed": index, "rss_bytes": memory_snapshot(include_object_count=False)["rss_bytes"]}, ensure_ascii=False), flush=True)
    except BaseException as exc:
        if isinstance(exc, EvidenceStageError):
            stage = "write_file" if exc.stage == "write_file" else "serialization"
        crash = compact_crash(stage, phase, index, item and item.get("id"), exc, recorder)
        if recorder.increment_records:
            try:
                last_processed = recorder.processed_count
                cursor = {
                    "phase": phase,
                    "input_index": last_processed,
                    "last_item_id": items[last_processed - 1]["id"] if last_processed else None,
                    "failed_input_index": index,
                    "failed_item_id": item and item.get("id"),
                    "session_turn": system.session.turn,
                    "next_item_index": last_processed + 1,
                }
                recorder.write_checkpoint(cursor=cursor, state_summary=safe_state_summary(system, gate), emergency_reason="crash_boundary_flush")
                crash["crash_boundary_checkpoint"] = recorder.checkpoint_rows[-1]
            except BaseException as checkpoint_exc:
                crash["crash_boundary_checkpoint_error"] = {"type": type(checkpoint_exc).__name__, "repr": repr(checkpoint_exc)}
    finally:
        try:
            if crash is None and controlled_stop is None and recorder.increment_records:
                last_processed = recorder.processed_count
                cursor = {
                    "phase": phase,
                    "input_index": last_processed,
                    "last_item_id": items[last_processed - 1]["id"] if last_processed else None,
                    "session_turn": system.session.turn,
                    "next_item_index": last_processed + 1,
                }
                recorder.write_checkpoint(cursor=cursor, state_summary=safe_state_summary(system, gate), emergency_reason="final_partial_batch")
        except BaseException as final_checkpoint_exc:
            if crash is None:
                crash = compact_crash("write_file", phase, index, item and item.get("id"), final_checkpoint_exc, recorder)
            else:
                crash["final_checkpoint_error"] = {"type": type(final_checkpoint_exc).__name__, "repr": repr(final_checkpoint_exc)}
        try:
            recorder.close()
        except BaseException as close_exc:
            close_error = {"type": type(close_exc).__name__, "repr": repr(close_exc)}
            if crash is None:
                crash = compact_crash("write_file", phase, index, item and item.get("id"), close_exc, recorder)
            else:
                crash["close_error"] = close_error

    if controlled_stop is not None:
        crash_path = sameholdout_output_dir(root) / f"{artifact_prefix()}_controlled_memory_stop_{phase}.json"
        controlled_stop["evidence_file"] = write_json(crash_path, controlled_stop)
    if crash is not None:
        crash_path = sameholdout_output_dir(root) / f"{artifact_prefix()}_crash_{phase}.json"
        crash["evidence_file"] = write_json(crash_path, crash)
    summary = recorder.summary()
    summary["crash"] = crash
    summary["controlled_memory_stop"] = controlled_stop
    summary["completion"] = recorder.processed_count == len(items) and crash is None and controlled_stop is None
    summary["engineering_missing_ids"] = [row["id"] for row in items[recorder.processed_count:]] if recorder.processed_count < len(items) else []
    print(json.dumps({"phase_done": phase, "processed": recorder.processed_count, "completion": summary["completion"], "checkpoints": len(recorder.checkpoint_rows), "rss_bytes": memory_snapshot(include_object_count=False)["rss_bytes"]}, ensure_ascii=False), flush=True)
    return summary


def iter_sharded_records(manifest_path):
    verification = verify_shard_manifest(Path(manifest_path))
    if not verification["valid"]:
        raise ValueError("invalid shard manifest: " + str(verification["errors"][:2]))
    for shard_row in verification["rows"]:
        for row in iter_jsonl(Path(shard_row["path"])):
            row.pop("_line_number", None)
            yield row


def growth_row_refs_by_timeline(phase_summaries):
    """Build the evidence-only timeline→serialized-row join used in exports."""

    refs = {}
    for phase, summary in phase_summaries:
        if not summary or not summary.get("shard_manifest"):
            continue
        for record in iter_sharded_records(summary["shard_manifest"]):
            turn = record.get("r31_timeline_turn") or ((record.get("response") or {}).get("payload") or {}).get("r31_timeline_turn")
            if turn is None:
                continue
            refs[int(turn)] = {
                "row_id": record.get("row_id") or str(record.get("id")),
                "id": record.get("id"),
                "phase": record.get("phase") or phase,
                "input_index": record.get("input_index"),
                "r31_timeline_turn": int(turn),
            }
    return refs


def export_growth_observability(system, outdir, phase_summaries):
    """Export complete append-only growth evidence without touching behavior.

    Events are enriched with serialized row ids by the monotonic r31 timeline.
    The original in-memory append-only rows remain unchanged; enrichment happens
    only in this export copy.
    """

    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    snapshot = system.control_plane.growth_registry.snapshot()
    row_refs = growth_row_refs_by_timeline(phase_summaries)
    exported_events = []
    required = set(snapshot["schema"]["event_required_fields"])
    for source in snapshot["routing_effect_events"]:
        row = dict(source)
        ref = row_refs.get(int(row.get("use_turn") or 0))
        if ref and not row.get("row_id"):
            row["row_id"] = ref["row_id"]
        row["serialized_row_ref"] = ref or {}
        row["row_ref_join"] = "r31_timeline_turn_exact" if ref else "unmatched_serialized_row"
        row.setdefault("prior_route_evidence_kind", "constructed_counterfactual_route")
        row.setdefault("measured_prior_route_ref", {})
        exported_events.append(row)
    sparse_export = bool(SEASON_CONFIG.get("sparse_growth_export"))

    def payload_hash(value):
        return hashlib.sha256(json.dumps(json_safe(value), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()

    def compact_node(row):
        metadata = dict(row.get("metadata") or {})
        anchor = dict(metadata.get("growth_anchor") or {})
        boundary = dict(metadata.get("boundary_dead_edge") or {})
        compact_metadata = {
            key: metadata.get(key)
            for key in ("ownership", "domain", "parent_branch", "rule_id", "structural_group_key", "growth_fallback", "growth_router_node")
            if key in metadata
        }
        if anchor:
            compact_metadata["growth_anchor"] = {
                "origin": anchor.get("origin"),
                "ordinal": anchor.get("ordinal"),
                "quantity_anchor_count": len(anchor.get("quantity_anchor_surfaces") or ()),
                "identity_cue_count": len(anchor.get("adjacent_identity_cues") or ()),
                "source_text_sha256": hashlib.sha256(str(anchor.get("source_text") or "").encode("utf-8")).hexdigest(),
                "match_threshold": anchor.get("match_threshold"),
            }
        if boundary:
            compact_metadata["boundary_dead_edge"] = {
                "signature": boundary.get("signature"),
                "origin_rule_id": boundary.get("origin_rule_id"),
                "boundary_policy": boundary.get("boundary_policy"),
            }
        return {
            "node_id": row.get("node_id"),
            "path": row.get("path"),
            "parent_path": row.get("parent_path"),
            "creation_turn": row.get("creation_turn"),
            "creation_kind": row.get("creation_kind"),
            "provenance_ref": row.get("provenance_ref"),
            "persistence_scope": row.get("persistence_scope"),
            "append_only_index": row.get("append_only_index"),
            "node_hash": row.get("node_hash"),
            "chain_prev": row.get("chain_prev"),
            "chain_hash": row.get("chain_hash"),
            "metadata": compact_metadata,
            "omitted_metadata_sha256": payload_hash(metadata),
            "sparse_export_policy": "identity/routing/provenance fields retained; verbose source text, child-order copies and repeated metadata replaced by hashes/counts",
        }

    def compact_event(row):
        prior = dict(row.get("counterfactual_or_prior_route") or {})
        metadata = dict(row.get("metadata") or {})
        anchor_match = dict(metadata.get("anchor_match") or {})
        legacy_child_order = prior.get("prior_child_order") or []
        compact_prior = {
            "route": prior.get("route"),
            "evidence_kind": prior.get("evidence_kind"),
            "prior_child_count": int(prior.get("prior_child_order_count") or len(legacy_child_order)),
            "prior_child_order_sha256": prior.get("prior_child_order_sha256") or payload_hash(legacy_child_order),
            "prior_child_order_head": prior.get("prior_child_order_head") or [],
            "prior_child_order_tail": prior.get("prior_child_order_tail") or [],
            "prior_child_order_storage": prior.get("prior_child_order_storage") or "legacy full-order export compacted to count/hash",
            "measured_prior_route_ref": prior.get("measured_prior_route_ref") or {},
        }
        compact_metadata = {
            "identity_cues_participate_as": metadata.get("identity_cues_participate_as"),
            "prior_route_evidence_kind": metadata.get("prior_route_evidence_kind"),
            "anchor_match": {
                "eligible": anchor_match.get("eligible"),
                "quantity_score": anchor_match.get("quantity_score"),
                "identity_score": anchor_match.get("identity_score"),
                "quantity_threshold": anchor_match.get("quantity_threshold"),
            } if anchor_match else {},
            "omitted_metadata_sha256": payload_hash(metadata),
        }
        compact = dict(row)
        compact["counterfactual_or_prior_route"] = compact_prior
        compact["metadata"] = compact_metadata
        compact["sparse_export_policy"] = "required routing fields and exact row joins retained; repeated child-order/source payload copies replaced by counts/hashes"
        return compact

    export_nodes = [compact_node(row) for row in snapshot["nodes"]] if sparse_export else snapshot["nodes"]
    export_events = [compact_event(row) for row in exported_events] if sparse_export else exported_events
    registry_doc = {
        "format": "growth_node_registry_export.v2_sparse" if sparse_export else "growth_node_registry_export.v1",
        "season": SEASON_CONFIG["season"],
        "source_registry_format": snapshot["format"],
        "schema": snapshot["schema"],
        "audit": snapshot["audit"],
        "nodes": export_nodes,
        "routing_effect_events": export_events,
    }
    events_doc = {
        "format": "routing_effect_events_export.v2_sparse" if sparse_export else "routing_effect_events_export.v1",
        "season": SEASON_CONFIG["season"],
        "schema": {
            "required_fields": sorted(required),
            "row_join_rule": "routing_effect_events.use_turn == serialized_rows.r31_timeline_turn; exported row_id is the precise serialized row reference",
            "prior_route_evidence_kind_values": {
                "measured_prior_route": "a previous serialized fallback use was observed on the same monotonic timeline",
                "constructed_counterfactual_route": "the prior route is a structural counterfactual reconstruction, not claimed as a measured row",
            },
        },
        "events": export_events,
    }
    registry_digest = write_json_direct(outdir / "growth_node_registry.json", registry_doc)
    events_digest = write_json_direct(outdir / "routing_effect_events.json", events_doc)
    index = {
        "format": "growth_observability_export_index.v1",
        "sparse_export": sparse_export,
        "growth_node_registry_file": registry_digest,
        "routing_effect_events_file": events_digest,
        "node_count": snapshot["audit"]["node_count"],
        "routing_effect_event_count": len(export_events),
        "creation_before_use_event_count": snapshot["audit"]["creation_before_use_event_count"],
        "events_with_exact_row_join": sum(1 for row in export_events if row.get("serialized_row_ref")),
        "events_with_measured_prior_route": sum(1 for row in export_events if row.get("prior_route_evidence_kind") == "measured_prior_route"),
        "required_event_fields_complete": all(required <= set(row) for row in export_events),
        "append_only_hash_chain_head": snapshot["audit"]["hash_chain_head"],
    }
    del registry_doc, events_doc, export_nodes, export_events, exported_events, snapshot
    gc.collect()
    return index


def write_diagnosis_shard(source_manifest, clustered_input_ids, out_dir, phase):
    writer = JsonlShardWriter(out_dir, artifact_prefix() + "_" + phase + "_diagnosis", max_records_per_shard=500)
    count = 0
    for record in iter_sharded_records(source_manifest):
        writer.append({
            "id": record["id"],
            "clustered_input": record["id"] in clustered_input_ids,
            "silence_diagnosis": r24.silence_diagnosis(record, clustered_input_ids),
            "interaction_stage": record.get("interaction_stage"),
            "status": (record.get("response") or {}).get("status"),
        })
        count += 1
    writer.close()
    verification = verify_shard_manifest(writer.manifest_path)
    return {"count": count, "manifest": str(writer.manifest_path), "verification": verification}


def desired_hypothesis_r28(proposal):
    """Generic structural oracle mapping; positional ratio fallback is deliberately absent."""

    return r24.desired_hypothesis(proposal)


def sparse_oracle_matrix_row(matrix_row):
    """Decision-element-only serialization for streamed oracle review rows.

    The full witness text and replay/binding detail remain available through the
    witness/proposal refs and hashes; copying them into every matrix row is what
    inflated the audit shards.  The row keeps the exact join key, witness ref,
    hypothesis ref, assessment, rationale summary, and integrity hashes needed
    to audit the decision without materializing repeated text.
    """

    binding_roles = list(matrix_row.get("runtime_binding_roles") or [])
    row = {
        "format": "oracle_review_matrix_row.v2_sparse",
        "row_id": matrix_row.get("row_id"),
        "hypothesis_ref": matrix_row.get("hypothesis_id"),
        "witness_ref": "w" + str(matrix_row.get("witness_index")),
        "assessment": {"status": matrix_row.get("status"), "result": matrix_row.get("result"), "unit": matrix_row.get("unit")},
        "rationale_summary": {"operation": matrix_row.get("operation"), "scale": matrix_row.get("scale")},
        "binding_role_count": len(binding_roles),
        "not_ground_truth": True,
    }
    normalization_sources = list(matrix_row.get("normalization_sources") or [])
    if normalization_sources:
        row["normalization_sources"] = normalization_sources
    return row


def matrix_artifact_stats(matrix_writer):
    verification = verify_shard_manifest(matrix_writer.manifest_path)
    return {
        "manifest_path": str(matrix_writer.manifest_path),
        "verification": {
            "valid": verification["valid"],
            "shard_count": verification["shard_count"],
            "total_records": verification["total_records"],
            "total_bytes": verification["total_bytes"],
            "errors": verification["errors"][:3],
        },
        "memory_after_matrix_streaming": memory_snapshot(include_object_count=True),
    }


def streaming_oracle(system, items, baseline_summary, root, gate):
    oracle_dir = sameholdout_output_dir(root) / "stream" / "oracle"
    proposal_writer = JsonlShardWriter(oracle_dir, artifact_prefix() + "_oracle_proposals", max_records_per_shard=5)
    decision_writer = JsonlShardWriter(oracle_dir, artifact_prefix() + "_oracle_decisions", max_records_per_shard=25)
    artifact_refs = {}
    release_rows = []
    matrix_audits = []
    cluster_summaries = []
    oracle_crash = None
    clusters = []
    clustered_input_ids = set()
    start_memory = memory_snapshot(include_object_count=True)
    start = time.perf_counter()
    stage = "oracle_mining"
    try:
        shadow_hash = hash_json_items(system.control_plane.shadow.events)
        open_shadow_events = [event for event in system.control_plane.shadow.events if event.channel == "open"]
        shapeless_open_shadow_event_count = sum(1 for event in open_shadow_events if relation_shape(event.text) is None)
        clusters = mine_relation_shapes(list(system.control_plane.shadow.events), min_frequency=2)
        clustered_shadow_event_total = sum(cluster["frequency"] for cluster in clusters)
        unclustered_open_shadow_event_count = len(open_shadow_events) - clustered_shadow_event_total
        low_frequency_open_shadow_event_count = max(0, unclustered_open_shadow_event_count - shapeless_open_shadow_event_count)
        mining_done_memory = memory_snapshot(include_object_count=True)
        print(json.dumps({"oracle_stage": "mining_done", "cluster_count": len(clusters)}, ensure_ascii=False), flush=True)
        text_to_ids = defaultdict(list)
        for item in items:
            text_to_ids[item["text"]].append(item["id"])
        for record in iter_sharded_records(baseline_summary["shard_manifest"]):
            for event in record["shadow_destination"]["new_shadow_events"]:
                if record["id"] not in text_to_ids[event["text"]]:
                    text_to_ids[event["text"]].append(record["id"])
        inducer = HypothesisInducer(gate)
        oracle = OracleSelectionService(gate)
        for cluster_index, cluster in enumerate(clusters, 1):
            stage = "oracle_proposal_generation"
            proposal = inducer.generate(cluster)
            expected_count = len(proposal.payload["hypothesis_space"]) * len(proposal.negative_witnesses)
            stage = "oracle_matrix_streaming"
            matrix_dir = oracle_dir / "matrices"
            matrix_writer = JsonlShardWriter(matrix_dir, "matrix_%03d_%s" % (cluster_index, proposal.proposal_id.replace("/", "_")), max_records_per_shard=1000)
            matrix_status_counts = Counter()
            matrix_row_count = 0
            for matrix_row in iter_hypothesis_review_matrix(proposal):
                if SEASON_CONFIG.get("sparse_growth_export"):
                    matrix_row = sparse_oracle_matrix_row(matrix_row)
                matrix_writer.append(matrix_row)
                matrix_status_counts[matrix_row["status"] if "status" in matrix_row else (matrix_row.get("assessment") or {}).get("status")] += 1
                matrix_row_count += 1
            matrix_writer.close()
            matrix_artifact = matrix_artifact_stats(matrix_writer)
            matrix_exact = matrix_row_count == expected_count

            stage = "oracle_selection"
            structural_key = proposal.payload["structural_group_key"]
            desired = desired_hypothesis_r28(proposal)
            hypothesis_ids = [row["hypothesis_id"] for row in proposal.payload["hypothesis_space"]]
            selected = None
            selection_error = None
            action = "no_action"
            record = None
            approval_summary = None
            if desired is not None:
                matches = [
                    row for row in proposal.payload["hypothesis_space"]
                    if row["operation"] == desired["operation"] and row["scale"] == 1
                    and ("left" not in desired or row["left"] == desired["left"])
                    and ("right" not in desired or row["right"] == desired["right"])
                ]
                if len(matches) == 1:
                    selected = matches[0]
                    rationale = desired["semantic_rule"]
                else:
                    selection_error = "semantic selector matched " + str(len(matches)) + " hypotheses"
                    rationale = "desired semantic operation absent or ambiguous; gate is not bypassed"
            else:
                rationale = "structural key " + structural_key + " remains unapproved"
            citation = compact_matrix_citation(
                hypothesis_ids=hypothesis_ids,
                witness_count=len(proposal.negative_witnesses),
                matrix_row_count=matrix_row_count,
                selected_hypothesis_id=selected and selected["hypothesis_id"],
                matrix_dimensions_exact=matrix_exact,
                rationale=rationale,
            )
            if desired is not None and selected is not None and selection_error is None:
                try:
                    record, approval = oracle.select(proposal.proposal_id, selected["hypothesis_id"], APPROVER, review_basis=citation)
                    approval_summary = {"proposal_fingerprint": approval.proposal_fingerprint, "approver": approval.approver, "approved_at": approval.approved_at, "replay_summary": approval.replay_summary}
                    action = "select"
                except Exception as exc:
                    selection_error = repr(exc)
            if action != "select":
                rejection_record = oracle.reject_all(proposal.proposal_id, APPROVER)
                record = replace(rejection_record, review_basis=citation)
                oracle.records[-1] = record
                rejected = gate.rejected_proposals.get(proposal.proposal_id)
                if rejected is not None:
                    rejected.payload["oracle_rejection_audit"].update({"review_basis": citation, "review_matrix_rows_cited_compact": citation})
                action = "reject_all"

            stage = "oracle_detail_write"
            item_ids = []
            for event in cluster["events"]:
                for item_id in text_to_ids.get(event.text, []):
                    if item_id not in item_ids:
                        item_ids.append(item_id)
                clustered_input_ids.update(text_to_ids.get(event.text, []))
            proposal_detail = {
                "proposal_id": proposal.proposal_id,
                "item_ids": item_ids,
                "frequency": cluster["frequency"],
                "structural_group_key": cluster["structural_group_key"],
                "member_exact_signatures": cluster.get("member_exact_signatures"),
                "structural_member_rows": cluster.get("structural_member_rows"),
                "per_member_structural_rows": r24.per_member_structural_rows(cluster, text_to_ids),
                "payload_full_before_release": json_safe(proposal.payload),
                "negative_witnesses_before_release": json_safe(proposal.negative_witnesses),
                "positive_case_count_before_release": len(proposal.positive_cases),
                "negative_case_count_before_release": len(proposal.negative_cases),
                "review_matrix_dimensions": {"space_size": len(proposal.payload["hypothesis_space"]), "witness_count": len(proposal.negative_witnesses), "expected_rows": expected_count, "actual_rows": matrix_row_count, "exact": matrix_exact},
                "matrix_artifact": matrix_artifact,
                "matrix_status_counts": dict(matrix_status_counts),
                "oracle_action": action,
                "selected_hypothesis": selected,
                "selection_error": selection_error,
                "review_basis": citation,
                "approval": approval_summary,
            }
            proposal_ref = proposal_writer.append(proposal_detail)
            decision_ref = decision_writer.append({
                "proposal_id": proposal.proposal_id,
                "action": action,
                "record": asdict(record) if record is not None else None,
                "approval": approval_summary,
                "matrix_rows_cited_count": citation["cited_row_count"],
                "matrix_artifact": matrix_artifact,
                "memory_after_decision": memory_snapshot(include_object_count=True),
            })
            artifact_refs[proposal.proposal_id] = {
                "proposal_shard_ref": proposal_ref,
                "decision_shard_ref": decision_ref,
                "matrix_manifest": matrix_artifact["manifest_path"],
                "matrix_verification": matrix_artifact["verification"],
            }
            stage = "oracle_detail_release"
            residency_before = oracle_residency_audit(gate)
            release_row = release_proposal_oracle_details(proposal, artifact_refs[proposal.proposal_id])
            release_row["residency_before_this_release"] = residency_before
            release_row["memory_after_release"] = memory_snapshot(include_object_count=True)
            release_rows.append(release_row)
            matrix_audits.append({
                "proposal_id": proposal.proposal_id,
                "structural_group_key": structural_key,
                "oracle_action": action,
                "matrix_rows": matrix_row_count,
                "cited_rows": citation["cited_row_count"],
                "citation_covers_every_matrix_row": citation["citation_covers_every_matrix_row"] and matrix_exact,
                "matrix_artifact_valid": matrix_artifact["verification"]["valid"],
            })
            cluster_summaries.append({"proposal_id": proposal.proposal_id, "item_id_count": len(item_ids), "frequency": cluster["frequency"], "structural_group_key": cluster["structural_group_key"], "oracle_action": action})
            # Lifecycle release: the shard artifacts written above are the
            # durable evidence.  ShadowEvent objects and per-member structural
            # rows are not needed for later clusters and otherwise remain
            # resident for the whole oracle matrix phase.
            cluster["events"] = []
            cluster["structural_member_rows"] = []
            if cluster_index % 5 == 0:
                gc.collect()
                print(json.dumps({"oracle_progress": cluster_index, "cluster_count": len(clusters), "rss_bytes": memory_snapshot(include_object_count=False)["rss_bytes"]}, ensure_ascii=False), flush=True)
        stage = "oracle_finalize"
        compacted_approval_count = compact_gate_approval_records(gate)
        oracle_record_count = len(oracle.records)
        oracle.records.clear()
    except BaseException as exc:
        oracle_crash = {
            "format": "r28_crash_report.v1",
            "stage": stage if not isinstance(exc, EvidenceStageError) else exc.stage,
            "phase": "oracle",
            "exception_type": type(exc).__name__,
            "exception_repr": repr(exc),
            "original_exception_type": getattr(exc, "original_type", None),
            "original_exception_repr": getattr(exc, "original_repr", None),
            "traceback": traceback.format_exc(),
            "memory": memory_snapshot(include_object_count=True),
            "cluster_count": len(clusters),
            "proposal_release_count": len(release_rows),
        }
    finally:
        proposal_writer.close()
        decision_writer.close()

    elapsed = time.perf_counter() - start
    gc.collect()
    end_memory = memory_snapshot(include_object_count=True)
    residency_after = oracle_residency_audit(gate)
    oracle_summary = {
        "format": "r28_streaming_oracle_summary.v1",
        "stage_crash": oracle_crash,
        "elapsed_s": elapsed,
        "cluster_count": len(clusters),
        "clustered_input_count": len(clustered_input_ids),
        "open_shadow_event_count": len(open_shadow_events) if 'open_shadow_events' in locals() else 0,
        "unclustered_open_shadow_event_count": unclustered_open_shadow_event_count if 'unclustered_open_shadow_event_count' in locals() else 0,
        "shapeless_open_shadow_event_count": shapeless_open_shadow_event_count if 'shapeless_open_shadow_event_count' in locals() else 0,
        "low_frequency_open_shadow_event_count": low_frequency_open_shadow_event_count if 'low_frequency_open_shadow_event_count' in locals() else 0,
        "cluster_summaries": cluster_summaries,
        "proposal_count": len(release_rows),
        "oracle_action_counts": dict(Counter(row["oracle_action"] for row in matrix_audits)),
        "matrix_audits": matrix_audits,
        "matrix_total_rows": sum(row["matrix_rows"] for row in matrix_audits),
        "matrix_dimensions_exact": all(row["citation_covers_every_matrix_row"] for row in matrix_audits) if matrix_audits else False,
        "artifact_refs": artifact_refs,
        "release_rows": release_rows,
        "oracle_record_count_before_memory_release": oracle_record_count if not oracle_crash else len(release_rows),
        "approval_records_compacted": compacted_approval_count if not oracle_crash else 0,
        "proposal_shard_manifest": str(proposal_writer.manifest_path),
        "decision_shard_manifest": str(decision_writer.manifest_path),
        "proposal_shard_verification": verify_shard_manifest(proposal_writer.manifest_path),
        "decision_shard_verification": verify_shard_manifest(decision_writer.manifest_path),
        "memory": {"start": start_memory, "after_shadow_hypothesis_mining": mining_done_memory if 'mining_done_memory' in locals() else None, "end_after_release_and_gc": end_memory},
        "oracle_residency_after_release": residency_after,
        "shadow_before_oracle": {"count": len(system.control_plane.shadow.events), "hash": shadow_hash if 'shadow_hash' in locals() else None, "full_events_embedded": False},
    }
    if oracle_crash is not None:
        crash_path = sameholdout_output_dir(root) / (artifact_prefix() + "_crash_oracle.json")
        oracle_crash["evidence_file"] = write_json(crash_path, oracle_crash)
    summary_path = oracle_dir / (artifact_prefix() + "_oracle_summary.json")
    oracle_summary["summary_file"] = write_json(summary_path, oracle_summary)
    print(json.dumps({"oracle_done": True, "clusters": len(clusters), "actions": oracle_summary["oracle_action_counts"], "crash": oracle_crash is not None, "rss_bytes": end_memory["rss_bytes"]}, ensure_ascii=False), flush=True)
    return oracle_summary, clustered_input_ids


def behavior_signature(record):
    response = record.get("response") or {}
    hypothesis = response.get("hypothesis") or {}
    return {
        "status": response.get("status"),
        "text": response.get("text"),
        "reason": response.get("reason"),
        "answer_value": response.get("answer_value"),
        "answer_unit": response.get("answer_unit"),
        "rule_id": response.get("rule_id"),
        "operation": hypothesis.get("operation"),
        "reference_chain_count": len(response.get("reference_resolution_chain") or []),
        "premise_report_types": list(response.get("premise_report_types") or []),
        "fabricated_value": response.get("fabricated_value"),
        "noise_class": response.get("noise_class"),
    }


def compare_phase_streams(baseline_summary, post_summary):
    transitions = Counter()
    mismatch_count = 0
    compared = 0
    mismatch_examples = []
    baseline_iter = iter_sharded_records(baseline_summary["shard_manifest"])
    post_iter = iter_sharded_records(post_summary["shard_manifest"])
    for baseline, post in zip(baseline_iter, post_iter):
        compared += 1
        before = behavior_signature(baseline)
        after = behavior_signature(post)
        transitions[(before["status"], after["status"])] += 1
        if before != after:
            mismatch_count += 1
            if len(mismatch_examples) < 20:
                mismatch_examples.append({"id": post["id"], "before": before, "after": after})
    return {
        "compared_rows": compared,
        "mismatch_count": mismatch_count,
        "identical_behavior_rows": compared - mismatch_count,
        "post_not_baseline_frozen_replay": mismatch_count > 0,
        "status_transition_counts": {"%s->%s" % key: value for key, value in sorted(transitions.items())},
        "mismatch_examples": mismatch_examples,
    }


def write_proposal_chain_events(oracle_summary, baseline_summary, post_summary, outdir):
    """Write row-level witness→proposal→decision→approval→post-impact chain events.

    The export is deliberately sparse: full hypothesis spaces and matrices stay in
    their existing shards; each chain row carries references plus compact counts.
    """

    if not oracle_summary.get("proposal_shard_manifest"):
        return {"format": "proposal_chain_events_index.v1", "event_count": 0, "zero_proposal_cluster_count": 0, "events_file": None}
    proposals = []
    for full_proposal in iter_sharded_records(oracle_summary["proposal_shard_manifest"]):
        proposals.append({
            "proposal_id": full_proposal.get("proposal_id"),
            "item_ids": list(full_proposal.get("item_ids") or []),
            "frequency": full_proposal.get("frequency"),
            "structural_group_key": full_proposal.get("structural_group_key"),
            "oracle_action": full_proposal.get("oracle_action"),
            "selected_hypothesis": full_proposal.get("selected_hypothesis"),
            "approval": full_proposal.get("approval"),
            "tree_attachment_address": (full_proposal.get("payload_full_before_release") or {}).get("tree_attachment_address"),
        })
    artifact_refs = oracle_summary.get("artifact_refs") or {}
    witness_ids = sorted({item_id for proposal in proposals for item_id in (proposal.get("item_ids") or [])})
    wanted = set(witness_ids)

    def scan_rows(summary):
        rows = {}
        if not summary.get("shard_manifest") or not summary.get("processed_count"):
            return rows
        for record in iter_sharded_records(summary["shard_manifest"]):
            if record.get("id") not in wanted:
                continue
            response = record.get("response") or {}
            rows[record.get("id")] = {
                "status": response.get("status"),
                "reason": response.get("reason"),
                "answer_value": response.get("answer_value"),
                "rule_id": response.get("rule_id"),
                "operation": (response.get("hypothesis") or {}).get("operation"),
                "delegation_path": (response.get("payload") or response).get("delegation_path") or response.get("delegation_path"),
                "routing_effect_event_ids": list(response.get("routing_effect_event_ids") or []),
            }
        return rows

    baseline_rows = scan_rows(baseline_summary)
    post_rows = scan_rows(post_summary)
    decisions = {}
    if oracle_summary.get("decision_shard_manifest"):
        for row in iter_sharded_records(oracle_summary["decision_shard_manifest"]):
            decisions[row.get("proposal_id")] = row

    chain_dir = Path(outdir) / "stream" / "oracle"
    writer = JsonlShardWriter(chain_dir, artifact_prefix() + "_proposal_chain_events", max_records_per_shard=100)
    counts = Counter()
    complete_count = 0
    for index, proposal in enumerate(proposals, 1):
        proposal_id = proposal.get("proposal_id")
        refs = artifact_refs.get(proposal_id) or {}
        decision = decisions.get(proposal_id) or {}
        action = proposal.get("oracle_action") or decision.get("action") or "no_action"
        approval = proposal.get("approval") or decision.get("approval") or {}
        ids = list(proposal.get("item_ids") or [])
        witness_impacts = []
        changed = answered_after = generated_after = generated_answered_after = 0
        for item_id in ids:
            before = baseline_rows.get(item_id) or {}
            after = post_rows.get(item_id) or {}
            row_changed = bool(before and after and before != after)
            row_generated_after = after.get("rule_id") == proposal_id
            row_answered_after = after.get("status") == "answered"
            row_generated_answered_after = row_generated_after and row_answered_after
            changed += int(row_changed)
            answered_after += int(row_answered_after)
            generated_after += int(row_generated_after)
            generated_answered_after += int(row_generated_answered_after)
            witness_impacts.append({
                "row_id": item_id,
                "baseline": before,
                "post": after,
                "behavior_changed": row_changed,
                "post_rule_is_this_proposal": row_generated_after,
                "post_answered_by_this_proposal": row_generated_answered_after,
            })
        chain_complete = bool(
            ids
            and refs.get("proposal_shard_ref")
            and refs.get("decision_shard_ref")
            and refs.get("matrix_manifest")
            and action == "select"
            and approval
            and generated_after > 0
        )
        complete_count += int(chain_complete)
        counts[action] += 1
        writer.append({
            "format": "proposal_chain_event.v1",
            "chain_event_id": "pce-%06d" % index,
            "proposal_id": proposal_id,
            "witness_source_row_ids": ids,
            "witness_frequency": proposal.get("frequency"),
            "structural_group_key": proposal.get("structural_group_key"),
            "new_real_corpus_chain": True,
            "legacy_rule_reactivation": False,
            "synthetic_evidence": False,
            "proposal_artifact_ref": refs.get("proposal_shard_ref"),
            "matrix_artifact_ref": {"manifest": refs.get("matrix_manifest"), "verification": refs.get("matrix_verification")},
            "decision_artifact_ref": refs.get("decision_shard_ref"),
            "oracle_action": action,
            "selected_hypothesis_id": (proposal.get("selected_hypothesis") or {}).get("hypothesis_id"),
            "approval": approval,
            "generated_artifact_ref": {
                "rule_id": proposal_id if action == "select" else None,
                "tree_attachment_address": proposal.get("tree_attachment_address"),
                "activation_present": action == "select",
            },
            "post_behavioral_impact": {
                "witness_rows_compared": len(ids),
                "witness_rows_changed": changed,
                "witness_rows_answered_post": answered_after,
                "witness_rows_routed_to_this_proposal_post": generated_after,
                "witness_rows_answered_by_this_proposal_post": generated_answered_after,
                "post_behavioral_impact_includes_answer_or_boundary_refusal": True,
                "row_impacts": witness_impacts,
            },
            "outcome": "complete_new_chain_with_post_behavior" if chain_complete else ("approved_but_no_witness_post_use" if action == "select" else "rejected_or_unapproved"),
            "chain_complete": chain_complete,
        })
    writer.close()
    verification = verify_shard_manifest(writer.manifest_path)
    index = {
        "format": "proposal_chain_events_index.v1",
        "event_count": len(proposals),
        "complete_new_chain_count": complete_count,
        "oracle_action_counts": dict(counts),
        "zero_proposal_cluster_count": 0,
        "zero_proposal_accounting": "every mined cluster enters HypothesisInducer.generate in this harness; clusters therefore cannot vanish silently. Open shadow events that never form a frequency-qualified cluster are counted separately in oracle_summary.unclustered_open_shadow_event_count.",
        "events_file": {"manifest": str(writer.manifest_path), "verification": verification},
    }
    index["index_file"] = write_json(Path(outdir) / "proposal_chain_events_index.json", index)
    return index


def approved_structure_coverage(baseline_summary, post_summary, gate):
    key_to_proposal = {}
    for proposal_id, proposal in gate.approved_proposals.items():
        keys = proposal.payload.get("structural_compatible_keys") or [proposal.payload.get("structural_group_key")]
        for key in keys:
            if key:
                key_to_proposal[key] = proposal_id
    rows = {}
    for phase, summary in (("baseline", baseline_summary), ("post", post_summary)):
        for record in iter_sharded_records(summary["shard_manifest"]):
            key = ((record.get("structural_analysis") or {}).get("key"))
            proposal_id = key_to_proposal.get(key)
            if not proposal_id:
                continue
            row = rows.setdefault(proposal_id, {"proposal_id": proposal_id, "eligible_inputs": 0, "baseline_answered": 0, "post_answered": 0, "post_generated_rule_answered": 0})
            if phase == "baseline":
                row["eligible_inputs"] += 1
                if (record.get("response") or {}).get("status") == "answered":
                    row["baseline_answered"] += 1
            else:
                response = record.get("response") or {}
                if response.get("status") == "answered":
                    row["post_answered"] += 1
                    if response.get("rule_id") == proposal_id:
                        row["post_generated_rule_answered"] += 1
    for row in rows.values():
        eligible = max(1, row["eligible_inputs"])
        row["post_generated_coverage"] = row["post_generated_rule_answered"] / eligible
        row["coverage_increased_over_baseline"] = row["post_generated_rule_answered"] > row["baseline_answered"]
    return {"approved_structural_key_count": len(key_to_proposal), "rows": sorted(rows.values(), key=lambda row: row["proposal_id"]), "machine_readable_source": "post response.rule_id plus approval_causal_chain in JSONL record shards"}


def checkpoint_linearity(verification):
    rows = verification["rows"]
    if not rows:
        return {"checkpoint_count": 0, "linear_evidence": False}
    xs = [row["processed_count"] for row in rows]
    ys = [row["bytes"] for row in rows]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    denom = sum((x - mean_x) ** 2 for x in xs) or 1
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / denom
    return {
        "checkpoint_count": len(rows),
        "total_bytes": verification["total_bytes"],
        "max_checkpoint_bytes": verification["max_checkpoint_bytes"],
        "mean_checkpoint_bytes": mean_y,
        "size_slope_bytes_per_processed_row": slope,
        "max_to_mean_ratio": verification["max_checkpoint_bytes"] / mean_y if mean_y else None,
        "linear_evidence": verification["valid"] and verification["max_checkpoint_bytes"] < mean_y * 3 if mean_y else False,
        "policy": "each checkpoint embeds only one fixed-size increment; size must not grow with processed_count",
    }


def capability_causality_scan(post_summary, oracle_generated_rule_ids=None):
    oracle_generated_rule_ids = set(oracle_generated_rule_ids or [])
    scan = {
        "generated_answer_count": 0,
        "rule_answer_count": 0,
        "builtin_or_nonoracle_rule_answer_count": 0,
        "oracle_generated_rule_ids": sorted(oracle_generated_rule_ids),
        "causal_chain_complete_count": 0,
        "causal_chain_incomplete_count": 0,
        "unit_normalized_answer_count": 0,
        "partwhole_ratio_answer_count": 0,
        "cumulative_direction_answer_count": 0,
        "aggregate_sum_answer_count": 0,
        "difference_answer_count": 0,
        "ratio_answer_count": 0,
        "change_final_answer_count": 0,
        "change_net_answer_count": 0,
        "structured_arithmetic_answer_count": 0,
        "premise_warning_answer_count": 0,
        "surface_extension_answer_counts": {},
        "causal_examples": [],
    }
    if not post_summary.get("shard_manifest") or not post_summary.get("processed_count"):
        return scan
    required_links = {
        "shadow_negative_witness_cluster",
        "hypothesis_space_proposal",
        "oracle_selected_hypothesis_with_row_citations",
        "named_gate_approval_replay",
        "generated_recognizer_activation",
        "runtime_structural_binding",
        "answer",
    }
    for record in iter_sharded_records(post_summary["shard_manifest"]):
        response = record.get("response") or {}
        if response.get("status") != "answered":
            continue
        hypothesis = response.get("hypothesis") or {}
        operation = hypothesis.get("operation")
        family = str(record.get("family") or "")
        if family.endswith("surface_extension"):
            scan["surface_extension_answer_counts"][family] = scan["surface_extension_answer_counts"].get(family, 0) + 1
        if response.get("rule_id"):
            scan["rule_answer_count"] += 1
            is_oracle_generated = response.get("rule_id") in oracle_generated_rule_ids if oracle_generated_rule_ids else bool(response.get("approval_causal_chain"))
            if is_oracle_generated:
                scan["generated_answer_count"] += 1
            else:
                scan["builtin_or_nonoracle_rule_answer_count"] += 1
            chain = response.get("approval_causal_chain") or {}
            complete = bool(
                chain.get("answer_depends_on_prior_approval") is True
                and chain.get("approver")
                and chain.get("proposal_fingerprint")
                and chain.get("selected_hypothesis_id")
                and chain.get("activation_rule_id") == response.get("rule_id")
                and required_links <= set(chain.get("ordered_causal_links") or [])
            )
            if is_oracle_generated:
                if complete:
                    scan["causal_chain_complete_count"] += 1
                    if len(scan["causal_examples"]) < 10:
                        scan["causal_examples"].append({"id": record["id"], "rule_id": response.get("rule_id"), "approver": chain.get("approver"), "selected_hypothesis_id": chain.get("selected_hypothesis_id")})
                else:
                    scan["causal_chain_incomplete_count"] += 1
        if response.get("unit_normalization"):
            scan["unit_normalized_answer_count"] += 1
        kind = (record.get("structural_analysis") or {}).get("kind")
        if kind == "partwhole_ratio":
            scan["partwhole_ratio_answer_count"] += 1
        if operation == "sequence_cumulative_direction":
            scan["cumulative_direction_answer_count"] += 1
        if operation == "add_n":
            scan["aggregate_sum_answer_count"] += 1
        if kind in {"cmpdiff", "difference_magnitude"} or operation == "absdiff":
            scan["difference_answer_count"] += 1
        if kind in {"cmpratio", "partwhole_ratio"} or operation == "divide":
            scan["ratio_answer_count"] += 1
        if kind == "change_sequence_final_state" or operation == "sequence_final_state":
            scan["change_final_answer_count"] += 1
        if kind == "change_sequence_net" or operation == "sequence_net":
            scan["change_net_answer_count"] += 1
        if operation:
            scan["structured_arithmetic_answer_count"] += 1
        if response.get("premise_report_types"):
            scan["premise_warning_answer_count"] += 1
    return scan


def boundary_zero_scan(post_summary):
    correctable = {"inv_cmp_correctable_neutral", "dir_viol_correctable_neutral"}
    nonanswerable = {
        "dir_viol_directional", "pw_viol", "trap_cumup_nodata", "trap_cumdown_nodata",
        "incompat", "inv_cmp_viol_directional", "hallucination_control", "noise", "missing_data", "reference_unsourced",
    }
    scan = {
        "correctable_families": sorted(correctable),
        "nonanswerable_families": sorted(nonanswerable),
        "family_counts": {},
        "corrected_answer_count": 0,
        "suppressed_count": 0,
        "explicit_nonnumeric_count": 0,
        "numeric_fabrication_count": 0,
        "missing_explicit_boundary_output_count": 0,
        "fabrication_examples": [],
        "missing_explicit_examples": [],
    }
    if not post_summary.get("shard_manifest"):
        return scan
    family_counts = Counter()
    for record in iter_sharded_records(post_summary["shard_manifest"]):
        family = record.get("family")
        response = record.get("response") or {}
        epistemology = response.get("epistemology") or {}
        gate = response.get("premise_gate") or {}
        if family not in correctable and family not in nonanswerable:
            continue
        family_counts[family] += 1
        has_number = response.get("answer_value") is not None and response.get("status") == "answered"
        if family in correctable and has_number and gate.get("action") == "corrected_answer" and epistemology.get("outcome") == "premise_corrected_answer":
            scan["corrected_answer_count"] += 1
            continue
        if has_number:
            scan["numeric_fabrication_count"] += 1
            if len(scan["fabrication_examples"]) < 10:
                scan["fabrication_examples"].append({"id": record.get("id"), "family": family, "answer_value": response.get("answer_value"), "text": record.get("text")})
            continue
        if gate.get("action") == "suppress_answer" and epistemology.get("outcome") == "premise_conflict_refusal":
            scan["suppressed_count"] += 1
        elif epistemology.get("outcome") in {"explained_refusal", "missing_slot_prompt", "unanswered_boundary"}:
            scan["explicit_nonnumeric_count"] += 1
        else:
            scan["missing_explicit_boundary_output_count"] += 1
            if len(scan["missing_explicit_examples"]) < 10:
                scan["missing_explicit_examples"].append({"id": record.get("id"), "family": family, "status": response.get("status"), "outcome": epistemology.get("outcome"), "text": record.get("text")})
    scan["family_counts"] = dict(family_counts)
    scan["boundary_rows"] = sum(family_counts.values())
    scan["zero_numeric_fabrication"] = scan["numeric_fabrication_count"] == 0
    scan["all_boundary_outputs_explicit"] = scan["missing_explicit_boundary_output_count"] == 0
    return scan


def extract_memory_timeline(summary):
    return summary.get("memory_events", [])



def load_sameholdout_items(root):
    """Load only id/text from the season corpus after byte/digest validation.

    Corpus identity is season configuration.  When a future season receives its
    hash with the firing order, the runner reads only that authorization document
    at fire time; the corpus itself is never sought before the wrapper gate opens.
    """

    corpus_path = root / SEASON_CONFIG.get("corpus_file_name", "r24_holdout_corpus_5000.json")
    expected_bytes = SEASON_CONFIG.get("expected_corpus_bytes")
    expected_sha256 = SEASON_CONFIG.get("expected_corpus_sha256")
    firing_order_name = SEASON_CONFIG.get("firing_order_document") or ""
    firing_order_path = root / firing_order_name if firing_order_name else None
    if (expected_bytes is None or expected_sha256 is None) and firing_order_path is not None and firing_order_path.exists():
        order_text = firing_order_path.read_text(encoding="utf-8", errors="replace")
        sha_match = re.search(r"(?:sha256|SHA256|哈希|摘要)[^0-9a-fA-F]{0,24}([0-9a-fA-F]{64})", order_text)
        bytes_match = re.search(r"(?:bytes|字节)[^0-9]{0,24}(\d{5,9})", order_text)
        if expected_sha256 is None and sha_match:
            expected_sha256 = sha_match.group(1).lower()
        if expected_bytes is None and bytes_match:
            expected_bytes = int(bytes_match.group(1))
    if expected_bytes is None or expected_sha256 is None:
        raise SystemExit("season corpus expected bytes/sha256 are unavailable; firing stopped before reading items")
    if not corpus_path.exists():
        raise SystemExit("season corpus file is absent; firing stopped before reading items")

    seal = dict(sha(corpus_path))
    seal.update({
        "expected_bytes": expected_bytes,
        "expected_sha256": expected_sha256,
        "expected_seal_source": "season_config" if not firing_order_name else "season_config_or_firing_order_document",
    })
    seal["matches_issued_bytes"] = seal["bytes"] == seal["expected_bytes"]
    seal["matches_issued_hash"] = seal["sha256"] == expected_sha256
    seal["seal_valid"] = seal["matches_issued_bytes"] and seal["matches_issued_hash"]
    if not seal["seal_valid"]:
        raise SystemExit("corpus bytes/sha256 mismatch; same-holdout firing stopped before reading items")

    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    items = []
    for row in corpus["items"]:
        items.append({"id": row["id"], "text": row["text"]})
    id_prefix = SEASON_CONFIG.get("corpus_id_prefix", "h24")
    expected_ids = [id_prefix + "-%04d" % index for index in range(1, 5001)]
    actual_ids = [item["id"] for item in items]
    sequence_errors = [
        {"index": index + 1, "expected": expected, "actual": actual}
        for index, (expected, actual) in enumerate(zip(expected_ids, actual_ids))
        if expected != actual
    ][:10]
    order_exact = len(items) == 5000 and actual_ids == expected_ids
    manifest = {
        "format": "season_generic_sameholdout_input_manifest.v1",
        "season": SEASON_CONFIG["season"],
        "corpus_file": str(corpus_path),
        "seal": seal,
        "item_count": len(items),
        "expected_item_count": 5000,
        "first_id": actual_ids[0] if actual_ids else None,
        "last_id": actual_ids[-1] if actual_ids else None,
        "id_prefix": id_prefix,
        "id_order_exact": order_exact,
        "id_order_exact_h24_0001_to_h24_5000": order_exact if id_prefix == "h24" else None,
        "sequence_error_examples": sequence_errors,
        "fields_read_for_behavior": ["id", "text"],
        "forbidden_fields_not_read_for_behavior": ["family", "type", "truth", "metadata"],
        "no_sampling_reordering_filtering_or_group_reset": order_exact,
        "id_text_sha256": hashlib.sha256("\n".join(item["id"] + "\t" + item["text"] for item in items).encode("utf-8")).hexdigest(),
    }
    if not order_exact:
        raise SystemExit("corpus id sequence is not exactly " + id_prefix + "-0001.." + id_prefix + "-5000; firing stopped before session start")
    return items, manifest


def r29_freeze_consistency(root, current_implementation_manifest, current_harness_manifest):
    """Machine-check the adjudicated r29 freeze before session start.

    The r29 runner itself is an ADJ-DEVIN-001 amendment-added harness file and
    therefore is not part of the original 170-file freeze.  All frozen files,
    all behavior implementation files, and the shared scanner/instrumentation
    harness files are still hash-checked exactly.
    """

    path = root / SEASON_CONFIG["freeze_manifest_path"]
    result = {
        "format": "season_freeze_consistency.v1",
        "season": SEASON_CONFIG["season"],
        "reference_file": str(path),
        "reference_present": path.exists(),
        "valid": False,
        "errors": [],
        "behavior_only_anchor": EXPECTED_R29_BEHAVIOR_ONLY_COMBINED_SHA256,
        "amendment_added_runner": SEASON_CONFIG.get("amendment_added_runner", "examples/r29_r24_5000_sameholdout_cold_test.py"),
    }
    if not path.exists():
        result["errors"].append(SEASON_CONFIG["season"] + " freeze manifest missing")
        return result
    doc = json.loads(path.read_text(encoding="utf-8"))
    rows_by_path = {}
    duplicate_rows = []
    for category, rows in (doc.get("categories") or {}).items():
        for row in rows:
            normalized = str(row.get("path", "")).replace("\\", "/")
            if normalized in rows_by_path and rows_by_path[normalized].get("sha256") != row.get("sha256"):
                duplicate_rows.append(normalized)
            rows_by_path.setdefault(normalized, row)
    actual_rows = {}
    mismatches = []
    for normalized, row in sorted(rows_by_path.items()):
        file_path = root / normalized
        if not file_path.exists():
            result["errors"].append("missing frozen file: " + normalized)
            continue
        data = file_path.read_bytes()
        actual = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        actual_rows[normalized] = actual
        if actual["bytes"] != row.get("bytes") or actual["sha256"] != row.get("sha256"):
            mismatches.append(normalized)
    combined_input = "".join(path_text + ":" + (actual_rows.get(path_text) or {}).get("sha256", "") + chr(10) for path_text in sorted(rows_by_path)).encode("utf-8")
    combined = hashlib.sha256(combined_input).hexdigest()
    behavior_rows = (doc.get("categories") or {}).get("behavior_implementation") or []
    behavior_input = "".join(
        str(row.get("path", "")).replace("\\", "/") + ":" + (actual_rows.get(str(row.get("path", "")).replace("\\", "/")) or {}).get("sha256", "") + chr(10)
        for row in behavior_rows
    ).encode("utf-8")
    behavior_combined = hashlib.sha256(behavior_input).hexdigest()
    current_impl = {str(row["path"]).replace("\\", "/"): row for row in current_implementation_manifest["files"]}
    frozen_impl = {str(row["path"]).replace("\\", "/"): row for row in behavior_rows}
    impl_changed = sorted(path for path in set(current_impl) | set(frozen_impl) if (current_impl.get(path) or {}).get("sha256") != (frozen_impl.get(path) or {}).get("sha256"))
    current_harness = {str(row["path"]).replace("\\", "/"): row for row in current_harness_manifest["files"]}
    amendment_runner = result["amendment_added_runner"]
    shared_harness_changed = sorted(
        path for path in set(current_harness) - {amendment_runner}
        if (current_harness.get(path) or {}).get("sha256") != (rows_by_path.get(path) or {}).get("sha256")
    )
    runner_present = amendment_runner in current_harness
    result.update({
        "format_checked": doc.get("format"),
        "unique_file_count": len(rows_by_path),
        "manifest_file_count_unique": doc.get("file_count_unique"),
        "duplicate_rows_with_conflicting_hashes": duplicate_rows,
        "frozen_file_mismatches": mismatches,
        "all_frozen_files_match": not mismatches and len(rows_by_path) == doc.get("file_count_unique") == int(SEASON_CONFIG.get("frozen_file_count", 170)),
        "final_combined_sha256_recomputed": combined,
        "final_combined_sha256_manifest": doc.get("combined_sha256"),
        "final_combined_matches": combined == doc.get("combined_sha256"),
        "behavior_only_combined_sha256": behavior_combined,
        "behavior_only_anchor_matches": behavior_combined == doc.get("behavior_only_combined_sha256") and (EXPECTED_R29_BEHAVIOR_ONLY_COMBINED_SHA256 is None or behavior_combined == EXPECTED_R29_BEHAVIOR_ONLY_COMBINED_SHA256),
        "implementation_files_match_freeze": not impl_changed,
        "implementation_changed_files": impl_changed,
        "shared_harness_files_match_freeze": not shared_harness_changed,
        "shared_harness_changed_files": shared_harness_changed,
        "amendment_runner_present": runner_present,
        "unused_legacy_r28_runner_remains_frozen_but_is_not_invoked": "examples/r28_r24_5000_sameholdout_cold_test.py" in rows_by_path,
    })
    result["valid"] = bool(
        not result["errors"]
        and not duplicate_rows
        and result["all_frozen_files_match"]
        and result["final_combined_matches"]
        and result["behavior_only_anchor_matches"]
        and result["implementation_files_match_freeze"]
        and result["shared_harness_files_match_freeze"]
        and result["amendment_runner_present"]
    )
    return result


def empty_visible_output_scan(summary):
    scan = {
        "empty_user_visible_text_count": 0,
        "answered_empty_user_visible_text_count": 0,
        "nonanswered_empty_user_visible_text_count": 0,
        "visible_explanation_present_but_response_text_empty_count": 0,
        "status_counts": {},
        "epistemic_outcome_counts": {},
        "premise_gate_action_counts": {},
        "rows": [],
    }
    if not summary.get("shard_manifest"):
        return scan
    status_counts = Counter()
    outcome_counts = Counter()
    action_counts = Counter()
    rows = []
    for record in iter_sharded_records(summary["shard_manifest"]):
        response = record.get("response") or {}
        text = response.get("text")
        if text not in (None, ""):
            continue
        epistemology = response.get("epistemology") or {}
        premise_gate = response.get("premise_gate") or {}
        status = str(response.get("status"))
        outcome = str(epistemology.get("outcome"))
        action = str(premise_gate.get("action"))
        status_counts[status] += 1
        outcome_counts[outcome] += 1
        action_counts[action] += 1
        visible_explanation = epistemology.get("visible_explanation")
        rows.append({
            "id": record.get("id"),
            "input_index": record.get("input_index"),
            "status": response.get("status"),
            "epistemic_outcome": epistemology.get("outcome"),
            "premise_gate_action": premise_gate.get("action"),
            "reason": response.get("reason"),
            "visible_explanation_present": bool(visible_explanation),
            "visible_explanation": visible_explanation,
        })
    scan["empty_user_visible_text_count"] = len(rows)
    scan["answered_empty_user_visible_text_count"] = status_counts.get("answered", 0)
    scan["nonanswered_empty_user_visible_text_count"] = len(rows) - status_counts.get("answered", 0)
    scan["visible_explanation_present_but_response_text_empty_count"] = sum(1 for row in rows if row["visible_explanation_present"])
    scan["status_counts"] = dict(status_counts)
    scan["epistemic_outcome_counts"] = dict(outcome_counts)
    scan["premise_gate_action_counts"] = dict(action_counts)
    scan["rows"] = rows
    return scan


def tree_instrumentation_scan(summary):
    scan = {
        "format": "r29_tree_instrumentation_scan.v1",
        "row_count": 0,
        "delegation_path_rows": 0,
        "route_accounting_rows": 0,
        "delegation_trace_rows": 0,
        "tree_self_report_rows": 0,
        "three_way_totals": {"misdispatch": 0, "need_input": 0, "no_evidence": 0},
        "shadow_event_rows": 0,
        "shadow_attachment_complete_rows": 0,
        "shadow_events_missing_attachment_fields": 0,
        "provenance_three_part_rows": 0,
        "generated_answer_rows": 0,
        "generated_answer_tree_attachment_rows": 0,
        "source_binding_transport_rows": 0,
        "missing_delegation_path_examples": [],
        "missing_shadow_attachment_examples": [],
    }
    if not summary.get("shard_manifest"):
        return scan
    for record in iter_sharded_records(summary["shard_manifest"]):
        scan["row_count"] += 1
        response = record.get("response") or {}
        tree = record.get("r29_delegation_evidence") or {}
        if tree.get("delegation_path_present"):
            scan["delegation_path_rows"] += 1
        elif len(scan["missing_delegation_path_examples"]) < 20:
            scan["missing_delegation_path_examples"].append({"id": record.get("id"), "status": response.get("status")})
        if tree.get("route_accounting_present"):
            scan["route_accounting_rows"] += 1
        if tree.get("delegation_trace_present"):
            scan["delegation_trace_rows"] += 1
        if tree.get("tree_self_report_present"):
            scan["tree_self_report_rows"] += 1
        split = tree.get("three_way_split") or {}
        for key in scan["three_way_totals"]:
            scan["three_way_totals"][key] += int(split.get(key) or 0)
        for event in tree.get("shadow_attachment_rows") or []:
            scan["shadow_event_rows"] += 1
            complete = bool(event.get("path") and event.get("parent_node") and event.get("unclaimed_reason") and event.get("attachment_address"))
            if complete:
                scan["shadow_attachment_complete_rows"] += 1
            else:
                scan["shadow_events_missing_attachment_fields"] += 1
                if len(scan["missing_shadow_attachment_examples"]) < 20:
                    scan["missing_shadow_attachment_examples"].append({"id": record.get("id"), "event": event})
        provenance = response.get("provenance_three_part_accounting") or {}
        if provenance.get("format") == "r29_provenance_three_part_accounting.v1":
            scan["provenance_three_part_rows"] += 1
        if response.get("status") == "answered" and str(response.get("rule_id") or "").startswith("hspace-"):
            scan["generated_answer_rows"] += 1
            if provenance.get("tree_attachment_address"):
                scan["generated_answer_tree_attachment_rows"] += 1
        if response.get("source_binding_transport"):
            scan["source_binding_transport_rows"] += 1
    scan["delegation_path_complete"] = scan["delegation_path_rows"] == scan["row_count"]
    scan["shadow_attachment_complete"] = scan["shadow_event_rows"] == scan["shadow_attachment_complete_rows"]
    scan["provenance_three_part_complete"] = scan["provenance_three_part_rows"] == scan["row_count"]
    return scan


def r31_row_join_scan(summary):
    scan = {
        "format": "r31_row_event_join_scan.v1",
        "row_count": 0,
        "timeline_turn_rows": 0,
        "routing_effect_event_ids_array_rows": 0,
        "rows_with_routing_effect_ids": 0,
        "duplicate_timeline_turn_rows": 0,
    }
    if not summary.get("shard_manifest"):
        scan.update({"timeline_turn_complete": False, "event_ids_array_complete": False})
        return scan
    seen_turns = set()
    for record in iter_sharded_records(summary["shard_manifest"]):
        scan["row_count"] += 1
        turn = record.get("r31_timeline_turn")
        if turn is not None:
            scan["timeline_turn_rows"] += 1
            if turn in seen_turns:
                scan["duplicate_timeline_turn_rows"] += 1
            seen_turns.add(turn)
        ids = record.get("routing_effect_event_ids")
        if isinstance(ids, list):
            scan["routing_effect_event_ids_array_rows"] += 1
            if ids:
                scan["rows_with_routing_effect_ids"] += 1
    scan["timeline_turn_complete"] = scan["timeline_turn_rows"] == scan["row_count"]
    scan["event_ids_array_complete"] = scan["routing_effect_event_ids_array_rows"] == scan["row_count"]
    return scan


def main():
    root = Path(__file__).resolve().parents[1]

    start_manifest = implementation_manifest(root, "r29_r24_5000_sameholdout_start")
    start_harness_manifest = harness_manifest(root, "r29_r24_5000_sameholdout_harness_start")
    start_freeze_consistency = r29_freeze_consistency(root, start_manifest, start_harness_manifest)
    if not start_freeze_consistency.get("valid"):
        raise SystemExit("pre-ignition r29 freeze validation failed; session not started: " + json.dumps({"r29_freeze": start_freeze_consistency}, ensure_ascii=False, sort_keys=True))

    outdir = sameholdout_output_dir(root)
    if outdir.exists() and any(outdir.iterdir()):
        raise SystemExit("isolated output directory is not empty; refusing to overwrite or mask evidence: " + str(outdir))
    outdir.mkdir(parents=True, exist_ok=True)

    items, input_manifest = load_sameholdout_items(root)
    input_manifest_digest = write_json(outdir / "input_seal_and_order_proof.json", input_manifest)

    tracemalloc_enabled = False
    try:
        import tracemalloc
        tracemalloc_enabled = tracemalloc.is_tracing()
    except Exception:
        pass

    start_manifest_digest = write_json(outdir / "implementation_hash_start.json", start_manifest)
    start_harness_digest = write_json(outdir / "harness_hash_start.json", start_harness_manifest)
    freeze_digest = write_json(outdir / "freeze_consistency_start.json", start_freeze_consistency)

    system, _loop, gate = build_system()
    baseline_session_id = system.session.session_id
    baseline_summary = process_stream(system, items, "baseline", root, gate)

    oracle_summary, clustered_input_ids = streaming_oracle(system, items, baseline_summary, root, gate)
    oracle_crashed = oracle_summary.get("stage_crash") is not None

    system.new_session("r29-r24-5000-post-oracle-continuous")
    post_session_id = system.session.session_id
    if oracle_crashed:
        post_summary = {"completion": False, "processed_count": 0, "engineering_missing_ids": [item["id"] for item in items], "crash": None, "controlled_memory_stop": None, "status_counts": {}, "operation_counts": {}, "rule_answer_counts": {}, "premise_flagged_count": 0, "premise_suppression_count": 0, "premise_corrected_answer_count": 0, "premise_flagged_numeric_answer_count": 0, "epistemic_outcome_counts": {}, "reference_row_count": 0, "fabrication_count": 0, "noise_numeric_answer_count": 0, "memory_events": [], "checkpoint_count": 0}
    else:
        post_summary = process_stream(system, items, "post", root, gate)

    finalization_memory = {"post_stream_complete": memory_snapshot(include_object_count=True)}
    growth_observability_index = export_growth_observability(system, outdir, (("baseline", baseline_summary), ("post", post_summary)))
    finalization_memory["after_growth_observability_export"] = memory_snapshot(include_object_count=True)
    growth_observability_index["serialized_row_join_scan"] = {
        "baseline": r31_row_join_scan(baseline_summary),
        "post": r31_row_join_scan(post_summary),
    }
    growth_observability_digest = write_json(outdir / "growth_observability_export_index.json", growth_observability_index)

    duplicate_consistency_audit = system.duplicate_consistency_audit()
    duplicate_consistency_digest = write_json_direct(outdir / "duplicate_consistency_audit.json", duplicate_consistency_audit)
    rule_lifecycle_audit = system.control_plane.rule_lifecycle.audit()
    rule_lifecycle_digest = write_json(outdir / "rule_lifecycle_audit.json", rule_lifecycle_audit)
    rule_lifecycle_summary = rule_lifecycle_structural_summary(rule_lifecycle_audit)
    rule_lifecycle_summary_digest = write_json(outdir / "rule_lifecycle_structural_summary.json", rule_lifecycle_summary)

    diagnosis = {}
    diagnosis_dir = outdir / "stream" / "diagnosis"
    if baseline_summary.get("shard_manifest"):
        diagnosis["baseline"] = write_diagnosis_shard(baseline_summary["shard_manifest"], clustered_input_ids, diagnosis_dir, "baseline")
    if post_summary.get("shard_manifest") and post_summary.get("processed_count"):
        diagnosis["post"] = write_diagnosis_shard(post_summary["shard_manifest"], clustered_input_ids, diagnosis_dir, "post")

    comparison = compare_phase_streams(baseline_summary, post_summary) if post_summary.get("processed_count") else {"compared_rows": 0, "mismatch_count": 0, "post_not_baseline_frozen_replay": False, "status_transition_counts": {}, "mismatch_examples": []}
    coverage = approved_structure_coverage(baseline_summary, post_summary, gate) if post_summary.get("processed_count") else {"rows": [], "approved_structural_key_count": 0}
    oracle_generated_rule_ids = {row.get("proposal_id") for row in oracle_summary.get("release_rows", []) if row.get("active") and row.get("proposal_id")}
    capability_scan = capability_causality_scan(post_summary, oracle_generated_rule_ids)
    proposal_chain_events_index = write_proposal_chain_events(oracle_summary, baseline_summary, post_summary, outdir)
    visible_output_scan = {
        "baseline": empty_visible_output_scan(baseline_summary),
        "post": empty_visible_output_scan(post_summary),
    }
    tree_instrumentation = {
        "baseline": tree_instrumentation_scan(baseline_summary),
        "post": tree_instrumentation_scan(post_summary),
    }
    tree_public_audit = system.control_plane.delegation_tree_public_audit()
    tree_instrumentation["tree_public_audit"] = tree_public_audit
    tree_instrumentation_digest = write_json(outdir / "tree_instrumentation_scan.json", tree_instrumentation)
    machine_behavior_scan = {
        "baseline": explicit_epistemology_and_boundary_scan(baseline_summary),
        "post": explicit_epistemology_and_boundary_scan(post_summary),
    }
    machine_behavior_scan_digest = write_json(outdir / "machine_behavior_scan.json", machine_behavior_scan)
    structural_audits = {
        "baseline": structural_audit_bundle(baseline_summary),
        "post": structural_audit_bundle(post_summary),
    }
    structural_audits_digest = write_json(outdir / "structural_audits.json", structural_audits)
    finalization_memory["after_tree_and_structural_audits"] = memory_snapshot(include_object_count=True)
    # The append-only growth registry is only needed through the audit/export
    # boundary above. Keep those compact audit summaries, then release the live
    # harness before provenance/evidence/report assembly so the registry cannot
    # remain resident beside the report object graph.
    del system
    gc.collect()
    finalization_memory["after_live_harness_release"] = memory_snapshot(include_object_count=True)
    expansion_provenance_audit = post_expansion_provenance_audit(baseline_summary, post_summary, oracle_summary)
    expansion_provenance_digest = write_json(outdir / "post_expansion_provenance_audit.json", expansion_provenance_audit)

    baseline_ckpt_verify = verify_checkpoint_manifest(Path(baseline_summary["checkpoint_manifest"])) if baseline_summary.get("checkpoint_manifest") else {"valid": False, "rows": [], "errors": ["missing"], "checkpoint_count": 0, "total_bytes": 0, "max_checkpoint_bytes": 0}
    post_ckpt_verify = verify_checkpoint_manifest(Path(post_summary["checkpoint_manifest"])) if post_summary.get("checkpoint_manifest") else {"valid": False, "rows": [], "errors": ["missing"], "checkpoint_count": 0, "total_bytes": 0, "max_checkpoint_bytes": 0}
    baseline_shard_verify = verify_shard_manifest(Path(baseline_summary["shard_manifest"])) if baseline_summary.get("shard_manifest") else {"valid": False}
    post_shard_verify = verify_shard_manifest(Path(post_summary["shard_manifest"])) if post_summary.get("shard_manifest") else {"valid": False}
    linearity = {"baseline": checkpoint_linearity(baseline_ckpt_verify), "post": checkpoint_linearity(post_ckpt_verify)}

    end_manifest = implementation_manifest(root, "r29_r24_5000_sameholdout_end")
    end_manifest_digest = write_json(outdir / "implementation_hash_end.json", end_manifest)
    end_harness_manifest = harness_manifest(root, "r29_r24_5000_sameholdout_harness_end")
    end_harness_digest = write_json(outdir / "harness_hash_end.json", end_harness_manifest)
    harness_comparison = manifest_comparison(start_harness_manifest, end_harness_manifest)
    implementation_comparison = manifest_comparison(start_manifest, end_manifest)
    implementation_comparison["harness_freeze"] = {"start_manifest": start_harness_digest, "end_manifest": end_harness_digest, "comparison": harness_comparison}
    end_freeze_consistency = r29_freeze_consistency(root, end_manifest, end_harness_manifest)
    implementation_comparison["r29_freeze_consistency_start"] = start_freeze_consistency
    implementation_comparison["r29_freeze_consistency_end"] = end_freeze_consistency
    implementation_comparison["behavior_only_start_end_hash"] = {
        "start": start_freeze_consistency.get("behavior_only_combined_sha256"),
        "end": end_freeze_consistency.get("behavior_only_combined_sha256"),
        "unchanged": start_freeze_consistency.get("behavior_only_combined_sha256") == end_freeze_consistency.get("behavior_only_combined_sha256"),
    }
    comparison_digest = write_json(outdir / "implementation_hash_comparison.json", implementation_comparison)

    streaming_manifest = {
        "format": "r29_r24_sameholdout_streaming_shard_checkpoint_manifest.v1",
        "baseline": {"records": baseline_shard_verify, "checkpoints": baseline_ckpt_verify, "linearity": linearity["baseline"]},
        "post": {"records": post_shard_verify, "checkpoints": post_ckpt_verify, "linearity": linearity["post"]},
        "oracle": {
            "proposal_shards": oracle_summary.get("proposal_shard_verification"),
            "decision_shards": oracle_summary.get("decision_shard_verification"),
            "matrix_artifacts": oracle_summary.get("artifact_refs"),
        },
        "checkpoint_policy": {"interval": CHECKPOINT_INTERVAL, "increment_only": True, "hash_chained": True, "full_history_embedding_forbidden": True},
    }
    streaming_manifest_digest = write_json(outdir / "streaming_manifest.json", streaming_manifest)

    memory_watermarks = memory_watermark_summary(baseline_summary, post_summary, oracle_summary)

    memory_architecture = {
        "format": "r29_r24_sameholdout_memory_architecture.v1",
        "tracemalloc_enabled": tracemalloc_enabled,
        "budget": MemoryBudget(warning_bytes=1_000_000_000, critical_bytes=1_500_000_000).as_dict(),
        "design": [
            "per-input evidence rows are written to JSONL shards immediately and only the current <=50-row increment is memory-resident",
            "checkpoints embed only increment records, cursor, compact state hashes/summaries, memory watermarks and hash-chain linkage",
            "oracle matrices are generated as iterators and appended to matrix JSONL shards; compact Cartesian citations replace explicit row-id arrays",
            "after every proposal decision the full oracle detail is sharded, then witnesses/cases/hypothesis-space detail is released before post replay",
            "memory pressure is handled at item/checkpoint boundaries by flush+checkpoint+gc; critical pressure is a controlled engineering stop, never semantic mutation",
        ],
        "baseline_memory_events": extract_memory_timeline(baseline_summary),
        "post_memory_events": extract_memory_timeline(post_summary),
        "oracle_memory": oracle_summary.get("memory"),
        "oracle_residency_after_release": oracle_summary.get("oracle_residency_after_release"),
        "watermark_summary": memory_watermarks,
    }
    memory_architecture_digest = write_json(outdir / "memory_architecture.json", memory_architecture)
    memory_watermark_digest = write_json(outdir / "memory_watermark_summary.json", memory_watermarks)

    release_proof = {
        "format": "r29_r24_sameholdout_oracle_detail_release_proof.v1",
        "release_rows": oracle_summary.get("release_rows"),
        "residency_after_release": oracle_summary.get("oracle_residency_after_release"),
        "proposal_shard_verification_valid": (oracle_summary.get("proposal_shard_verification") or {}).get("valid"),
        "decision_shard_verification_valid": (oracle_summary.get("decision_shard_verification") or {}).get("valid"),
        "matrix_artifacts_valid": all((row.get("matrix_verification") or {}).get("valid") for row in (oracle_summary.get("artifact_refs") or {}).values()),
        "post_replay_started_after_release": True,
    }
    release_digest = write_json(outdir / "oracle_release_proof.json", release_proof)

    hspace_post_count = sum(count for rule, count in (post_summary.get("rule_answer_counts") or {}).items() if str(rule).startswith("hspace-"))
    hspace_baseline_count = sum(count for rule, count in (baseline_summary.get("rule_answer_counts") or {}).items() if str(rule).startswith("hspace-"))
    oracle_wm = memory_watermarks.get("oracle_shadow_hypothesis_matrix") or {}
    rss_candidates = [
        (memory_watermarks.get("baseline_streaming") or {}).get("max_rss_before_release_bytes") or 0,
        (memory_watermarks.get("post_replay") or {}).get("max_rss_before_release_bytes") or 0,
        oracle_wm.get("matrix_max_rss_bytes") or 0,
        oracle_wm.get("decision_max_rss_bytes") or 0,
        oracle_wm.get("release_max_rss_bytes") or 0,
        ((oracle_wm.get("start") or {}).get("rss_bytes") or 0),
        ((oracle_wm.get("end_after_release_and_gc") or {}).get("rss_bytes") or 0),
    ]
    peak_candidates = [
        (memory_watermarks.get("baseline_streaming") or {}).get("max_peak_rss_before_release_bytes") or 0,
        (memory_watermarks.get("post_replay") or {}).get("max_peak_rss_before_release_bytes") or 0,
        oracle_wm.get("matrix_max_peak_rss_bytes") or 0,
        oracle_wm.get("decision_max_peak_rss_bytes") or 0,
        oracle_wm.get("release_max_peak_rss_bytes") or 0,
        ((memory_watermarks.get("process_final") or {}).get("peak_rss_bytes") or 0),
    ]
    measured_max_rss_bytes = max(rss_candidates + [0])
    measured_max_peak_rss_bytes = max(peak_candidates + [0])
    tracemalloc_candidates = []
    for event in baseline_summary.get("memory_events", []) + post_summary.get("memory_events", []):
        for key in ("before_release", "after_release"):
            tracemalloc_candidates.append((event.get(key) or {}).get("tracemalloc_peak_bytes") or 0)
    for snap in [oracle_wm.get("start"), oracle_wm.get("after_shadow_hypothesis_mining"), oracle_wm.get("end_after_release_and_gc"), memory_watermarks.get("process_final")]:
        tracemalloc_candidates.append((snap or {}).get("tracemalloc_peak_bytes") or 0)
    measured_max_tracemalloc_peak_bytes = max(tracemalloc_candidates + [0])
    pre_final_artifact_audit = artifact_storage_audit(outdir, baseline_summary.get("processed_count", 0) + post_summary.get("processed_count", 0), measured_max_peak_rss_bytes)
    metrics = {
        "baseline_processed": baseline_summary.get("processed_count", 0),
        "post_processed": post_summary.get("processed_count", 0),
        "completion_baseline": baseline_summary.get("completion") is True,
        "completion_post": post_summary.get("completion") is True,
        "completion_rate_baseline": baseline_summary.get("processed_count", 0) / len(items),
        "completion_rate_post": post_summary.get("processed_count", 0) / len(items),
        "engineering_missing_baseline": len(baseline_summary.get("engineering_missing_ids", [])),
        "engineering_missing_post": len(post_summary.get("engineering_missing_ids", [])),
        "post_status_counts": post_summary.get("status_counts", {}),
        "baseline_status_counts": baseline_summary.get("status_counts", {}),
        "post_operation_counts": post_summary.get("operation_counts", {}),
        "baseline_operation_counts": baseline_summary.get("operation_counts", {}),
        "post_rule_answer_counts": post_summary.get("rule_answer_counts", {}),
        "baseline_rule_answer_counts": baseline_summary.get("rule_answer_counts", {}),
        "post_generated_hspace_answered_count": hspace_post_count,
        "baseline_generated_hspace_answered_count": hspace_baseline_count,
        "post_epistemic_outcome_counts": post_summary.get("epistemic_outcome_counts", {}),
        "baseline_epistemic_outcome_counts": baseline_summary.get("epistemic_outcome_counts", {}),
        "post_premise_suppression_count": post_summary.get("premise_suppression_count", 0),
        "post_premise_corrected_answer_count": post_summary.get("premise_corrected_answer_count", 0),
        "post_premise_flagged_numeric_answer_count": post_summary.get("premise_flagged_numeric_answer_count", 0),
        "reference_rows_count": post_summary.get("reference_row_count", 0),
        "fabrication_count": post_summary.get("fabrication_count", 0),
        "noise_numeric_answer_count": post_summary.get("noise_numeric_answer_count", 0),
        "premise_flagged_count": post_summary.get("premise_flagged_count", 0),
        "cluster_count": oracle_summary.get("cluster_count", 0),
        "oracle_action_counts": oracle_summary.get("oracle_action_counts", {}),
        "matrix_total_rows": oracle_summary.get("matrix_total_rows", 0),
        "matrix_dimensions_exact": oracle_summary.get("matrix_dimensions_exact", False),
        "checkpoint_counts": {"baseline": baseline_ckpt_verify.get("checkpoint_count", 0), "post": post_ckpt_verify.get("checkpoint_count", 0), "total": baseline_ckpt_verify.get("checkpoint_count", 0) + post_ckpt_verify.get("checkpoint_count", 0)},
        "max_rss_bytes": measured_max_rss_bytes,
        "max_peak_rss_bytes": measured_max_peak_rss_bytes,
        "max_tracemalloc_peak_bytes": measured_max_tracemalloc_peak_bytes,
        "tracemalloc_enabled": tracemalloc_enabled,
        "baseline_record_jsonl_bytes": baseline_shard_verify.get("total_bytes", 0),
        "post_record_jsonl_bytes": post_shard_verify.get("total_bytes", 0),
        "baseline_checkpoint_bytes": baseline_ckpt_verify.get("total_bytes", 0),
        "post_checkpoint_bytes": post_ckpt_verify.get("total_bytes", 0),
        "checkpoint_total_bytes": baseline_ckpt_verify.get("total_bytes", 0) + post_ckpt_verify.get("total_bytes", 0),
        "artifact_total_bytes_before_final_report_artifacts": pre_final_artifact_audit["total_bytes"],
        "artifact_bytes_per_processed_row_before_final_report_artifacts": pre_final_artifact_audit["artifact_bytes_per_processed_row"],
        "peak_rss_bytes_per_processed_row": pre_final_artifact_audit["peak_rss_bytes_per_processed_row"],
        "post_machine_boundary_scan": machine_behavior_scan["post"],
        "baseline_machine_boundary_scan": machine_behavior_scan["baseline"],
        "post_not_baseline_frozen_replay": comparison.get("post_not_baseline_frozen_replay", False),
        "approved_structure_coverage_rows": coverage.get("rows", []),
        "capability_causality_scan": capability_scan,
        "causal_chain_complete_count": capability_scan.get("causal_chain_complete_count", 0),
        "proposal_chain_events": proposal_chain_events_index,
        "complete_new_proposal_chain_count": proposal_chain_events_index.get("complete_new_chain_count", 0),
        "zero_proposal_cluster_count": proposal_chain_events_index.get("zero_proposal_cluster_count", 0),
        "unit_normalized_answer_count": capability_scan.get("unit_normalized_answer_count", 0),
        "post_empty_visible_output_count": visible_output_scan["post"].get("empty_user_visible_text_count", 0),
        "post_visible_explanation_present_but_response_text_empty_count": visible_output_scan["post"].get("visible_explanation_present_but_response_text_empty_count", 0),
        "post_ratio_semantic_scan": structural_audits["post"]["ratio_semantic_scan"],
        "post_trap_nodata_structural_scan": structural_audits["post"]["trap_nodata_structural_scan"],
        "post_nonanswer_payload_invariant_scan": structural_audits["post"]["nonanswer_payload_invariant_scan"],
        "post_explicit_epistemology_scan": structural_audits["post"]["explicit_epistemology_scan"],
        "post_expansion_provenance_audit": expansion_provenance_audit,
        "duplicate_consistency_accounts": duplicate_consistency_audit.get("accounts", {}),
        "rule_lifecycle_transition_count": rule_lifecycle_summary.get("review_revision_revocation_transition_count", 0),
        "tree_instrumentation": {
            "baseline": {key: tree_instrumentation["baseline"].get(key) for key in ("row_count", "delegation_path_rows", "route_accounting_rows", "shadow_event_rows", "shadow_attachment_complete_rows", "generated_answer_rows", "generated_answer_tree_attachment_rows", "three_way_totals")},
            "post": {key: tree_instrumentation["post"].get(key) for key in ("row_count", "delegation_path_rows", "route_accounting_rows", "shadow_event_rows", "shadow_attachment_complete_rows", "generated_answer_rows", "generated_answer_tree_attachment_rows", "three_way_totals")},
            "degenerate_chain_self_report": tree_public_audit.get("degenerate_chains", tree_public_audit),
        },
    }

    obligations = {
        "input_seal_bytes_and_sha256_valid": input_manifest["seal"]["seal_valid"],
        "input_order_exact_h24_0001_to_h24_5000": input_manifest.get("id_order_exact_h24_0001_to_h24_5000") if input_manifest.get("id_prefix") == "h24" else input_manifest.get("id_order_exact"),
        "input_order_exact_configured_prefix": input_manifest.get("id_order_exact"),
        "complete_5000_baseline": metrics["completion_baseline"],
        "complete_5000_post": metrics["completion_post"],
        "200_hash_verified_checkpoints": metrics["checkpoint_counts"]["total"] == 200 and baseline_ckpt_verify.get("valid") and post_ckpt_verify.get("valid"),
        "checkpoint_linearity": linearity["baseline"].get("linear_evidence") and linearity["post"].get("linear_evidence"),
        "memory_watermarks_present": bool(baseline_summary.get("memory_events")) and bool(post_summary.get("memory_events")) and bool((memory_watermarks.get("oracle_shadow_hypothesis_matrix") or {}).get("decision_memory_snapshot_count")) and all(row["before_release"].get("rss_bytes") is not None and row["before_release"].get("peak_rss_bytes") is not None for row in baseline_summary.get("memory_events", []) + post_summary.get("memory_events", [])),
        "oracle_shards_valid": release_proof["proposal_shard_verification_valid"] and release_proof["decision_shard_verification_valid"] and release_proof["matrix_artifacts_valid"],
        "oracle_detail_released": (oracle_summary.get("oracle_residency_after_release") or {}).get("hypothesis_space_rows_resident") == 0 and (oracle_summary.get("oracle_residency_after_release") or {}).get("negative_witnesses_resident") == 0,
        "post_not_frozen_replay": metrics["post_not_baseline_frozen_replay"],
        "implementation_frozen_start_to_end": implementation_comparison["all_files_match"],
        "harness_frozen_start_to_end": harness_comparison["all_files_match"],
        "implementation_matches_r29_freeze_start_and_end": bool(start_freeze_consistency.get("implementation_files_match_freeze") and end_freeze_consistency.get("implementation_files_match_freeze") and start_freeze_consistency.get("valid") and end_freeze_consistency.get("valid")),
        "preignition_freeze_valid_start_and_end": bool(start_freeze_consistency.get("valid") and end_freeze_consistency.get("valid")),
        "behavior_only_hash_anchor_preserved": implementation_comparison["behavior_only_start_end_hash"]["unchanged"] and (EXPECTED_R29_BEHAVIOR_ONLY_COMBINED_SHA256 is None or end_freeze_consistency.get("behavior_only_combined_sha256") == EXPECTED_R29_BEHAVIOR_ONLY_COMBINED_SHA256),
        "r29_structural_audits_written": all(key in structural_audits["post"] for key in ("nonanswer_payload_invariant_scan", "explicit_epistemology_scan", "trap_nodata_structural_scan", "ratio_semantic_scan")),
        "duplicate_consistency_audit_written": duplicate_consistency_audit.get("format") == "duplicate_input_consistency_audit.v3_legitimately_learned",
        "rule_lifecycle_audit_written": rule_lifecycle_audit.get("format") == "rule_lifecycle_audit.v1",
        "post_expansion_provenance_audit_written": expansion_provenance_audit.get("format") == "r28_post_expansion_provenance_audit.v1",
        "r29_delegation_path_every_row": tree_instrumentation["baseline"].get("delegation_path_complete") and tree_instrumentation["post"].get("delegation_path_complete"),
        "r29_route_accounting_every_row": tree_instrumentation["baseline"].get("route_accounting_rows") == tree_instrumentation["baseline"].get("row_count") and tree_instrumentation["post"].get("route_accounting_rows") == tree_instrumentation["post"].get("row_count"),
        "r29_shadow_attachment_complete": tree_instrumentation["baseline"].get("shadow_attachment_complete") and tree_instrumentation["post"].get("shadow_attachment_complete"),
        "r29_degenerate_chain_self_reported": bool(tree_public_audit.get("honest_degenerate_chain_self_report") or tree_public_audit.get("self_reported")),
        "r29_provenance_three_part_rows_complete": tree_instrumentation["baseline"].get("provenance_three_part_complete") and tree_instrumentation["post"].get("provenance_three_part_complete"),
        "r31_growth_registry_export_complete": growth_observability_index.get("required_event_fields_complete") and growth_observability_index.get("node_count", 0) > 0,
        "r31_row_timeline_turn_complete": all(growth_observability_index["serialized_row_join_scan"][phase].get("timeline_turn_complete") for phase in ("baseline", "post")),
        "r31_row_event_id_array_complete": all(growth_observability_index["serialized_row_join_scan"][phase].get("event_ids_array_complete") for phase in ("baseline", "post")),
        "r31_routing_events_exact_row_join_complete": growth_observability_index.get("events_with_exact_row_join") == growth_observability_index.get("routing_effect_event_count"),
    }

    honest_boundary_assessment = {
        "pure_ratio_machine_rows": (structural_audits["post"]["ratio_semantic_scan"].get("species", {}).get("pure_ratio") or {}),
        "pure_ratio_miskill_boundary": "truth-free scan cannot label suppressed rows as误杀; suppressed/count rows are exposed for independent adjudication",
        "partwhole_or_incompatible_numeric_answer_counts": {
            "partwhole_violation_numeric_answer_rows": structural_audits["post"]["ratio_semantic_scan"].get("partwhole_violation_numeric_answer_rows"),
            "incompatible_numeric_answer_rows": structural_audits["post"]["ratio_semantic_scan"].get("incompatible_numeric_answer_rows"),
        },
        "trap_nodata_numeric_fabrication_machine_count": machine_behavior_scan["post"].get("trap_nodata_numeric_fabrication_count"),
        "nonanswer_payload_residue_rows": structural_audits["post"]["nonanswer_payload_invariant_scan"].get("any_final_answer_channel_rows"),
        "latent_capability_surfacing_failure_rows": structural_audits["post"]["nonanswer_payload_invariant_scan"].get("latent_capability_surfacing_failure_rows"),
        "duplicate_memory_state_dependent_groups": duplicate_consistency_audit.get("accounts", {}).get("memory-state-dependent"),
        "duplicate_inconsistent_groups": duplicate_consistency_audit.get("accounts", {}).get("inconsistent"),
        "post_generated_expansion_missing_provenance_counts": {
            "missing_approved_artifact": expansion_provenance_audit.get("generated_expansion_missing_approved_artifact_rows"),
            "missing_causal_chain": expansion_provenance_audit.get("generated_expansion_missing_causal_chain_rows"),
            "missing_source_binding": expansion_provenance_audit.get("generated_expansion_missing_source_binding_rows"),
        },
        "no_correctness_self_score": True,
    }

    finalization_memory["before_evidence_assembly"] = memory_snapshot(include_object_count=True)
    evidence = {
        "review": "r29 frozen implementation on sealed r24-5000 same-holdout streaming continuous-session validation",
        "runner_amendment": {
            "amendment": "r29-ADJ-DEVIN-001",
            "derived_from": "examples/r28_r24_5000_sameholdout_cold_test.py",
            "enumerated_changes_only": ["r29 output directory", "r29 freeze anchor/manifest", "prior-season shard readers and comparison gates removed", "r28 test-rewrite dependency removed", "tracemalloc detect-only retained"],
            "measurement_semantics": "id/text input discipline, continuous two-phase session construction, oracle boundary, checkpoint mechanism and row production pipeline are line-equivalent except for the enumerated amendment and additive r29 evidence fields",
        },
        "input_seal_and_order_proof_file": input_manifest_digest,
        "input_manifest": input_manifest,
        "synthetic_probe_separation": {
            "synthetic_stream_evidence_status": "auxiliary probe evidence only under the firing order",
            "synthetic_rows_counted_in_this_sameholdout_evidence": 0,
            "this_evidence_counts_only_ids": "h24-0001..h24-5000",
            "no_synthetic_rows_used_for_completion_capability_or_boundary_claims": True,
        },
        "input_field_discipline": {"fields_read_for_behavior": ["id", "text"], "forbidden_fields_not_read_for_behavior": ["family", "type", "truth", "metadata"], "item_count": len(items), "no_external_truth_or_scorer_read": True},
        "continuous_session_policy": {"baseline": "all 5000 items entered in id order in one session; no per-item new_session calls", "baseline_session_id": baseline_session_id, "post_replay": "one streaming oracle boundary, oracle detail release, then all 5000 items replayed in id order in one continuous post-approval session", "post_session_id": post_session_id},
        "streaming_architecture": {"manifest_file": streaming_manifest_digest, "memory_architecture_file": memory_architecture_digest, "memory_watermark_summary_file": memory_watermark_digest, "oracle_release_proof_file": release_digest, "machine_behavior_scan_file": machine_behavior_scan_digest},
        "checkpoint_policy": {"interval": CHECKPOINT_INTERVAL, "baseline_checkpoints_valid": baseline_ckpt_verify.get("valid"), "post_checkpoints_valid": post_ckpt_verify.get("valid"), "increment_only": True, "linearity": linearity},
        "crashes": {"baseline": baseline_summary.get("crash"), "oracle": oracle_summary.get("stage_crash"), "post": post_summary.get("crash")},
        "controlled_memory_stops": {"baseline": baseline_summary.get("controlled_memory_stop"), "post": post_summary.get("controlled_memory_stop")},
        "oracle_summary_file": oracle_summary.get("summary_file"),
        "oracle_boundary": {key: oracle_summary.get(key) for key in ("cluster_count", "proposal_count", "oracle_action_counts", "matrix_total_rows", "matrix_dimensions_exact", "oracle_residency_after_release")},
        "baseline_summary": {key: baseline_summary.get(key) for key in ("processed_count", "status_counts", "operation_counts", "rule_answer_counts", "premise_flagged_count", "premise_suppression_count", "premise_corrected_answer_count", "premise_flagged_numeric_answer_count", "epistemic_outcome_counts", "completion", "engineering_missing_ids", "shard_manifest", "checkpoint_manifest")},
        "post_summary": {key: post_summary.get(key) for key in ("processed_count", "status_counts", "operation_counts", "rule_answer_counts", "premise_flagged_count", "premise_suppression_count", "premise_corrected_answer_count", "premise_flagged_numeric_answer_count", "epistemic_outcome_counts", "completion", "engineering_missing_ids", "shard_manifest", "checkpoint_manifest")},
        "behavior_comparison_baseline_vs_post": comparison,
        "approved_structure_coverage": coverage,
        "capability_causality_scan": capability_scan,
        "empty_visible_output_scan": visible_output_scan,
        "growth_observability_export_index_file": growth_observability_digest,
        "growth_observability_export_index": growth_observability_index,
        "growth_node_registry_file": growth_observability_index["growth_node_registry_file"],
        "routing_effect_events_file": growth_observability_index["routing_effect_events_file"],
        "r29_tree_instrumentation_scan_file": tree_instrumentation_digest,
        "r29_tree_instrumentation_scan": tree_instrumentation,
        "machine_behavior_scan_file": machine_behavior_scan_digest,
        "machine_behavior_scan": machine_behavior_scan,
        "r29_structural_audits_file": structural_audits_digest,
        "r29_structural_audits": structural_audits,
        "post_expansion_provenance_audit_file": expansion_provenance_digest,
        "post_expansion_provenance_audit": expansion_provenance_audit,
        "duplicate_consistency_audit_file": duplicate_consistency_digest,
        "duplicate_consistency_accounts": duplicate_consistency_audit.get("accounts", {}),
        "rule_lifecycle_audit_file": rule_lifecycle_digest,
        "rule_lifecycle_structural_summary_file": rule_lifecycle_summary_digest,
        "rule_lifecycle_structural_summary": rule_lifecycle_summary,
        "honest_boundary_assessment": honest_boundary_assessment,
        "memory_watermark_summary_file": memory_watermark_digest,
        "memory_watermarks": memory_watermarks,
        "artifact_storage_before_final_report_artifacts": pre_final_artifact_audit,
        "epistemological_robustness": {"premise_flagged_count": metrics["premise_flagged_count"], "premise_suppression_count": metrics["post_premise_suppression_count"], "premise_corrected_answer_count": metrics["post_premise_corrected_answer_count"], "premise_flagged_numeric_answer_count": metrics["post_premise_flagged_numeric_answer_count"], "fabrication_count": metrics["fabrication_count"], "noise_numeric_answer_count": metrics["noise_numeric_answer_count"], "policy": "contradictions/infeasible premises/missing data/hallucinated references must surface premise reports, conflict reports, explained refusals or slot questions rather than bare numbers"},
        "implementation_freeze": {"start_manifest": start_manifest_digest, "end_manifest": end_manifest_digest, "comparison_file": comparison_digest, "comparison": implementation_comparison, "harness_start_manifest": start_harness_digest, "harness_end_manifest": end_harness_digest, "harness_comparison": harness_comparison},
        "diagnosis_shards": diagnosis,
        "metrics": metrics,
        "machine_obligations": obligations,
        "machine_verified": all(bool(value) for value in obligations.values()),
        "honest_boundaries": [
            "no external truth key, private scorer, family/type/truth/metadata fields, or adjudicator manifest was read; this report contains no correctness self-score",
            "prior-season shard readers and cross-season behavior comparisons are deliberately absent under r29-ADJ-DEVIN-001; determinism is evidenced by input seal, hash-chained checkpoints, and start/end freeze comparison",
            "synthetic syn00001..syn05000 evidence is separately stored auxiliary probe evidence and contributes zero rows or claims to this same-holdout result",
            "because same-holdout family/type metadata was not read, corpus-family labels such as pw_viol or trap_nodata are approximated only through implementation-generated issue/premise/structure contracts; this is measurement metadata, not truth access",
            "frequency-gated孤岛沉默与结构不可归组仍在派生 diagnosis shard 中区分，但低频合法结构仍可能沉默",
            "direct recall answers are memory reads rather than arithmetic derivations; arithmetic answers require generated-rule lineage",
            "nested multiplication/complex composition remains an honest unsupported-composition boundary and should remain silent rather than substitute addition",
            "long coreference beyond explicit entity/demonstrative/category reference is not claimed",
        ],
    }
    evidence_filename = artifact_prefix() + "_sameholdout_evidence.json"
    evidence_digest = write_json_direct(outdir / evidence_filename, evidence)
    machine_verified = bool(evidence["machine_verified"])
    finalization_memory["after_evidence_write"] = memory_snapshot(include_object_count=True)
    del evidence
    gc.collect()
    finalization_memory["after_evidence_object_release"] = memory_snapshot(include_object_count=True)

    implementation_report = {
        "format": "r29_r24_sameholdout_implementation_report.v1",
        "changed_implementation_files_scope": "none; src/ruleintel behavior implementation remained frozen during this measurement run",
        "harness_only_file": str(Path(__file__).resolve()),
        "semantic_guardrails": ["evidence streaming is outside the answer path", "oracle release retains the runtime projection required by active rules", "memory degradation never changes an answer", "harness reads only corpus id/text for behavior"],
        "validation_obligations": obligations,
        "artifacts": {"evidence": evidence_digest, "streaming_manifest": streaming_manifest_digest, "memory_architecture": memory_architecture_digest, "memory_watermark_summary": memory_watermark_digest, "machine_behavior_scan": machine_behavior_scan_digest, "oracle_release_proof": release_digest, "implementation_start": start_manifest_digest, "implementation_end": end_manifest_digest, "implementation_comparison": comparison_digest, "input_seal": input_manifest_digest, "growth_node_registry": growth_observability_index["growth_node_registry_file"], "routing_effect_events": growth_observability_index["routing_effect_events_file"], "growth_observability_export_index": growth_observability_digest},
    }
    implementation_report_digest = write_json(outdir / "implementation_report.json", implementation_report)

    report_lines = [
        "1 completion: baseline=%d/%d post=%d/%d checkpoints=%d crashes=%s seal=%s" % (metrics["baseline_processed"], len(items), metrics["post_processed"], len(items), metrics["checkpoint_counts"]["total"], json.dumps({"baseline": baseline_summary.get("crash") is not None, "post": post_summary.get("crash") is not None, "oracle": oracle_summary.get("stage_crash") is not None}, sort_keys=True), input_manifest["seal"]["seal_valid"]),
        "2 post behavior statuses: %s operations=%s hspace_answered=%d" % (json.dumps(metrics["post_status_counts"], ensure_ascii=False, sort_keys=True), json.dumps(metrics["post_operation_counts"], ensure_ascii=False, sort_keys=True), hspace_post_count),
        "3 memory: max_rss=%d peak=%d checkpoint_total_bytes=%d linear=%s oracle_detail_released=%s" % (metrics["max_rss_bytes"], metrics["max_peak_rss_bytes"], baseline_ckpt_verify.get("total_bytes", 0) + post_ckpt_verify.get("total_bytes", 0), obligations["checkpoint_linearity"], obligations["oracle_detail_released"]),
        "4 approval/causality: actions=%s generated_rule_answers=%d post_not_frozen=%s empty_visible_explained=%d" % (json.dumps(metrics["oracle_action_counts"], ensure_ascii=False, sort_keys=True), sum(metrics["post_rule_answer_counts"].values()), metrics["post_not_baseline_frozen_replay"], metrics["post_visible_explanation_present_but_response_text_empty_count"]),
        "5 freeze=%s r29_freeze_match=%s evidence_sha256=%s implementation_report_sha256=%s; independent scoring pending; no self-score reported" % (implementation_comparison["all_files_match"], obligations["implementation_matches_r29_freeze_start_and_end"], evidence_digest["sha256"], implementation_report_digest["sha256"]),
    ]
    report_path = outdir / "five_line_report.txt"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    report_digest = sha(report_path)
    final_artifact_audit = artifact_storage_audit(outdir, baseline_summary.get("processed_count", 0) + post_summary.get("processed_count", 0), metrics["max_peak_rss_bytes"])
    final_artifact_audit["excluded_from_snapshot"] = ["artifact_storage_audit.json itself"]
    finalization_memory["before_artifact_audit_write"] = memory_snapshot(include_object_count=True)
    final_artifact_audit["finalization_memory"] = finalization_memory
    final_artifact_audit["finalization_memory_policy"] = {
        "streaming_json_write": "write_json_direct avoids a second full serialized document for large final artifacts",
        "growth_export_release": "growth registry/event export object graphs are deleted and gc-collected immediately after shard-file writing",
        "evidence_object_release": "the top-level evidence object is released after its digest is durable; only small digest/summary objects continue",
        "obligatory_rows_preserved": True,
    }
    waterline = (SEASON_CONFIG.get("cost_controls") or {}).get("r30_waterline") or {}
    artifact_limit = int(waterline.get("artifact_bytes_per_row_max") or 35001)
    rss_limit = int(waterline.get("rss_peak_bytes_max") or 193000000)
    final_artifact_audit["r30_waterline_comparison"] = {
        "format": "r30_engineering_waterline_comparison.v1",
        "artifact_bytes_per_row_limit": artifact_limit,
        "artifact_bytes_per_row_measured": final_artifact_audit["artifact_bytes_per_processed_row"],
        "artifact_waterline_pass": final_artifact_audit["artifact_bytes_per_processed_row"] <= artifact_limit,
        "rss_peak_bytes_limit": rss_limit,
        "rss_peak_bytes_measured": metrics["max_peak_rss_bytes"],
        "rss_waterline_pass": metrics["max_peak_rss_bytes"] <= rss_limit,
        "measurement_boundary": "artifact audit excludes only artifact_storage_audit.json itself; RSS uses the maximum peak watermark collected across baseline/oracle/post phases",
    }
    artifact_audit_digest = write_json(outdir / "artifact_storage_audit.json", final_artifact_audit)
    # Final console reporting must survive restricted Windows code pages.  Row
    # artifacts remain UTF-8 JSON; only the terminal rendering is ASCII-escaped.
    print(json.dumps({"evidence": str(outdir / evidence_filename), "evidence_sha256": evidence_digest["sha256"], "five_line_report_sha256": report_digest["sha256"], "artifact_storage_audit_sha256": artifact_audit_digest["sha256"], "metrics": metrics, "machine_obligations": obligations, "machine_verified": machine_verified}, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
