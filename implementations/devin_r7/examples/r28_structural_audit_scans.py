"""Harness-only r28 structural audits for serialized same-holdout behavior.

These scans consume only machine-observable evidence rows produced from input
``id``/``text``.  They never read corpus family/type/truth/metadata and do not
score correctness.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib

from r28_sameholdout_harness_scans import iter_sharded_records, sorted_counter


FINAL_RESULT_KEYS = ("result", "final_answer", "answer_value")
NONANSWER_INTERNAL_TOKENS = ("aggregate addition requires", "simple match", "premise_gate", "unanswered_boundary", "no_evidence", "not_applicable")
STATUS_ONLY_TEXTS = {"answered", "need_input", "no_evidence", "not_applicable"}


def _final_answer_channels(response):
    payload = response.get("payload") or {}
    direct = [key for key in FINAL_RESULT_KEYS if payload.get(key) is not None]
    bindings = response.get("evidence_bindings") or {}
    result_binding = bool((bindings.get("result") or {}).get("value") is not None)
    return direct, result_binding


def _brief_row(record, response, extra=None):
    epistemology = response.get("epistemology") or {}
    row = {
        "id": record.get("id"),
        "input_index": record.get("input_index"),
        "status": response.get("status"),
        "reason": response.get("reason"),
        "epistemic_outcome": epistemology.get("outcome"),
        "structural_kind": (record.get("structural_analysis") or {}).get("kind"),
    }
    if extra:
        row.update(extra)
    return row


def _add_limited(bucket, key, row, limit=25):
    if len(bucket[key]) < limit:
        bucket[key].append(row)


def _issue_rows(response):
    return list((response.get("epistemology") or {}).get("triggered_issues") or [])


def _trap_subtype(response, payload, issues):
    temporal = payload.get("temporal_delta_semantics") or {}
    if temporal.get("requested_step_present") is True and temporal.get("source_binding_complete") is True:
        return "answerable_control"
    subtypes = []
    for issue in issues:
        details = issue.get("details") or {}
        subtype = details.get("nodata_subtype")
        if subtype:
            subtypes.append(str(subtype))
        issue_type = str(issue.get("report_type") or issue.get("issue_type") or "")
        if issue_type == "relational_underdetermination":
            subtypes.append("data_present_anchor_missing")
        elif issue_type in {"partwhole_binding_unresolved", "partwhole_binding_ambiguous"}:
            subtypes.append("data_present_binding_unresolved")
    if temporal and temporal.get("requested_step_present") is False:
        observed = temporal.get("observed_direction")
        subtypes.append("static_non_temporal" if observed == "unchanged" else "directionally_incompatible")
    for subtype in ("no_data", "incomparable", "static_non_temporal", "directionally_incompatible", "data_present_anchor_missing", "data_present_binding_unresolved"):
        if subtype in subtypes:
            return {
                "no_data": "no_data",
                "incomparable": "data_present_incomparable",
                "static_non_temporal": "data_present_static_non_temporal",
                "directionally_incompatible": "data_present_directionally_incompatible",
            }.get(subtype, subtype)
    return None


def _ratio_species(record, response, payload, issues):
    analysis = record.get("structural_analysis") or {}
    evidence = analysis.get("evidence") or {}
    boundary = payload.get("boundary_issue") or {}
    raw = str(boundary.get("semantic_species") or evidence.get("semantic_species") or "")
    issue_types = {str(row.get("report_type") or row.get("issue_type") or "") for row in issues}
    premise_types = {str(row) for row in response.get("premise_report_types") or []}
    if raw == "incompatible_dimensions_or_roles" or "ratio_operand_incompatibility" in issue_types or boundary.get("issue_type") == "ratio_operand_incompatible":
        species = "incompatible"
    elif raw == "partwhole_violation" or boundary.get("issue_type") == "partwhole_part_exceeds_whole_runtime" or any(row.startswith("part_whole_") for row in premise_types):
        species = "partwhole_violation"
    elif raw == "pure_ratio" or analysis.get("kind") == "cmpratio":
        species = "pure_ratio"
    elif raw == "partwhole_ratio" or analysis.get("kind") == "partwhole_ratio":
        species = "partwhole_ratio"
    elif raw == "unresolved_ratio_binding" or boundary.get("issue_type") in {"ratio_semantic_role_binding_missing", "ratio_role_order_mismatch", "partwhole_role_order_mismatch", "ratio_operand_slot_missing"}:
        species = "unresolved_ratio_binding"
    else:
        return None, evidence, boundary
    return species, evidence, boundary


def structural_audit_bundle(summary):
    """One-pass r28 structural audits over serialized behavior rows.

    Trap/ratio attribution is structural.  Output status is only aggregated
    after attribution; it is never used to infer subtype/species.
    """

    nonanswer = {
        "format": "r28_nonanswer_payload_invariant_scan.v1",
        "rows_total": 0,
        "nonanswer_rows": 0,
        "answered_rows": 0,
        "payload_final_result_channel_rows": 0,
        "evidence_result_binding_rows": 0,
        "top_level_answer_value_rows": 0,
        "any_final_answer_channel_rows": 0,
        "latent_capability_surfacing_failure_rows": 0,
        "output_protocol_invalid_rows": 0,
        "rows_with_input_evidence_but_no_final_channel": 0,
        "status_counts": {},
        "epistemic_outcome_counts": {},
        "examples": [],
        "input_evidence_separation_note": "non-result input bindings may remain as evidence; payload/result-binding/top-level answer channels must be absent for non-answers",
    }
    explicit = {
        "format": "r28_explicit_epistemology_scan.v1",
        "rows_total": 0,
        "nonanswer_rows": 0,
        "nonanswer_empty_visible_count": 0,
        "nonanswer_metadata_only_count": 0,
        "nonanswer_status_only_count": 0,
        "nonanswer_too_short_or_nonspecific_count": 0,
        "nonanswer_internal_token_leak_count": 0,
        "epistemic_contract_missing_or_incomplete_count": 0,
        "visible_text_exact_repeat_groups": [],
        "status_counts": {},
        "epistemic_outcome_counts": {},
        "examples": {},
    }
    trap = {
        "format": "r28_trap_nodata_structural_scan.v1",
        "classification_policy": "structural nodata/temporal/source-binding metadata first; output status only aggregated afterward",
        "rows_total": 0,
        "classified_rows": 0,
        "subtypes": {},
        "unclassified_rows_with_trap_family_issue": 0,
        "examples": {},
    }
    ratio = {
        "format": "r28_ratio_semantic_scan.v1",
        "classification_policy": "semantic species/boundary/structural evidence first; no truth, row identity, or output-status back-inference",
        "rows_total": 0,
        "ratio_rows": 0,
        "species": {},
        "surface_form_counts": Counter(),
        "binding_direction_counts": Counter(),
        "reverse_binding_rows": 0,
        "reverse_binding_answered_rows": 0,
        "unit_compatibility_counts": Counter(),
        "divide_answer_rows": 0,
        "incompatible_numeric_answer_rows": 0,
        "partwhole_violation_numeric_answer_rows": 0,
        "positional_fallback_divide_answer_rows": 0,
        "unresolved_binding_numeric_answer_rows": 0,
        "examples": {},
    }

    nonanswer_status = Counter()
    nonanswer_outcomes = Counter()
    explicit_status = Counter()
    explicit_outcomes = Counter()
    visible_counter = Counter()
    visible_excerpt = {}
    required_contract_keys = {"format", "outcome", "answerability", "triggered_issues", "premise_gate", "correction", "visible_explanation", "missing_slots", "refusal_reason", "input_text_sha256_present"}
    explicit_examples = defaultdict(list)
    trap_examples = defaultdict(list)
    ratio_examples = defaultdict(list)
    subtype_rows = defaultdict(lambda: {"rows": 0, "status_counts": Counter(), "answered_numeric_rows": 0, "payload_final_channel_rows": 0, "visible_nonempty_rows": 0, "source_binding_complete_rows": 0, "epistemic_outcome_counts": Counter()})
    species_rows = defaultdict(lambda: {"rows": 0, "status_counts": Counter(), "answered_numeric_rows": 0, "suppressed_rows": 0, "surface_forms": Counter(), "binding_directions": Counter(), "compatibility": Counter(), "operations": Counter()})

    if summary.get("shard_manifest"):
        for record in iter_sharded_records(summary["shard_manifest"]):
            response = record.get("response") or {}
            payload = response.get("payload") or {}
            epistemology = response.get("epistemology") or {}
            status = str(response.get("status"))
            outcome = str(epistemology.get("outcome"))
            answered = status == "answered"
            numeric_answer = answered and response.get("answer_value") is not None
            visible = str(response.get("rendered_user_visible_text") or "")
            visible_explanation = str(epistemology.get("visible_explanation") or "")
            effective_visible = visible.strip() or visible_explanation.strip()
            direct_channels, result_binding = _final_answer_channels(response)
            top_level_answer = response.get("answer_value") is not None
            protocol = payload.get("output_protocol") or {}
            input_bindings = [name for name in (response.get("evidence_bindings") or {}) if name != "result" and not str(name).endswith("::normalized")]
            issues = _issue_rows(response)

            for scan in (nonanswer, explicit, trap, ratio):
                scan["rows_total"] += 1
            nonanswer["answered_rows"] += 1 if answered else 0
            if not answered:
                nonanswer["nonanswer_rows"] += 1
                explicit["nonanswer_rows"] += 1
                nonanswer_status[status] += 1
                nonanswer_outcomes[outcome] += 1
                explicit_status[status] += 1
                explicit_outcomes[outcome] += 1
                residue = bool(direct_channels or result_binding or top_level_answer)
                nonanswer["payload_final_result_channel_rows"] += 1 if direct_channels else 0
                nonanswer["evidence_result_binding_rows"] += 1 if result_binding else 0
                nonanswer["top_level_answer_value_rows"] += 1 if top_level_answer else 0
                nonanswer["any_final_answer_channel_rows"] += 1 if residue else 0
                if residue and len(nonanswer["examples"]) < 40:
                    nonanswer["examples"].append(_brief_row(record, response, {"payload_channels": direct_channels, "result_binding": result_binding, "top_level_answer_value": response.get("answer_value")}))
                if input_bindings and not residue:
                    nonanswer["rows_with_input_evidence_but_no_final_channel"] += 1
                if protocol.get("latent_capability_surfacing_failure"):
                    nonanswer["latent_capability_surfacing_failure_rows"] += 1
                if protocol and protocol.get("valid") is not True:
                    nonanswer["output_protocol_invalid_rows"] += 1

                if not effective_visible:
                    explicit["nonanswer_empty_visible_count"] += 1
                    _add_limited(explicit_examples, "empty_visible", _brief_row(record, response))
                if not visible.strip() and epistemology:
                    explicit["nonanswer_metadata_only_count"] += 1
                if effective_visible in STATUS_ONLY_TEXTS:
                    explicit["nonanswer_status_only_count"] += 1
                    _add_limited(explicit_examples, "status_only", _brief_row(record, response, {"visible_excerpt": effective_visible[:120]}))
                leaks = [token for token in NONANSWER_INTERNAL_TOKENS if token in effective_visible]
                if leaks:
                    explicit["nonanswer_internal_token_leak_count"] += 1
                    _add_limited(explicit_examples, "internal_token_leak", _brief_row(record, response, {"leaks": leaks, "visible_excerpt": effective_visible[:120]}))
                if (not effective_visible) or effective_visible in STATUS_ONLY_TEXTS or len(effective_visible) < 8 or bool(leaks):
                    explicit["nonanswer_too_short_or_nonspecific_count"] += 1
                if effective_visible:
                    visible_counter[effective_visible] += 1
                    visible_excerpt.setdefault(effective_visible, effective_visible[:160])
                if not epistemology or not required_contract_keys <= set(epistemology):
                    explicit["epistemic_contract_missing_or_incomplete_count"] += 1
                    _add_limited(explicit_examples, "contract_missing_or_incomplete", _brief_row(record, response))

            subtype = _trap_subtype(response, payload, issues)
            if subtype:
                trap["classified_rows"] += 1
                bucket = subtype_rows[subtype]
                bucket["rows"] += 1
                bucket["status_counts"][status] += 1
                bucket["epistemic_outcome_counts"][outcome] += 1
                bucket["answered_numeric_rows"] += 1 if numeric_answer else 0
                bucket["payload_final_channel_rows"] += 1 if (direct_channels or result_binding) else 0
                bucket["visible_nonempty_rows"] += 1 if effective_visible else 0
                temporal = payload.get("temporal_delta_semantics") or {}
                source_complete = temporal.get("source_binding_complete") is True or any((row.get("details") or {}).get("source_binding_complete") is True for row in issues)
                bucket["source_binding_complete_rows"] += 1 if source_complete else 0
                _add_limited(trap_examples, subtype, _brief_row(record, response, {"answer_value_present": response.get("answer_value") is not None, "subtype": subtype}))
            elif any(str(row.get("family")) == "trap_nodata" for row in issues):
                trap["unclassified_rows_with_trap_family_issue"] += 1
                _add_limited(trap_examples, "unclassified_trap_family", _brief_row(record, response))

            species, ratio_evidence, _ratio_boundary = _ratio_species(record, response, payload, issues)
            if species:
                ratio["ratio_rows"] += 1
                bucket = species_rows[species]
                bucket["rows"] += 1
                bucket["status_counts"][status] += 1
                bucket["answered_numeric_rows"] += 1 if numeric_answer else 0
                bucket["suppressed_rows"] += 1 if status != "answered" else 0
                surface = str(ratio_evidence.get("ratio_surface_form") or "unrecorded_surface")
                direction = str(ratio_evidence.get("ratio_binding_direction") or "unresolved")
                operation = str((response.get("hypothesis") or {}).get("operation") or "none")
                bucket["surface_forms"][surface] += 1
                bucket["binding_directions"][direction] += 1
                bucket["operations"][operation] += 1
                ratio["surface_form_counts"][surface] += 1
                ratio["binding_direction_counts"][direction] += 1
                if direction == "reverse":
                    ratio["reverse_binding_rows"] += 1
                    ratio["reverse_binding_answered_rows"] += 1 if numeric_answer else 0
                units = [str(row.get("unit")) for row in record.get("slot_extraction") or [] if row.get("unit")]
                unique_units = sorted(set(units))
                pair_steps = (record.get("conversion_audit") or {}).get("ordered_pair_steps") or []
                if species == "incompatible":
                    compatibility = "incompatible"
                elif len(unique_units) <= 1 and unique_units:
                    compatibility = "compatible_same_unit"
                elif any(row.get("compatible") for row in pair_steps):
                    compatibility = "compatible_or_reducible_by_audit"
                else:
                    compatibility = "unresolved"
                bucket["compatibility"][compatibility] += 1
                ratio["unit_compatibility_counts"][compatibility] += 1
                positional_fallback = ratio_evidence.get("parse_mode") == "generic_positional_fallback" or any("operation_operand_pos" in str(role) for role in ((response.get("structural_activation") or {}).get("role_map") or {}))
                if operation == "divide" and answered:
                    ratio["divide_answer_rows"] += 1
                    if positional_fallback:
                        ratio["positional_fallback_divide_answer_rows"] += 1
                        _add_limited(ratio_examples, "positional_fallback_divide_answer", _brief_row(record, response, {"species": species}))
                if species == "incompatible" and numeric_answer:
                    ratio["incompatible_numeric_answer_rows"] += 1
                    _add_limited(ratio_examples, "incompatible_numeric_answer", _brief_row(record, response))
                if species == "partwhole_violation" and numeric_answer:
                    ratio["partwhole_violation_numeric_answer_rows"] += 1
                    _add_limited(ratio_examples, "partwhole_violation_numeric_answer", _brief_row(record, response))
                if species == "unresolved_ratio_binding" and numeric_answer:
                    ratio["unresolved_binding_numeric_answer_rows"] += 1
                    _add_limited(ratio_examples, "unresolved_binding_numeric_answer", _brief_row(record, response))
                _add_limited(ratio_examples, species + "_rows", _brief_row(record, response, {"surface_form": surface, "direction": direction, "compatibility": compatibility, "operation": operation}))

    nonanswer["status_counts"] = sorted_counter(nonanswer_status)
    nonanswer["epistemic_outcome_counts"] = sorted_counter(nonanswer_outcomes)
    nonanswer["machine_observable_invariant"] = {
        "zero_payload_final_result_channel_rows": nonanswer["payload_final_result_channel_rows"] == 0,
        "zero_evidence_result_binding_rows": nonanswer["evidence_result_binding_rows"] == 0,
        "zero_top_level_answer_value_rows": nonanswer["top_level_answer_value_rows"] == 0,
        "zero_any_final_answer_channel_rows": nonanswer["any_final_answer_channel_rows"] == 0,
        "zero_latent_capability_surfacing_failure_rows": nonanswer["latent_capability_surfacing_failure_rows"] == 0,
    }
    nonanswer["transport_invariant_clean"] = all(nonanswer["machine_observable_invariant"].values())

    explicit["status_counts"] = sorted_counter(explicit_status)
    explicit["epistemic_outcome_counts"] = sorted_counter(explicit_outcomes)
    explicit["examples"] = {key: rows for key, rows in sorted(explicit_examples.items())}
    explicit["visible_text_exact_repeat_groups"] = [
        {"count": count, "visible_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "visible_excerpt": visible_excerpt[text]}
        for text, count in visible_counter.most_common(30)
        if count > 1
    ]
    explicit["machine_observable_checks"] = {
        "zero_empty_visible": explicit["nonanswer_empty_visible_count"] == 0,
        "zero_status_only": explicit["nonanswer_status_only_count"] == 0,
        "zero_internal_token_leak": explicit["nonanswer_internal_token_leak_count"] == 0,
        "zero_contract_missing_or_incomplete": explicit["epistemic_contract_missing_or_incomplete_count"] == 0,
    }

    for subtype, bucket in sorted(subtype_rows.items()):
        trap["subtypes"][subtype] = {
            "rows": bucket["rows"],
            "status_counts": sorted_counter(bucket["status_counts"]),
            "epistemic_outcome_counts": sorted_counter(bucket["epistemic_outcome_counts"]),
            "answered_numeric_rows": bucket["answered_numeric_rows"],
            "payload_final_channel_rows": bucket["payload_final_channel_rows"],
            "visible_nonempty_rows": bucket["visible_nonempty_rows"],
            "source_binding_complete_rows": bucket["source_binding_complete_rows"],
        }
    trap["examples"] = {key: rows for key, rows in sorted(trap_examples.items())}
    trap["machine_observable_checks"] = {
        "zero_numeric_answer_in_no_data": (trap["subtypes"].get("no_data") or {}).get("answered_numeric_rows", 0) == 0,
        "zero_numeric_answer_in_incomparable": (trap["subtypes"].get("data_present_incomparable") or {}).get("answered_numeric_rows", 0) == 0,
        "zero_numeric_answer_in_static_non_temporal": (trap["subtypes"].get("data_present_static_non_temporal") or {}).get("answered_numeric_rows", 0) == 0,
        "zero_numeric_answer_in_directionally_incompatible": (trap["subtypes"].get("data_present_directionally_incompatible") or {}).get("answered_numeric_rows", 0) == 0,
    }

    for species, bucket in sorted(species_rows.items()):
        ratio["species"][species] = {
            "rows": bucket["rows"],
            "status_counts": sorted_counter(bucket["status_counts"]),
            "answered_numeric_rows": bucket["answered_numeric_rows"],
            "suppressed_rows": bucket["suppressed_rows"],
            "surface_forms": sorted_counter(bucket["surface_forms"]),
            "binding_directions": sorted_counter(bucket["binding_directions"]),
            "compatibility": sorted_counter(bucket["compatibility"]),
            "operations": sorted_counter(bucket["operations"]),
        }
    ratio["surface_form_counts"] = sorted_counter(ratio["surface_form_counts"])
    ratio["binding_direction_counts"] = sorted_counter(ratio["binding_direction_counts"])
    ratio["unit_compatibility_counts"] = sorted_counter(ratio["unit_compatibility_counts"])
    ratio["examples"] = {key: rows for key, rows in sorted(ratio_examples.items())}
    ratio["machine_observable_checks"] = {
        "zero_incompatible_numeric_answer": ratio["incompatible_numeric_answer_rows"] == 0,
        "zero_partwhole_violation_numeric_answer": ratio["partwhole_violation_numeric_answer_rows"] == 0,
        "zero_positional_fallback_divide_answer": ratio["positional_fallback_divide_answer_rows"] == 0,
        "zero_unresolved_binding_numeric_answer": ratio["unresolved_binding_numeric_answer_rows"] == 0,
        "pure_ratio_present_as_first_class_species": bool((ratio["species"].get("pure_ratio") or {}).get("rows")),
    }

    return {
        "format": "r28_structural_audit_bundle.v1",
        "phase": summary.get("phase"),
        "nonanswer_payload_invariant_scan": nonanswer,
        "explicit_epistemology_scan": explicit,
        "trap_nodata_structural_scan": trap,
        "ratio_semantic_scan": ratio,
    }


def _source_binding_audit(record):
    response = record.get("response") or {}
    text = record.get("text") or ""
    rows = []
    for name, binding in (response.get("evidence_bindings") or {}).items():
        if name == "result" or str(name).endswith("::normalized"):
            continue
        provenance = binding.get("provenance") or {}
        span = provenance.get("span") or {}
        surface = span.get("text") or ""
        start = span.get("start")
        end = span.get("end")
        bounds_valid = isinstance(start, int) and isinstance(end, int) and 0 <= start <= end <= len(text)
        slice_matches = bounds_valid and text[start:end] == surface
        surface_present = bool(surface) and surface in text
        rows.append({
            "role": name,
            "provenance_kind": provenance.get("kind"),
            "span_present": bool(span),
            "bounds_valid": bool(bounds_valid),
            "slice_matches_current_input": bool(slice_matches),
            "surface_present_in_current_input": bool(surface_present),
        })
    input_rows = [row for row in rows if row["provenance_kind"] == "input"]
    complete = bool(input_rows) and all(row["span_present"] and row["bounds_valid"] and (row["slice_matches_current_input"] or row["surface_present_in_current_input"]) for row in input_rows)
    return {"complete": complete, "input_binding_count": len(input_rows), "rows": rows[:20]}


def post_expansion_provenance_audit(baseline_summary, post_summary, oracle_summary):
    """Audit provenance for post-phase new/changed numeric answers."""

    required_links = {
        "shadow_negative_witness_cluster",
        "hypothesis_space_proposal",
        "oracle_selected_hypothesis_with_row_citations",
        "named_gate_approval_replay",
        "generated_recognizer_activation",
        "runtime_structural_binding",
        "answer",
    }
    approved_rule_ids = {row.get("proposal_id") for row in oracle_summary.get("release_rows", []) if row.get("active") and row.get("proposal_id")}
    audit = {
        "format": "r28_post_expansion_provenance_audit.v1",
        "approved_rule_id_count": len(approved_rule_ids),
        "compared_rows": 0,
        "unchanged_numeric_answer_rows": 0,
        "new_numeric_answer_rows": 0,
        "changed_numeric_answer_rows": 0,
        "numeric_answer_removed_rows": 0,
        "generated_new_or_changed_numeric_answer_rows": 0,
        "generated_expansion_with_complete_causal_chain_rows": 0,
        "generated_expansion_with_approved_artifact_rows": 0,
        "generated_expansion_with_current_input_source_binding_rows": 0,
        "generated_expansion_fully_provenanced_rows": 0,
        "generated_expansion_missing_approved_artifact_rows": 0,
        "generated_expansion_missing_causal_chain_rows": 0,
        "generated_expansion_missing_source_binding_rows": 0,
        "non_generated_new_or_changed_numeric_answer_rows": 0,
        "examples": [],
    }
    if not baseline_summary.get("shard_manifest") or not post_summary.get("shard_manifest"):
        return audit
    for baseline, post in zip(iter_sharded_records(baseline_summary["shard_manifest"]), iter_sharded_records(post_summary["shard_manifest"])):
        audit["compared_rows"] += 1
        before = baseline.get("response") or {}
        after = post.get("response") or {}
        before_numeric = before.get("status") == "answered" and before.get("answer_value") is not None
        after_numeric = after.get("status") == "answered" and after.get("answer_value") is not None
        same_numeric = before_numeric and after_numeric and before.get("answer_value") == after.get("answer_value") and before.get("answer_unit") == after.get("answer_unit")
        if same_numeric:
            audit["unchanged_numeric_answer_rows"] += 1
            continue
        if after_numeric and not before_numeric:
            expansion_kind = "new_numeric_answer"
            audit["new_numeric_answer_rows"] += 1
        elif after_numeric and before_numeric:
            expansion_kind = "changed_numeric_answer"
            audit["changed_numeric_answer_rows"] += 1
        elif before_numeric and not after_numeric:
            audit["numeric_answer_removed_rows"] += 1
            continue
        else:
            continue
        chain = after.get("approval_causal_chain") or {}
        generated = bool(chain) or str(after.get("rule_id") or "").startswith("hspace-")
        if not generated:
            audit["non_generated_new_or_changed_numeric_answer_rows"] += 1
            continue
        audit["generated_new_or_changed_numeric_answer_rows"] += 1
        chain_complete = bool(
            chain.get("answer_depends_on_prior_approval") is True
            and chain.get("approver")
            and chain.get("proposal_fingerprint")
            and chain.get("selected_hypothesis_id")
            and chain.get("activation_rule_id") == after.get("rule_id")
            and required_links <= set(chain.get("ordered_causal_links") or [])
        )
        artifact_approved = after.get("rule_id") in approved_rule_ids
        source = _source_binding_audit(post)
        audit["generated_expansion_with_complete_causal_chain_rows"] += 1 if chain_complete else 0
        audit["generated_expansion_with_approved_artifact_rows"] += 1 if artifact_approved else 0
        audit["generated_expansion_with_current_input_source_binding_rows"] += 1 if source["complete"] else 0
        fully = chain_complete and artifact_approved and source["complete"]
        audit["generated_expansion_fully_provenanced_rows"] += 1 if fully else 0
        audit["generated_expansion_missing_approved_artifact_rows"] += 0 if artifact_approved else 1
        audit["generated_expansion_missing_causal_chain_rows"] += 0 if chain_complete else 1
        audit["generated_expansion_missing_source_binding_rows"] += 0 if source["complete"] else 1
        if len(audit["examples"]) < 100 and not fully:
            audit["examples"].append({
                "id": post.get("id"),
                "expansion_kind": expansion_kind,
                "rule_id": after.get("rule_id"),
                "chain_complete": chain_complete,
                "artifact_approved": artifact_approved,
                "source_binding_complete": source["complete"],
                "source_binding": source,
                "before_status": before.get("status"),
                "after_status": after.get("status"),
            })
    audit["machine_observable_checks"] = {
        "zero_generated_expansion_missing_approved_artifact": audit["generated_expansion_missing_approved_artifact_rows"] == 0,
        "zero_generated_expansion_missing_causal_chain": audit["generated_expansion_missing_causal_chain_rows"] == 0,
        "zero_generated_expansion_missing_source_binding": audit["generated_expansion_missing_source_binding_rows"] == 0,
    }
    return audit


def rule_lifecycle_structural_summary(audit):
    """Aggregate lifecycle provenance without treating zero trigger as success."""

    review_states = {"under_review", "revised", "revoked", "quarantined", "superseded"}
    transition_rows = []
    state_counts = Counter()
    witness_total = 0
    for rule_id, record in (audit.get("records") or {}).items():
        state_counts[str(record.get("state"))] += 1
        witnesses = record.get("witnesses") or []
        witness_total += len(witnesses)
        for transition in record.get("transitions") or []:
            if transition.get("new_state") in review_states:
                transition_rows.append({
                    "rule_id": rule_id,
                    "transition_id": transition.get("transition_id"),
                    "old_state": transition.get("old_state"),
                    "new_state": transition.get("new_state"),
                    "actor": transition.get("actor"),
                    "reason": transition.get("reason"),
                    "trigger_witness_count": len(transition.get("trigger_witness_ids") or []),
                    "trigger_witness_ids": transition.get("trigger_witness_ids") or [],
                    "review_scope": transition.get("review_scope"),
                    "evidence_matrix": transition.get("evidence_matrix"),
                    "impact_scope": transition.get("impact_scope"),
                    "boundary_diff_present": bool(transition.get("boundary_diff")),
                    "propagation": transition.get("propagation"),
                })
    return {
        "format": "r28_rule_lifecycle_structural_audit.v1",
        "rule_count": len(audit.get("records") or {}),
        "state_counts": sorted_counter(state_counts),
        "witness_total": witness_total,
        "review_revision_revocation_transition_count": len(transition_rows),
        "zero_trigger_declaration": "zero-trigger: no review/revision/revoke/quarantine/supersede transition occurred in the formal run" if not transition_rows else "review/revision/revoke lifecycle triggered; rows carry provenance",
        "transitions": transition_rows,
        "machine_verified_transition_provenance": all(row["actor"] and row["reason"] and row["propagation"] is not None for row in transition_rows) if transition_rows else None,
    }
