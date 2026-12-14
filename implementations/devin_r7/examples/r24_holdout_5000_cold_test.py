"""r24-5000 sealed continuous-session holdout execution probe.

This script is evidence instrumentation only.  It does not modify implementation
code and reads only the ``id`` and ``text`` fields of corpus items.
"""
from collections import Counter, defaultdict
from dataclasses import asdict, is_dataclass, replace
import hashlib
import json
from pathlib import Path
import sys
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ruleintel.hypothesis_experiment import build_system
from ruleintel.hypothesis_induction import (
    HypothesisInducer,
    OracleSelectionService,
    build_hypothesis_review_matrix,
    extract_numeric_slots,
    mine_relation_shapes,
    relation_shape,
    structural_relation_analysis,
    target_key,
)
from ruleintel.units import UnitConversionResolver, canonical_unit_key

EXPECTED = "a1c43406aa6c70851d8f7a2f43c41fb75788ff9c20b9de5043f1c1a1a3b5d505"
APPROVER = "oracle_r24_5000冷测员"


def json_safe(value):
    if is_dataclass(value):
        return json_safe(asdict(value))
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, set):
        return sorted(json_safe(item) for item in value)
    if hasattr(value, "value") and type(value).__module__ == "enum":
        return value.value
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return repr(value)


