from __future__ import annotations

import hashlib
import json
from typing import Any

from rule_core import ConversationSession, Outcome


_BOUNDARY_MARKERS = {
    "premise_truth_report": "premise_conflict_gate",
    "contradiction_detection": "contradiction_gate",
    "shadow_contradiction": "contradiction_refusal",
    "unit_incompatibility": "unit_boundary_gate",
    "semantic_binding_unresolved:refuse_positional_fallback": (
        "ambiguous_binding_refusal"
    ),
    "reference_unresolved:no_prior_entity_match": "no_data_reference_gate",
    "reference_unresolved:no_prior_quantity_match": "no_data_reference_gate",
    "reference_change_unresolved:": "invalid_memory_change_refusal",
    "multi_sum_part_whole_conflict_gate": "multi_sum_part_whole_conflict",
    "part_whole_relationship_conflict_gate": (
        "part_whole_relationship_conflict"
    ),
    "reference_unresolved:no_compatible_prior_quantity": (
        "incompatible_memory_refusal"
    ),
}


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


class GrowthNodeRegistry:
    """Append-only growth ledger and row-level causal route evidence."""

    def __init__(self) -> None:
        self._nodes: dict[str, dict[str, Any]] = {}
        self._entries: list[dict[str, Any]] = []
        self._effects: list[dict[str, Any]] = []
        self._effect_keys: set[tuple[str, str, int, str]] = set()
        self._fact_node_ids: dict[tuple[str, int, str], str] = {}
        self._issue_node_ids: dict[int, str] = {}
        self._rule_node_ids: dict[str, str] = {}
        self._delegation_node_refs: list[str] = []
        self._row_id_by_turn: dict[int, str] = {}
        self._baseline_routes: dict[str, dict[str, Any]] = {}
        self._last_hash: str | None = None

        self._append_node(
            "control:root",
            parent_path=[],
            creation_turn=0,
            creation_kind="control",
            provenance_ref={"source": "builtin:semantic_dispatch_tree"},
            persistence_scope="run_seed",
        )
        self._append_node(
            "control:proposal",
            parent_node_id="control:root",
            parent_path=["root"],
            creation_turn=0,
            creation_kind="control",
            provenance_ref={"source": "builtin:named_oracle_review"},
            persistence_scope="run_seed",
        )
        self._append_node(
            "control:shadow",
            parent_node_id="control:root",
            parent_path=["root"],
            creation_turn=0,
            creation_kind="control",
            provenance_ref={"source": "builtin:shadow_log"},
            persistence_scope="run_seed",
        )

    def begin_turn(self, session: ConversationSession, record_id: str) -> None:
        use_turn = session.turn + 1
        if use_turn in self._row_id_by_turn:
            raise ValueError(f"duplicate creation/use turn in registry: {use_turn}")
        self._row_id_by_turn[use_turn] = record_id
        self.sync_approved_rules(session.shared, creation_turn=session.turn)

    def sync_learning_state(
        self,
        session: ConversationSession,
        *,
        creation_turn: int,
        oracle_records: list[dict[str, Any]],
        issue_to_record: dict[int, str],
    ) -> None:
        self._sync_shadow_issues(
            session.shared.shadow.issues,
            creation_turn=creation_turn,
            issue_to_record=issue_to_record,
        )
        self.sync_approved_rules(
            session.shared,
            creation_turn=creation_turn,
            oracle_records=oracle_records,
        )

    def sync_approved_rules(
        self,
        shared: Any,
        *,
        creation_turn: int,
        oracle_records: list[dict[str, Any]] | None = None,
    ) -> None:
        proposals = {
            record["proposal_id"]: record
            for record in oracle_records or ()
            if record.get("proposal_id") is not None
        }
        for signed_rule in shared.seed_library.signed_generated_rules:
            rule_id = signed_rule.rule.rule_id
            if rule_id in self._rule_node_ids:
                continue
            proposal_id = signed_rule.proposal_id
            proposal_record = proposals.get(proposal_id)
            witness_node_ids = []
            if proposal_record is not None:
                for attachment in proposal_record.get("witness_attachments", ()):
                    issue_id = attachment.get("witness_issue_id")
                    node_id = self._issue_node_ids.get(issue_id)
                    if node_id is not None and node_id not in witness_node_ids:
                        witness_node_ids.append(node_id)
            node_id = (
                f"approved_rule:proposal={proposal_id}:rule={rule_id}"
            )
            parent_node_id = (
                witness_node_ids[0]
                if witness_node_ids
                else "control:proposal"
            )
            provenance_ref: dict[str, Any] = {
                "proposal_id": proposal_id,
                "rule_id": rule_id,
                "reviewer": signed_rule.reviewer,
                "origin_lineage": signed_rule.origin_lineage.value,
                "witness_node_ids": witness_node_ids,
            }
            if proposal_record is not None:
                provenance_ref["proposal_record_ref"] = (
                    "oracle_records.jsonl#"
                    f"cluster_id={proposal_record['cluster_id']}"
                )
                provenance_ref["candidate_address"] = (
                    proposal_record["candidate_address"]
                )
                provenance_ref["decision"] = proposal_record["decision"]
                provenance_ref["selected_hypothesis"] = (
                    proposal_record["selected_hypothesis"]
                )
                provenance_ref["matrix_reference"] = (
                    proposal_record["matrix_reference"]
                )
                provenance_ref["counterexample_matrix_reference"] = (
                    proposal_record.get("counterexample_matrix_reference")
                )
                provenance_ref["receipt"] = proposal_record["receipt"]
            self._append_node(
                node_id,
                parent_node_id=parent_node_id,
                parent_path=["root", "proposal"],
                creation_turn=creation_turn,
                creation_kind="approved_rule",
                provenance_ref=provenance_ref,
                persistence_scope="shared_seed_library",
            )
            self._rule_node_ids[rule_id] = node_id

    def complete_turn(
        self,
        session: ConversationSession,
        row: dict[str, Any],
        issue_to_record: dict[int, str],
    ) -> None:
        use_turn = session.turn
        record_id = row["id"]
        if self._row_id_by_turn.get(use_turn) != record_id:
            raise ValueError(
                f"turn {use_turn} does not map to record {record_id!r}"
            )
        self._sync_quantitative_facts(session, record_id)
        self._sync_shadow_issues(
            session.shared.shadow.issues,
            creation_turn=use_turn,
            issue_to_record=issue_to_record,
        )

        path = row["delegation_path"]
        node_ids = self._node_ids_for_path(path)
        generated_rule_ids = [
            item[len("signed rule: ") :].strip()
            for item in row["evidence"]
            if item.startswith("signed rule: ")
        ]
        active_rule_ids = list(
            dict.fromkeys(
                [
                    entry.split(":", 1)[1]
                    for entry in row["trace"]
                    if entry.startswith("seed_rule_dispatch:")
                ]
                + generated_rule_ids
            )
        )
        approval_chain_ref = []
        for rule_id in generated_rule_ids:
            rule_node_id = self._rule_node_ids.get(rule_id)
            if rule_node_id is None:
                raise ValueError(
                    f"active rule has no persistent registry node: {rule_id}"
                )
            if rule_node_id not in node_ids:
                node_ids.append(rule_node_id)
            rule_node = self._nodes[rule_node_id]
            approval_chain_ref.append(
                {
                    "rule_id": rule_id,
                    "node_id": rule_node_id,
                    "proposal_id": rule_node["provenance_ref"]["proposal_id"],
                    "proposal_record_ref": rule_node["provenance_ref"].get(
                        "proposal_record_ref"
                    ),
                }
            )
        unresolved_node_ids = [
            node_id for node_id in node_ids if node_id not in self._nodes
        ]
        if unresolved_node_ids:
            raise ValueError(
                f"delegation path contains unknown nodes: {unresolved_node_ids}"
            )
        self._delegation_node_refs.extend(node_ids)

        row.update(
            delegation_node_ids=node_ids,
            active_rule_ids=active_rule_ids,
            handler_id=row["delegation_handler"],
            approval_chain_ref=approval_chain_ref,
            boundary_gate_events=self._boundary_events(row, use_turn),
            memory_binding_events=self._memory_events(
                row,
                use_turn,
                record_id,
            ),
        )
        self._record_effects(
            row,
            use_turn,
            node_ids,
            approval_chain_ref,
        )
        if row["phase"] == "baseline":
            self._baseline_routes[record_id] = {
                "source_phase": "baseline",
                "row_id": record_id,
                "route": list(row["delegation_path"]),
                "handler_id": row["handler_id"],
                "status": row["status"],
                "active_rule_ids": list(row["active_rule_ids"]),
            }

    def _sync_quantitative_facts(
        self,
        session: ConversationSession,
        current_record_id: str,
    ) -> None:
        for fact in session.quantitative_facts:
            for alias in fact.aliases:
                key = (alias, fact.turn, fact.slot_id)
                if key in self._fact_node_ids:
                    continue
                node_id = (
                    f"session_fact:{alias}:turn={fact.turn}:slot={fact.slot_id}"
                )
                parent_node_id = "control:root"
                if "control:session_memory" not in self._nodes:
                    self._append_node(
                        "control:session_memory",
                        parent_node_id="control:root",
                        parent_path=["root"],
                        creation_turn=0,
                        creation_kind="control",
                        provenance_ref={"source": "builtin:quantitative_memory"},
                        persistence_scope="run_seed",
                    )
                parent_node_id = "control:session_memory"
                source_record_id = self._row_id_by_turn.get(
                    fact.turn,
                    current_record_id if fact.turn == session.turn else None,
                )
                self._append_node(
                    node_id,
                    parent_node_id=parent_node_id,
                    parent_path=["root", "session_memory"],
                    creation_turn=fact.turn,
                    creation_kind="session_fact",
                    provenance_ref={
                        "source_record_id": source_record_id,
                        "source_turn": fact.turn,
                        "slot_id": fact.slot_id,
                        "alias": alias,
                        "feature": fact.feature,
                    },
                    persistence_scope="conversation_session",
                )
                self._fact_node_ids[key] = node_id

    def _sync_shadow_issues(
        self,
        issues: tuple[Any, ...],
        *,
        creation_turn: int,
        issue_to_record: dict[int, str],
    ) -> None:
        for issue in issues:
            if issue.issue_id in self._issue_node_ids:
                continue
            is_boundary = issue.track.value == "contradiction"
            kind = "boundary_observation" if is_boundary else "shadow_witness"
            node_id = f"{kind}:issue={issue.issue_id}"
            parent = "control:shadow"
            source_record_id = issue_to_record.get(issue.issue_id)
            self._append_node(
                node_id,
                parent_node_id=parent,
                parent_path=["root", "shadow"],
                creation_turn=creation_turn,
                creation_kind=kind,
                provenance_ref={
                    "issue_id": issue.issue_id,
                    "source_record_id": source_record_id,
                    "failure_point": issue.failure_point,
                    "track": issue.track.value,
                },
                persistence_scope="shared_shadow_log",
            )
            self._issue_node_ids[issue.issue_id] = node_id

    def _node_ids_for_path(self, path: list[str]) -> list[str]:
        node_ids: list[str] = []
        parent_path: list[str] = []
        for label in path:
            if label == "root":
                node_id = "control:root"
                parent_path.append(label)
            elif label == "session_memory":
                node_id = "control:session_memory"
                if node_id not in self._nodes:
                    self._append_node(
                        node_id,
                        parent_node_id="control:root",
                        parent_path=["root"],
                        creation_turn=0,
                        creation_kind="control",
                        provenance_ref={"source": "builtin:quantitative_memory"},
                        persistence_scope="run_seed",
                    )
                parent_path.append(label)
            elif label.startswith("session_fact:"):
                node_id = label
                if node_id not in self._nodes:
                    raise ValueError(
                        f"delegation path references an unknown node: {label}"
                    )
                parent_path.append(label)
            else:
                node_id = "control:path:" + "/".join((*parent_path, label))
                if node_id not in self._nodes:
                    self._append_node(
                        node_id,
                        parent_node_id=(
                            node_ids[-1] if node_ids else "control:root"
                        ),
                        parent_path=list(parent_path),
                        creation_turn=0,
                        creation_kind="control",
                        provenance_ref={"source": "builtin:semantic_dispatch_tree"},
                        persistence_scope="run_seed",
                    )
                parent_path.append(label)
            if node_id not in node_ids:
                node_ids.append(node_id)
        return node_ids

    def _memory_events(
        self,
        row: dict[str, Any],
        use_turn: int,
        record_id: str,
    ) -> list[dict[str, Any]]:
        events = []
        for entry in row["trace"]:
            if not entry.startswith("reference_bind:"):
                continue
            alias, *fields = entry[len("reference_bind:") :].split(";")
            values = {
                key: value
                for item in fields
                if "=" in item
                for key, value in (item.split("=", 1),)
            }
            if "source_turn" not in values or "slot" not in values:
                raise ValueError("memory binding trace lacks source turn or slot")
            key = (alias, int(values["source_turn"]), values["slot"])
            node_id = self._fact_node_ids.get(key)
            if node_id is None:
                raise ValueError(
                    f"memory binding has no growth node: {alias}/{key[1]}/{key[2]}"
                )
            events.append(
                {
                    "node_id": node_id,
                    "source_turn": key[1],
                    "use_turn": use_turn,
                    "row_id": record_id,
                    "binding_trace": entry,
                }
            )
        return events

    def _boundary_events(
        self,
        row: dict[str, Any],
        use_turn: int,
    ) -> list[dict[str, Any]]:
        events = []
        for entry in row["trace"]:
            matched = next(
                (
                    (marker, kind)
                    for marker, kind in _BOUNDARY_MARKERS.items()
                    if entry == marker or entry.startswith(marker)
                ),
                None,
            )
            if matched is None:
                continue
            marker, event_type = matched
            node_id = None
            for record in reversed(self._entries):
                if (
                    record["creation_turn"] == use_turn
                    and record["creation_kind"] == "boundary_observation"
                    and record["provenance_ref"].get("source_record_id")
                    == row["id"]
                ):
                    node_id = record["node_id"]
                    break
            if node_id is None:
                node_id = "control:boundary:" + event_type
                if node_id not in self._nodes:
                    self._append_node(
                        node_id,
                        parent_node_id="control:root",
                        parent_path=["root"],
                        creation_turn=0,
                        creation_kind="control",
                        provenance_ref={"source": f"builtin:{marker}"},
                        persistence_scope="run_seed",
                    )
            events.append(
                {
                    "event_type": event_type,
                    "node_id": node_id,
                    "use_turn": use_turn,
                    "row_id": row["id"],
                    "trace_marker": entry,
                    "premise_flags": row["premise_flags"],
                    "outcome": row["status"],
                }
            )
        return events

    def _record_effects(
        self,
        row: dict[str, Any],
        use_turn: int,
        node_ids: list[str],
        approval_chain_ref: list[dict[str, Any]],
    ) -> None:
        selected_route = "/".join(row["delegation_path"])
        observed_prior_route = (
            self._baseline_routes.get(row["id"])
            if row["phase"] != "baseline"
            else None
        )
        for event in row["memory_binding_events"]:
            self._append_effect(
                event["node_id"],
                row,
                use_turn,
                "memory_binding_selected",
                selected_route,
                observed_prior_route=observed_prior_route,
            )
        if row["status"] != Outcome.ANSWERED.value:
            return
        for approval in approval_chain_ref:
            node_id = approval["node_id"]
            if node_id not in node_ids:
                continue
            if not any(
                segment in {"approved_expansion", "builtin.approved_expansion"}
                for segment in row["delegation_path"]
            ):
                continue
            prior_path = list(row["delegation_path"])
            if prior_path and prior_path[-1] == "approved_expansion":
                prior_path[-1] = "builtin:" + (
                    row["semantic_species"] or "fallback"
                )
            self._append_effect(
                node_id,
                row,
                use_turn,
                "approved_rule_selected",
                selected_route,
                approval_chain_ref=approval,
                observed_prior_route=observed_prior_route,
                constructed_prior_route=(
                    {
                        "route": "/".join(prior_path),
                        "method": "approved_expansion_segment_replaced",
                        "executed": False,
                    }
                    if observed_prior_route is None
                    else None
                ),
            )

    def _append_effect(
        self,
        node_id: str,
        row: dict[str, Any],
        use_turn: int,
        effect_type: str,
        selected_route: str,
        *,
        approval_chain_ref: dict[str, Any] | None = None,
        observed_prior_route: dict[str, Any] | None = None,
        constructed_prior_route: dict[str, Any] | None = None,
    ) -> None:
        if observed_prior_route is not None and constructed_prior_route is not None:
            raise ValueError(
                "routing effect cannot mix observed and constructed prior routes"
            )
        node = self._nodes[node_id]
        creation_turn = node["creation_turn"]
        if creation_turn >= use_turn:
            raise ValueError(
                f"routing effect violates creation-before-use: {node_id}"
            )
        key = (node_id, row["id"], use_turn, effect_type)
        if key in self._effect_keys:
            return
        prior_route = (
            {
                "kind": "observed_prior_route",
                **observed_prior_route,
            }
            if observed_prior_route is not None
            else {
                "kind": "constructed_prior_route",
                **constructed_prior_route,
            }
            if constructed_prior_route is not None
            else None
        )
        payload = {
            "node_id": node_id,
            "creation_turn": creation_turn,
            "use_turn": use_turn,
            "row_id": row["id"],
            "effect_type": effect_type,
            "counterfactual_or_prior_route": prior_route,
            "observed_prior_route": observed_prior_route,
            "constructed_prior_route": constructed_prior_route,
            "prior_route_status": (
                "observed"
                if observed_prior_route is not None
                else "constructed"
                if constructed_prior_route is not None
                else "unmeasured"
            ),
            "selected_route": selected_route,
        }
        if approval_chain_ref is not None:
            payload["approval_chain_ref"] = approval_chain_ref
        payload["event_id"] = hashlib.sha256(_canonical_bytes(payload)).hexdigest()
        self._effects.append(payload)
        self._effect_keys.add(key)

    def _append_node(
        self,
        node_id: str,
        *,
        parent_path: list[str],
        creation_turn: int,
        creation_kind: str,
        provenance_ref: dict[str, Any],
        persistence_scope: str,
        parent_node_id: str | None = None,
    ) -> None:
        if node_id in self._nodes:
            raise ValueError(f"growth node already registered: {node_id}")
        if creation_turn < 0:
            raise ValueError("growth node creation_turn cannot be negative")
        if parent_path is None and parent_node_id is None:
            raise ValueError("growth nodes require parent_path or parent_node_id")
        payload = {
            "node_id": node_id,
            "parent_path": parent_path or [],
            "creation_turn": creation_turn,
            "creation_kind": creation_kind,
            "provenance_ref": provenance_ref,
            "persistence_scope": persistence_scope,
            "append_sequence": len(self._entries) + 1,
            "previous_entry_sha256": self._last_hash,
        }
        if parent_node_id is not None:
            if parent_node_id not in self._nodes:
                raise ValueError(f"unknown parent growth node: {parent_node_id}")
            payload["parent_node_id"] = parent_node_id
        entry_hash = hashlib.sha256(_canonical_bytes(payload)).hexdigest()
        payload["entry_sha256"] = entry_hash
        self._entries.append(payload)
        self._nodes[node_id] = payload
        self._last_hash = entry_hash

    def export(self) -> dict[str, Any]:
        valid_effects = [
            event
            for event in self._effects
            if event["creation_turn"] < event["use_turn"]
            and event["node_id"] in self._nodes
        ]
        previous_hash = None
        hash_chain_valid = True
        for expected_sequence, entry in enumerate(self._entries, start=1):
            payload = {
                key: value
                for key, value in entry.items()
                if key != "entry_sha256"
            }
            expected_hash = hashlib.sha256(_canonical_bytes(payload)).hexdigest()
            if (
                entry["append_sequence"] != expected_sequence
                or entry["previous_entry_sha256"] != previous_hash
                or entry["entry_sha256"] != expected_hash
            ):
                hash_chain_valid = False
                break
            previous_hash = entry["entry_sha256"]
        return {
            "schema_version": 2,
            "growth_node_registry": {
                "schema_version": 2,
                "entry_count": len(self._entries),
                "last_entry_sha256": self._last_hash,
                "entries": list(self._entries),
            },
            "routing_effect_events": {
                "schema_version": 2,
                "event_count": len(self._effects),
                "valid_event_count": len(valid_effects),
                "events": list(self._effects),
            },
            "validation": {
                "all_delegation_node_ids_resolve": all(
                    node_id in self._nodes
                    for node_id in self._delegation_node_refs
                ),
                "all_routing_effects_precede_use": (
                    len(valid_effects) == len(self._effects)
                ),
                "append_only_hash_chain_valid": hash_chain_valid,
            },
        }