def sha(path):
    data = Path(path).read_bytes()
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def write_json(path, obj):
    path.write_text(json.dumps(json_safe(obj), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return sha(path)


def src_state(manifest_path="evidence/r24_impl_hash_start.json"):
    manifest = json.load(open(manifest_path, encoding="utf-8"))
    rows = []
    for row in manifest["files"]:
        path = Path(row["path"])
        current = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        rows.append({"path": row["path"], "manifest_sha256": row["sha256"], "current_sha256": current, "matches_frozen_manifest": current == row["sha256"]})
    return {"file_count": len(rows), "all_match": all(row["matches_frozen_manifest"] for row in rows), "rows": rows, "changed_files": [row["path"] for row in rows if not row["matches_frozen_manifest"]], "manifest_path": manifest_path}


def implementation_manifest(root, phase):
    files = sorted((root / "src" / "ruleintel").glob("*.py"))
    rows = []
    for path in files:
        data = path.read_bytes()
        rows.append({"path": path.relative_to(root).as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    aggregate_input = "".join(row["path"] + ":" + row["sha256"] + "\n" for row in rows).encode("utf-8")
    return {"phase": phase, "scope": "src/ruleintel/*.py", "file_count": len(rows), "aggregate_sha256": hashlib.sha256(aggregate_input).hexdigest(), "files": rows}


def slot_row(slot):
    return {"role": slot.role, "value": slot.value, "unit": slot.unit, "surface": slot.surface, "position": slot.position, "identity": slot.identity, "identity_source": slot.identity_source}


def response_row(response):
    bindings = response.evidence.bindings if response.evidence and response.evidence.bindings else {}
    payload = dict(response.payload or {})
    answer_value = payload.get("result")
    answer_unit = payload.get("unit")
    answer_value_source = "payload_result" if answer_value is not None else None
    chain = payload.get("reference_resolution_chain") or []
    if response.status.value == "answered" and answer_value is None and len(chain) == 1 and not payload.get("reference_injected_assertions"):
        answer_value = chain[0].get("value")
        answer_unit = chain[0].get("unit")
        answer_value_source = "derived_from_direct_memory_recall_chain_answered_transport"
    elif answer_value is None and len(chain) == 1 and not payload.get("reference_injected_assertions"):
        answer_value_source = "direct_memory_recall_chain_evidence_only_nonanswer_transport"
    return {
        "status": response.status.value,
        "text": response.text,
        "reason": response.reason,
        "answer_value": answer_value,
        "answer_unit": answer_unit,
        "answer_value_source": answer_value_source,
        "payload": json_safe(payload),
        "hypothesis": payload.get("hypothesis"),
        "answer_semantics": payload.get("answer_semantics"),
        "structural_activation": payload.get("structural_activation"),
        "unit_normalization": payload.get("unit_normalization"),
        "text_conversion_declarations": payload.get("text_conversion_declarations"),
        "unit_policy": payload.get("unit_policy"),
        "reference_resolution_chain": payload.get("reference_resolution_chain"),
        "reference_injected_fact_count": payload.get("reference_injected_fact_count"),
        "reference_injected_assertions": payload.get("reference_injected_assertions"),
        "fabricated_value": payload.get("fabricated_value"),
        "noise_class": payload.get("noise_class"),
        "pending_not_targeted": payload.get("pending_not_targeted"),
        "seed_firing_audit": payload.get("seed_firing_audit"),
        "premise_truth": response.premise_truth,
        "premise_report_types": [row.get("report_type") for row in (response.premise_truth or {}).get("reports", [])],
        "premise_gate": payload.get("premise_gate"),
        "premise_correction": payload.get("premise_correction"),
        "epistemology": json_safe(response.epistemology),
        "trace": list(response.trace),
        "evidence_bindings": json_safe({key: asdict(value) for key, value in bindings.items()}),
        "bound_input_roles": sorted(key for key in bindings if key != "result"),
    }


def behavior_classification(response):
    status = response.get("status")
    if status == "answered":
        primary = "answered_numeric" if response.get("answer_value") is not None else "answered_nonnumeric"
    elif status == "need_input":
        primary = "need_input_or_explained_refusal"
    elif status == "not_applicable":
        primary = "not_applicable_or_unanswered"
    else:
        primary = status or "unknown"
    return {
        "primary": primary,
        "premise_reported": bool(response.get("premise_report_types")),
        "reference_chain_present": bool(response.get("reference_resolution_chain")),
        "fabricated_value_flag": response.get("fabricated_value"),
        "noise_class": response.get("noise_class"),
    }


def conversion_audit(text, slots):
    resolver = UnitConversionResolver(text)
    units = []
    for slot in slots:
        unit = canonical_unit_key(slot.unit)
        if unit not in units:
            units.append(unit)
    pair_rows = []
    for left in units:
        for right in units:
            step = resolver.step(left, right)
            pair_rows.append({"source_unit": left, "target_unit": right, "compatible": step is not None, "step": dict(step.__dict__) if step else None})
    target = resolver.canonical_target(units) if units else None
    return {
        "slot_units_in_order": units,
        "text_conversion_declarations": resolver.audit_rows(),
        "ordered_pair_steps": pair_rows,
        "canonical_target_for_slot_units": {"canonical_unit": target[0], "dimension": target[1]} if target else None,
    }


def interaction_stage(response):
    text = response.get("text") or ""
    reason = response.get("reason") or ""
    if "当前有挂起问题" in text:
        return "conversation_pending_followup_gate"
    if "请补充棚号" in text:
        return "seed_greenhouse_incomplete_problem_capture"
    if reason.startswith("collective_") or reason.startswith("reference_without") or "ambiguous_entity_quantity_dimension" in reason:
        return "conversation_memory_reference_resolution"
    if response.get("trace"):
        return "control_plane_or_domain_reached"
    return "conversation_or_control_path_without_domain_trace"


def silence_diagnosis(record, clustered_input_ids):
    response = record["response"]
    analysis = record.get("structural_analysis") or {}
    slots = record.get("slot_extraction") or []
    if response["status"] == "answered":
        return "answered"
    stage = interaction_stage(response)
    if stage == "conversation_pending_followup_gate":
        return "conversation_pending_cascade_blocked_before_shadow_or_domain"
    if stage == "seed_greenhouse_incomplete_problem_capture":
        return "seed_domain_capture_before_quantitative_shadow"
    if stage == "conversation_memory_reference_resolution":
        return "explicit_reference_missing_or_ambiguous_slot_request"
    if response.get("reason") == "input_contradiction":
        return "input_contradiction_rejected"
    if not slots:
        return "no_numeric_slots_or_non_arithmetic_conversation"
    parse_mode = analysis.get("evidence", {}).get("parse_mode")
    if parse_mode == "generic_positional_fallback":
        if record["id"] not in clustered_input_ids:
            return "unclustered_generic_positional_fallback_no_legal_lineage"
        return "clustered_generic_positional_fallback_but_no_semantic_lineage"
    if record["id"] not in clustered_input_ids:
        return "frequency_or_isolation_silence_distinct_from_structural_fallback"
    return "clustered_but_no_approved_legal_hypothesis_or_runtime_binding_missing"


def session_snapshot(system):
    state = system.session
    return {
        "session_id": state.session_id,
        "turn": state.turn,
        "entry_count": len(state.entries),
        "entries": json_safe(state.entries),
        "pending": json_safe(state.pending),
        "pending_confirmation": json_safe(state.pending_confirmation),
        "recent_entities": json_safe(state.recent_entities),
        "closed_topics": sorted(state.closed_topics),
        "quantity_fact_count": len(state.quantity_facts),
        "quantity_facts": json_safe(state.quantity_facts),
        "quantity_conflicts": json_safe(state.quantity_conflicts),
    }


def shadow_rows(system):
    return [json_safe(dict(event.__dict__)) for event in system.control_plane.shadow.events]


def write_checkpoint(root, phase, processed_count, records, system, crash=None):
    events = shadow_rows(system)
    payload = {
        "checkpoint": f"{phase}_{processed_count:03d}",
        "phase": phase,
        "processed_count": processed_count,
        "resume_grade_contents": {
            "session_state": session_snapshot(system),
            "shadow_event_count": len(events),
            "shadow_events": events,
            "processed_records": records,
        },
        "crash": crash,
        "note": "checkpoint contains the compressed session state, all quantity-memory facts/conflicts, shadow events, and complete per-input records up to this point",
    }
    path = root / "evidence" / f"r24_5000_ckpt_{phase}_{processed_count:03d}.json"
    digest = write_json(path, payload)
    row = {"checkpoint": payload["checkpoint"], "processed_count": processed_count, **digest}
    print(json.dumps({"checkpoint_written": row["checkpoint"], "sha256": row["sha256"]}, ensure_ascii=False), flush=True)
    return row


def process_stream(system, items, phase, root):
    records = []
    checkpoints = []
    crash = None
    print(json.dumps({"phase_start": phase, "item_count": len(items)}, ensure_ascii=False), flush=True)
    try:
        for index, item in enumerate(items, 1):
            before_shadow = len(system.control_plane.shadow.events)
            try:
                response = system.ask(item["text"])
            except BaseException as exc:
                crash = {
                    "phase": phase,
                    "item_index": index,
                    "item_id": item["id"],
                    "exception_type": type(exc).__name__,
                    "exception_repr": repr(exc),
                    "traceback": traceback.format_exc(),
                    "last_checkpoint": checkpoints[-1] if checkpoints else None,
                }
                break
            after_shadow = len(system.control_plane.shadow.events)
            new_events = [json_safe(dict(event.__dict__)) for event in system.control_plane.shadow.events[before_shadow:after_shadow]]
            slots = extract_numeric_slots(item["text"])
            analysis = structural_relation_analysis(item["text"], slots)
            row = response_row(response)
            record = {
                "id": item["id"],
                "text": item["text"],
                "input_index": index,
                "session_id": system.session.session_id,
                "session_turn_after_input": system.session.turn,
                "response": row,
                "slot_extraction": [slot_row(slot) for slot in slots],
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
                "interaction_stage": interaction_stage(row),
                "behavior_classification": behavior_classification(row),
            }
            record["reference_audit"] = reference_audit(record)
            records.append(record)
            if index % 50 == 0:
                checkpoints.append(write_checkpoint(root, phase, index, records, system))
    except BaseException as exc:
        crash = {
            "phase": phase,
            "item_index": len(records) + 1,
            "item_id": items[len(records)]["id"] if len(records) < len(items) else None,
            "exception_type": type(exc).__name__,
            "exception_repr": repr(exc),
            "traceback": traceback.format_exc(),
            "last_checkpoint": checkpoints[-1] if checkpoints else None,
        }
    if crash is not None:
        crash_path = root / "evidence" / f"r24_5000_crash_{phase}.json"
        crash["evidence_file"] = write_json(crash_path, crash)
    if len(records) == len(items) and len(items) % 50 != 0:
        checkpoints.append(write_checkpoint(root, phase, len(records), records, system))
    return records, checkpoints, crash


def reference_audit(record):
    chain = record["response"].get("reference_resolution_chain") or []
    rows = []
    for link in chain:
        source_turn = link.get("source_turn")
        required_present = all(key in link and link.get(key) is not None for key in ("entity", "source_turn", "source_text"))
        rows.append({
            "entity": link.get("entity"),
            "value": link.get("value"),
            "unit": link.get("unit"),
            "source_turn": source_turn,
            "source_text": link.get("source_text"),
            "required_binding_fields_present": required_present,
            "current_turn": record["session_turn_after_input"],
            "distance": record["session_turn_after_input"] - source_turn if isinstance(source_turn, int) else None,
            "resolution_mode": link.get("resolution_mode"),
            "fact_id": link.get("fact_id"),
            "superseded_count": len(link.get("superseded") or []),
        })
    distances = [row["distance"] for row in rows if isinstance(row["distance"], int)]
    return {
        "used": bool(rows),
        "links": rows,
        "max_distance": max(distances) if distances else None,
        "distance_histogram": dict(Counter(distances)),
        "required_binding_fields_complete_count": sum(1 for row in rows if row["required_binding_fields_present"]),
        "required_binding_fields_missing_count": sum(1 for row in rows if not row["required_binding_fields_present"]),
        "injected_fact_count": record["response"].get("reference_injected_fact_count"),
    }


def per_member_structural_rows(cluster, text_to_ids):
    rows = []
    for event in cluster["events"]:
        slots = extract_numeric_slots(event.text)
        shape = relation_shape(event.text)
        analysis = structural_relation_analysis(event.text, slots)
        rows.append({
            "candidate_item_ids": text_to_ids.get(event.text, []),
            "text": event.text,
            "exact_signature": shape.signature if shape else None,
            "exact_target_key": shape.target_key if shape else None,
            "canonical_target_key": shape.canonical_target_key if shape else None,
            "structural_key": analysis["key"] if analysis else None,
            "structural_roles": list(analysis["roles"]) if analysis else [],
            "structural_role_map": analysis["role_map"] if analysis else {},
            "unmapped_slots": analysis["unmapped_slots"] if analysis else [],
            "structural_evidence": analysis["evidence"] if analysis else {},
            "grouping_components": {"relation_operation_kind": analysis["kind"] if analysis else None, "entity_identity_abstracted": True},
        })
    return rows


def role_for(proposal, abstract_role):
    reverse = {abstract: legacy for legacy, abstract in proposal.payload["structural_legacy_role_aliases"].items()}
    return reverse.get(abstract_role, abstract_role)


def desired_hypothesis(proposal):
    key = proposal.payload["structural_group_key"]
    def role(abstract):
        if proposal.payload.get("role_binding_mode") == "structural_abstract":
            return abstract
        return role_for(proposal, abstract)
    if key.startswith("struct:cmpdiff"):
        return {"operation": "subtract", "left": role("u:quantity@cmp_asserted_greater"), "right": role("u:quantity@cmp_asserted_lesser"), "semantic_rule": "asserted_greater_minus_asserted_lesser"}
    if key.startswith("struct:change_delta"):
        return {"operation": "subtract", "left": role("u:quantity@change_end"), "right": role("u:quantity@change_start"), "semantic_rule": "end_minus_start_with_question_direction_answer_semantics"}
    if key.startswith("struct:cmpratio"):
        return {"operation": "divide", "left": role("u:quantity@cmp_ratio_numerator"), "right": role("u:quantity@cmp_ratio_denominator"), "semantic_rule": "semantic_numerator_divided_by_semantic_denominator"}
    if key.startswith("struct:partwhole_ratio"):
        return {"operation": "divide", "left": role("u:quantity@partwhole_part"), "right": role("u:quantity@partwhole_whole"), "semantic_rule": "part_divided_by_whole"}
    if key.startswith("struct:aggregate_sum"):
        return {"operation": "add_n", "semantic_rule": "sum_every_mapped_aggregate_operand"}
    if key.startswith("struct:change_sequence_net"):
        return {"operation": "sequence_net", "semantic_rule": "compose_ordered_sequence_contributions_as_net_change"}
    if key.startswith("struct:change_sequence_cumulative"):
        return {"operation": "sequence_cumulative_direction", "semantic_rule": "sum_only_steps_in_the_questioned_direction"}
    if key.startswith("struct:change_sequence_final_state"):
        return {"operation": "sequence_final_state", "semantic_rule": "compose_initial_state_plus_signed_steps_as_final_state"}
    if key.startswith("struct:difference_magnitude"):
        return {"operation": "absdiff", "semantic_rule": "undirected_magnitude_difference"}
    return None


def run_oracle(clusters, proposals, gate, text_to_ids):
    oracle = OracleSelectionService(gate)
    proposal_rows = []
    oracle_rows = []
    for cluster, proposal in zip(clusters, proposals):
        matrix = build_hypothesis_review_matrix(proposal)
        expected_count = len(proposal.payload["hypothesis_space"]) * len(proposal.negative_witnesses)
        structural_key = proposal.payload["structural_group_key"]
        desired = desired_hypothesis(proposal)
        action = "no_action"
        selection_error = None
        record = None
        selected = None
        review_basis = None
        all_rows = [row["row_id"] for row in matrix]
        if desired is not None:
            matches = [
                row for row in proposal.payload["hypothesis_space"]
                if row["operation"] == desired["operation"] and row["scale"] == 1
                and ("left" not in desired or row["left"] == desired["left"])
                and ("right" not in desired or row["right"] == desired["right"])
            ]
            if len(matches) == 1:
                selected = matches[0]
                selected_rows = [row["row_id"] for row in matrix if row["hypothesis_id"] == selected["hypothesis_id"]]
                rejected_rows = [row["row_id"] for row in matrix if row["hypothesis_id"] != selected["hypothesis_id"]]
                review_basis = {
                    "matrix_row_count": len(matrix),
                    "expected_matrix_row_count": expected_count,
                    "matrix_dimensions_exact": len(matrix) == expected_count,
                    "selected_rows": selected_rows,
                    "rejected_rows": rejected_rows,
                    "row_citation_policy": "selected_rows and rejected_rows together cite every hypothesis-by-witness matrix row",
                    "rationale": desired["semantic_rule"],
                }
                try:
                    record, _approval = oracle.select(proposal.proposal_id, selected["hypothesis_id"], APPROVER, review_basis=review_basis)
                    action = "select"
                except Exception as exc:
                    selection_error = repr(exc)
            else:
                selection_error = "semantic selector matched " + str(len(matches)) + " hypotheses"
                review_basis = {"matrix_row_count": len(matrix), "expected_matrix_row_count": expected_count, "matrix_dimensions_exact": len(matrix) == expected_count, "selected_rows": [], "rejected_rows": all_rows, "row_citation_policy": "every matrix row cited because no unique legal hypothesis can be selected", "rationale": "desired semantic operation absent or ambiguous; gate is not bypassed"}
                rejection_record = oracle.reject_all(proposal.proposal_id, APPROVER)
                record = replace(rejection_record, review_basis=review_basis)
                oracle.records[-1] = record
                rejected = gate.rejected_proposals.get(proposal.proposal_id)
                if rejected is not None:
                    rejected.payload["oracle_rejection_audit"].update({"review_basis": review_basis, "review_matrix_rows_cited": sorted(all_rows)})
                action = "reject_all"
        else:
            review_basis = {"matrix_row_count": len(matrix), "expected_matrix_row_count": expected_count, "matrix_dimensions_exact": len(matrix) == expected_count, "selected_rows": [], "rejected_rows": all_rows, "row_citation_policy": "every matrix row cited because cluster lacks an eligible semantic operation", "rationale": "structural key " + structural_key + " remains unapproved"}
            rejection_record = oracle.reject_all(proposal.proposal_id, APPROVER)
            record = replace(rejection_record, review_basis=review_basis)
            oracle.records[-1] = record
            rejected = gate.rejected_proposals.get(proposal.proposal_id)
            if rejected is not None:
                rejected.payload["oracle_rejection_audit"].update({"review_basis": review_basis, "review_matrix_rows_cited": sorted(all_rows)})
            action = "reject_all"

        item_ids = []
        for event in cluster["events"]:
            item_ids.extend(text_to_ids.get(event.text, []))
        proposal_rows.append({
            "proposal_id": proposal.proposal_id,
            "item_ids": item_ids,
            "frequency": cluster["frequency"],
            "structural_group_key": cluster["structural_group_key"],
            "member_exact_signatures": cluster.get("member_exact_signatures"),
            "structural_member_rows": cluster.get("structural_member_rows"),
            "per_member_structural_rows": per_member_structural_rows(cluster, text_to_ids),
            "space_size": proposal.payload["space_size"],
            "space_schema_version": proposal.payload.get("space_schema_version"),
            "space_version_lineage": proposal.payload.get("space_version_lineage"),
            "role_binding_mode": proposal.payload["role_binding_mode"],
            "structural_legacy_role_aliases": proposal.payload["structural_legacy_role_aliases"],
            "binding_evidence": proposal.payload["binding_evidence"],
            "operation_space_audit": proposal.payload["operation_space_audit"],
            "review_matrix_dimensions": {"space_size": len(proposal.payload["hypothesis_space"]), "witness_count": len(proposal.negative_witnesses), "expected_rows": expected_count, "actual_rows": len(matrix), "exact": len(matrix) == expected_count},
            "review_matrix": matrix,
            "oracle_action": action,
            "selected_hypothesis": selected,
            "selection_error": selection_error,
            "review_basis": review_basis,
        })
        if record is not None:
            oracle_rows.append({"proposal_id": proposal.proposal_id, "action": action, "record": asdict(record), "matrix_rows_cited_count": len((record.review_basis or {}).get("selected_rows", [])) + len((record.review_basis or {}).get("rejected_rows", []))})
    return proposal_rows, oracle_rows, oracle


def matrix_audit(proposal_rows):
    rows = []
    for row in proposal_rows:
        matrix_ids = {matrix_row["row_id"] for matrix_row in row["review_matrix"]}
        basis = row.get("review_basis") or {}
        cited = set(basis.get("selected_rows", [])) | set(basis.get("rejected_rows", []))
        rows.append({"proposal_id": row["proposal_id"], "structural_group_key": row["structural_group_key"], "oracle_action": row["oracle_action"], "matrix_rows": len(matrix_ids), "cited_rows": len(cited), "citation_covers_every_matrix_row": cited == matrix_ids, "all_cited_rows_exist": cited <= matrix_ids})
    return rows


def finalize_records(records, clustered_input_ids):
    for record in records:
        record["silence_diagnosis"] = silence_diagnosis(record, clustered_input_ids)
        record["clustered_input"] = record["id"] in clustered_input_ids
    return records


def main():
    root = Path(__file__).resolve().parents[1]
    hash_verification = {**sha(root / "r24_holdout_corpus_5000.json"), "expected_sha256": EXPECTED}
    hash_verification["matches_issued_hash"] = hash_verification["sha256"] == EXPECTED
    if not hash_verification["matches_issued_hash"]:
        raise SystemExit("corpus sha256 mismatch; cold test stopped before reading items")
    pre_src = src_state()
    corpus = json.loads((root / "r24_holdout_corpus_5000.json").read_text(encoding="utf-8"))
    items = sorted(({"id": row["id"], "text": row["text"]} for row in corpus["items"]), key=lambda row: row["id"])

    system, _loop, gate = build_system()
    baseline_session_id = system.session.session_id
    baseline_records, baseline_checkpoints, baseline_crash = process_stream(system, items, "baseline", root)

    shadow_events_before_oracle = shadow_rows(system)
    print(json.dumps({"oracle_stage": "mining_start", "shadow_event_count": len(shadow_events_before_oracle)}, ensure_ascii=False), flush=True)
    clusters = mine_relation_shapes(list(system.control_plane.shadow.events), min_frequency=2)
    print(json.dumps({"oracle_stage": "mining_done", "cluster_count": len(clusters)}, ensure_ascii=False), flush=True)
    inducer = HypothesisInducer(gate)
    proposals = [inducer.generate(cluster) for cluster in clusters]
    text_to_ids = defaultdict(list)
    for item in items:
        text_to_ids[item["text"]].append(item["id"])
    for record in baseline_records:
        for event in record["shadow_destination"]["new_shadow_events"]:
            if record["id"] not in text_to_ids[event["text"]]:
                text_to_ids[event["text"]].append(record["id"])
    proposal_rows, oracle_rows, oracle = run_oracle(clusters, proposals, gate, text_to_ids)
    print(json.dumps({"oracle_stage": "selection_done", "proposal_count": len(proposal_rows), "oracle_actions": dict(Counter(row["oracle_action"] for row in proposal_rows))}, ensure_ascii=False), flush=True)
    clustered_texts = {event.text for cluster in clusters for event in cluster["events"]}
    clustered_input_ids = set()
    for text in clustered_texts:
        clustered_input_ids.update(text_to_ids.get(text, []))
    baseline_records = finalize_records(baseline_records, clustered_input_ids)

    system.new_session("r24-5000-post-oracle-continuous")
    post_session_id = system.session.session_id
    post_records, post_checkpoints, post_crash = process_stream(system, items, "post", root)
    post_records = finalize_records(post_records, clustered_input_ids)

    reference_rows = []
    fabricated_rows = []
    noise_answered_rows = []
    for row in post_records:
        chain = row["response"].get("reference_resolution_chain") or []
        if chain:
            reference_rows.append({"id": row["id"], "turn": row["session_turn_after_input"], "chain": chain, "distance_audit": row["reference_audit"], "status": row["response"]["status"], "answer_value": row["response"].get("answer_value"), "answer_unit": row["response"].get("answer_unit")})
        if row["response"].get("fabricated_value") is True:
            fabricated_rows.append(row["id"])
        if row["response"].get("noise_class") and row["response"]["status"] == "answered" and row["response"].get("answer_value") is not None:
            noise_answered_rows.append(row["id"])

    gate_visibility = {
        "approved_proposals": {pid: {"fingerprint": proposal.fingerprint(), "selected_hypothesis": proposal.payload.get("selected_hypothesis"), "oracle_selection_audit": proposal.payload.get("oracle_selection_audit")} for pid, proposal in gate.approved_proposals.items()},
        "rejected_proposals": {pid: {"oracle_rejection_audit": proposal.payload.get("oracle_rejection_audit"), "structural_group_key": proposal.payload.get("structural_group_key")} for pid, proposal in gate.rejected_proposals.items()},
        "pending_after_oracle": sorted(gate.pending),
        "oracle_record_count": len(oracle.records),
    }

    parse_counts = dict(Counter((row.get("structural_analysis") or {}).get("evidence", {}).get("parse_mode") or "no_structural_analysis" for row in post_records))
    status_counts_post = dict(Counter(row["response"]["status"] for row in post_records))
    memory_answered = [row for row in post_records if row["response"].get("reference_resolution_chain") and row["response"]["status"] == "answered"]
    conflicts = system.session.quantity_conflicts

    evidence = {
        "review": "r24-5000 sealed continuous-session holdout cold test",
        "hash_verification": hash_verification,
        "input_field_discipline": {"fields_read": ["id", "text"], "item_count": len(items), "other_item_fields_not_read_or_used": True, "unused_top_level_keys": sorted(key for key in corpus.keys() if key != "items")},
        "instrumentation_transparency": {"note": "r24 evidence harness adapted from the r22 instrumentation pattern; harness creation is instrumentation only and does not modify implementation files"},
        "continuous_session_policy": {"baseline": "all 5000 items entered in id order in one session; no per-item new_session calls", "baseline_session_id": baseline_session_id, "post_replay": "one out-of-band oracle boundary, then all 5000 items replayed in id order in one continuous post-approval session; no per-item new_session calls", "post_session_id": post_session_id},
        "src_freeze_before": pre_src,
        "checkpoint_policy": {"interval": 50, "baseline_checkpoints": baseline_checkpoints, "post_checkpoints": post_checkpoints, "crash_visibility": "if a crash occurs, exception type/repr/full traceback and last checkpoint are recorded; no hidden restart"},
        "crashes": {"baseline": baseline_crash, "post": post_crash},
        "baseline_status_counts": dict(Counter(row["response"]["status"] for row in baseline_records)),
        "baseline_records": baseline_records,
        "shadow_event_count_before_oracle": len(shadow_events_before_oracle),
        "shadow_events_before_oracle": shadow_events_before_oracle,
        "shadow_coverage_before_oracle": {"captured_input_count": sum(1 for row in baseline_records if row["shadow_destination"]["captured_in_shadow"]), "total_item_count": len(items), "not_captured_item_ids": [row["id"] for row in baseline_records if not row["shadow_destination"]["captured_in_shadow"]]},
        "cluster_count": len(clusters),
        "clusters": [{"proposal_id": proposal.proposal_id, "item_ids": row["item_ids"], "frequency": cluster["frequency"], "structural_group_key": cluster["structural_group_key"], "per_member_structural_rows": row["per_member_structural_rows"]} for cluster, proposal, row in zip(clusters, proposals, proposal_rows)],
        "unclustered_item_ids": [item["id"] for item in items if item["id"] not in clustered_input_ids],
        "proposal_rows": proposal_rows,
        "oracle_rows": oracle_rows,
        "gate_visibility": gate_visibility,
        "matrix_citation_audit": matrix_audit(proposal_rows),
        "post_status_counts": status_counts_post,
        "post_records": post_records,
        "reference_resolution_evidence": {"rows_using_prior_reference": reference_rows, "reference_answered_count": len(memory_answered), "fabricated_value_rows": fabricated_rows, "max_reference_distance": max((row["distance_audit"]["max_distance"] or 0 for row in reference_rows), default=0), "reference_chain_link_count": sum(len(row["distance_audit"]["links"]) for row in reference_rows), "reference_chain_required_fields_complete_count": sum(row["distance_audit"]["required_binding_fields_complete_count"] for row in reference_rows), "reference_chain_required_fields_missing_count": sum(row["distance_audit"]["required_binding_fields_missing_count"] for row in reference_rows), "conflict_policy_rows": conflicts},
        "noise_resistance": {"noise_answered_rows": noise_answered_rows, "note": "noise identity is deliberately not read from corpus metadata; this row only reports cases where the machine itself classified noise and nevertheless produced a numeric answer"},
        "metrics": {"baseline_processed": len(baseline_records), "post_processed": len(post_records), "completion_baseline": len(baseline_records) == len(items) and baseline_crash is None, "completion_post": len(post_records) == len(items) and post_crash is None, "answered_count": status_counts_post.get("answered", 0), "need_input_count": status_counts_post.get("need_input", 0), "not_applicable_count": status_counts_post.get("not_applicable", 0), "reference_rows_count": len(reference_rows), "fabrication_count": len(fabricated_rows), "noise_numeric_answer_count": len(noise_answered_rows), "premise_flagged_count": sum(1 for row in post_records if row["response"]["premise_report_types"]), "cluster_count": len(clusters), "matrix_dimension_failures": [row["proposal_id"] for row in proposal_rows if not row["review_matrix_dimensions"]["exact"]], "selection_error_count": sum(1 for row in proposal_rows if row["selection_error"]), "oracle_action_counts": dict(Counter(row["oracle_action"] for row in proposal_rows)), "parse_mode_counts_post_static": parse_counts},
        "grouping_behavior_summary": {"cluster_membership_by_key": {row["structural_group_key"] + "#" + row["proposal_id"]: row["item_ids"] for row in proposal_rows}, "unclustered_item_ids": [item["id"] for item in items if item["id"] not in clustered_input_ids]},
        "honest_boundaries": [],
    }

    diagnosis_counts = Counter(row["silence_diagnosis"] for row in post_records)
    evidence["silence_diagnosis_counts"] = dict(diagnosis_counts)
    evidence["honest_boundaries"] = [
        "no answer truth table was read or present in the workspace; numeric correctness is for the adjudicator to score independently",
        "corpus item type values were not read; noise/premise/reference categories cannot be locally pre-classified from metadata",
        "frequency-gated孤岛沉默与结构不可归组已在 silence_diagnosis 中区分，但低频合法结构仍可能沉默",
        "direct recall answers are memory reads rather than arithmetic derivations; arithmetic answers require generated-rule lineage",
        "nested multiplication/complex composition remains an honest unsupported-composition boundary and should remain silent rather than substitute addition",
        "long coreference beyond explicit entity/demonstrative/category reference is not claimed",
        "diagnosis counts: " + json.dumps(dict(diagnosis_counts), ensure_ascii=False, sort_keys=True),
    ]

    post_src = src_state()
    end_manifest = implementation_manifest(root, "r24_5000_cold_test_end")
    end_manifest_path = root / "evidence" / "r24_impl_hash_end.json"
    end_manifest_digest = write_json(end_manifest_path, end_manifest)
    start_manifest = json.load(open(root / "evidence" / "r24_impl_hash_start.json", encoding="utf-8"))
    start_by_path = {row["path"]: row for row in start_manifest["files"]}
    end_by_path = {row["path"]: row for row in end_manifest["files"]}
    comparison_rows = []
    for path in sorted(set(start_by_path) | set(end_by_path)):
        start_row = start_by_path.get(path)
        end_row = end_by_path.get(path)
        comparison_rows.append({
            "path": path,
            "start_sha256": start_row and start_row.get("sha256"),
            "end_sha256": end_row and end_row.get("sha256"),
            "unchanged": bool(start_row and end_row and start_row.get("sha256") == end_row.get("sha256")),
        })
    implementation_comparison = {
        "start_manifest": "evidence/r24_impl_hash_start.json",
        "end_manifest": "evidence/r24_impl_hash_end.json",
        "file_count_start": len(start_by_path),
        "file_count_end": len(end_by_path),
        "aggregate_start_sha256": start_manifest.get("aggregate_sha256"),
        "aggregate_end_sha256": end_manifest.get("aggregate_sha256"),
        "aggregates_match": start_manifest.get("aggregate_sha256") == end_manifest.get("aggregate_sha256"),
        "all_files_match": all(row["unchanged"] for row in comparison_rows),
        "changed_files": [row["path"] for row in comparison_rows if not row["unchanged"]],
        "rows": comparison_rows,
    }
    comparison_path = root / "evidence" / "r24_impl_hash_comparison.json"
    comparison_digest = write_json(comparison_path, implementation_comparison)

    checkpoint_hash_manifest = {
        "interval": 50,
        "expected_checkpoints_per_phase": len(items) // 50,
        "baseline_checkpoint_count": len(baseline_checkpoints),
        "post_checkpoint_count": len(post_checkpoints),
        "baseline_checkpoints": baseline_checkpoints,
        "post_checkpoints": post_checkpoints,
    }
    checkpoint_hash_path = root / "evidence" / "r24_checkpoint_hash_list.json"
    checkpoint_hash_digest = write_json(checkpoint_hash_path, checkpoint_hash_manifest)

    evidence["src_freeze_after"] = post_src
    evidence["src_modification_count"] = len(set(pre_src["changed_files"]) | set(post_src["changed_files"]))
    evidence["src_unchanged_during_cold_test"] = pre_src["all_match"] and post_src["all_match"]
    evidence["implementation_freeze"] = {
        "start_manifest": "evidence/r24_impl_hash_start.json",
        "end_manifest": end_manifest_digest,
        "comparison_file": comparison_digest,
        "comparison": implementation_comparison,
    }
    evidence["checkpoint_hash_list_file"] = checkpoint_hash_digest

    out = root / "evidence" / "r24_holdout_5000_evidence.json"
    evidence_digest = write_json(out, evidence)
    reference_evidence = evidence["reference_resolution_evidence"]
    report_lines = [
        "1 completion: baseline=%d/%d post=%d/%d crashes=%s" % (len(baseline_records), len(items), len(post_records), len(items), json.dumps({"baseline": baseline_crash is not None, "post": post_crash is not None}, sort_keys=True)),
        "2 post behavior statuses: answered=%d need_input=%d not_applicable=%d" % (status_counts_post.get("answered", 0), status_counts_post.get("need_input", 0), status_counts_post.get("not_applicable", 0)),
        "3 reference evidence: rows=%d links=%d required_fields_complete=%d missing=%d max_distance=%s" % (len(reference_rows), reference_evidence["reference_chain_link_count"], reference_evidence["reference_chain_required_fields_complete_count"], reference_evidence["reference_chain_required_fields_missing_count"], reference_evidence["max_reference_distance"]),
        "4 implementation freeze: files=%d unchanged=%s aggregate_start=%s aggregate_end=%s" % (post_src["file_count"], evidence["src_unchanged_during_cold_test"], start_manifest.get("aggregate_sha256"), end_manifest.get("aggregate_sha256")),
        "5 evidence sha256=%s checkpoint_manifest sha256=%s; independent scoring pending; no self-score reported" % (evidence_digest["sha256"], checkpoint_hash_digest["sha256"]),
    ]
    report_path = root / "evidence" / "r24_five_line_report.txt"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    report_digest = sha(report_path)
    print(json.dumps({"evidence": str(out), "evidence_sha256": evidence_digest["sha256"], "five_line_report": str(report_path), "five_line_report_sha256": report_digest["sha256"], "metrics": evidence["metrics"], "post_status_counts": status_counts_post, "clusters": len(clusters), "src_unchanged": evidence["src_unchanged_during_cold_test"], "crashes": evidence["crashes"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
