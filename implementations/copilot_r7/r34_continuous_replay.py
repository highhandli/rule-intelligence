from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any

from rule_core import (
    ConversationSession,
    Outcome,
    SharedMemory,
    _canonical_quantity_measure_label,
)


ROOT = Path(__file__).resolve().parent
R33_CORPUS = ROOT / "r33_holdout_corpus_5000.json"
AUTHORED_STREAM = ROOT / "r34_authored_surface_stream.json"
OUTPUT_ROOT = ROOT / "evidence" / "r34_copilot_continuous_replay"
BEFORE_RUN_ID = "r34-cs-copilot-014-final-v3"
R33_CORPUS_SHA256 = "6b9b3ea579ced2562bdd0907a87bd6e4b074509c7838225c0fecec1fe381ae02"
ANSWER_PATTERN = re.compile(
    r"(?P<value>[+-]?\d+(?:\.\d+)?)\s*(?P<unit>[^\d=]*)$"
)
SOURCE_TURN_PATTERN = re.compile(r"(?:source_turn|from_turn|to_turn)=(\d+)")
DIAGNOSTIC_PREFIXES = (
    "reference_",
    "semantic_binding_",
    "semantic_difference_declined:",
    "quantity_fact_recorded:",
    "quantity_fact_skipped:",
    "multi_sum_part_whole_conflict_gate",
    "part_whole_relationship_conflict_gate",
    "premise_truth_report",
    "contradiction_detection",
    "change_final_value_answer",
    "change_sequence_answer",
    "comparison_difference_answer",
    "change_magnitude_answer",
    "semantic_sum_answer",
    "semantic_ratio_answer",
    "semantic_part_whole_ratio_answer",
    "cross_unit_comparison_answer",
    "semantic_resolution:",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_items(path: Path) -> list[dict[str, str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    raw_items = payload.get("items")
    if not isinstance(raw_items, list):
        raise ValueError(f"{path.name} must contain an items array")
    items: list[dict[str, str]] = []
    for row in raw_items:
        if not isinstance(row, dict):
            raise ValueError(f"{path.name} contains a non-object row")
        row_id = row.get("id")
        text = row.get("text")
        if not isinstance(row_id, str) or not isinstance(text, str):
            raise ValueError(f"{path.name} rows must have string id and text")
        items.append({"id": row_id, "text": text})
    return items


def _validate_order(
    items: list[dict[str, str]],
    prefix: str,
    expected_count: int | None,
) -> None:
    if expected_count is not None and len(items) != expected_count:
        raise ValueError(
            f"expected {expected_count} rows, found {len(items)}"
        )
    expected_ids = (
        f"{prefix}{index:04d}" for index in range(1, len(items) + 1)
    )
    for position, (item, expected_id) in enumerate(
        zip(items, expected_ids, strict=True),
        start=1,
    ):
        if item["id"] != expected_id:
            raise ValueError(
                f"row order discontinuity at turn {position}: "
                f"expected {expected_id}, found {item['id']}"
            )


def _answer(response: Any) -> dict[str, str | None]:
    if response.outcome is not Outcome.ANSWERED:
        return {"value": None, "unit": None}
    match = ANSWER_PATTERN.search(response.message)
    if match is None:
        return {"value": None, "unit": None}
    return {
        "value": format(Decimal(match.group("value")).normalize(), "f"),
        "unit": match.group("unit").strip() or None,
    }


def _boundary(response: Any) -> str:
    return {
        Outcome.ANSWERED: "answered",
        Outcome.NEED_INPUT: "clarify",
        Outcome.PREMISE_CONTRADICTION: "reject_conflicting_premise",
        Outcome.NO_EVIDENCE: "decline_without_evidence",
        Outcome.NOT_APPLICABLE: "not_applicable",
    }.get(response.outcome, "no_numeric_answer")


def _row_record(
    row_id: str,
    turn: int,
    session: ConversationSession,
    response: Any,
    source_text: str,
) -> dict[str, Any]:
    diagnostics = [
        item
        for item in session.last_trace
        if item.startswith(DIAGNOSTIC_PREFIXES)
    ]
    memory_write_diagnostics = [
        item
        for item in session.last_trace
        if item.startswith(
            ("quantity_fact_recorded:", "quantity_fact_skipped:")
        )
    ]
    source_turns = sorted(
        {
            int(match.group(1))
            for item in diagnostics
            for match in SOURCE_TURN_PATTERN.finditer(item)
        }
    )
    answer = _answer(response)
    memory_binding_evidence = []
    for item in session.last_quantity_memory_diagnostics:
        evidence = dict(item)
        entity_span = evidence.get("raw_entity_span")
        measure_span = evidence.get("raw_measure_span")
        entity_matches = False
        measure_matches = False
        if isinstance(entity_span, dict) and isinstance(
            evidence.get("canonical_entity_alias"), str
        ):
            start = entity_span.get("start")
            end = entity_span.get("end")
            entity_matches = (
                isinstance(start, int)
                and isinstance(end, int)
                and 0 <= start <= end <= len(source_text)
                and source_text[start:end]
                == evidence["canonical_entity_alias"]
            )
        if isinstance(measure_span, dict) and isinstance(
            evidence.get("canonical_measure_key"), str
        ):
            start = measure_span.get("start")
            end = measure_span.get("end")
            measure_matches = (
                isinstance(start, int)
                and isinstance(end, int)
                and 0 <= start <= end <= len(source_text)
                and _canonical_quantity_measure_label(source_text[start:end])
                == evidence["canonical_measure_key"]
            )
        evidence["identity_assertions"] = {
            "entity_slice_equals_canonical_alias": entity_matches,
            "measure_slice_canonicalizes_to_key": measure_matches,
        }
        if evidence.get("written") and not (entity_matches and measure_matches):
            raise ValueError(
                f"memory binding identity assertion failed on turn {turn}"
            )
        memory_binding_evidence.append(evidence)
    return {
        "id": row_id,
        "turn": turn,
        "status": "processed",
        "outcome": response.outcome.value,
        "semantic_route": (
            session.last_semantic_route.species.value
            if session.last_semantic_route is not None
            else None
        ),
        "answer_value": answer["value"],
        "answer_unit": answer["unit"],
        "source_turns": source_turns,
        "semantic_evidence": list(session.last_semantic_diagnostics),
        "binding_diagnostics": [
            item
            for item in diagnostics
            if item.startswith(
                (
                    "reference_bind:",
                    "reference_superseded_excluded:",
                    "semantic_binding_",
                )
            )
        ],
        "memory_write_diagnostics": memory_write_diagnostics,
        "memory_binding_evidence": memory_binding_evidence,
        "refusal_boundary": _boundary(response),
        "boundary_diagnostics": diagnostics,
        "missing": list(response.missing),
    }


def _replay(
    items: list[dict[str, str]],
    output_dir: Path,
    stream_name: str,
    order_prefix: str,
    expected_count: int | None,
) -> dict[str, Any]:
    _validate_order(items, order_prefix, expected_count)
    output_dir.mkdir(parents=True, exist_ok=False)
    records_path = output_dir / "rows.jsonl"
    session = ConversationSession(SharedMemory())
    outcomes: Counter[str] = Counter()
    diagnostic_counts: Counter[str] = Counter()
    answer_count = 0
    binding_count = 0
    clarification_count = 0
    refusal_count = 0
    memory_write_count = 0
    skipped_memory_write_count = 0
    order_digest = hashlib.sha256()

    with records_path.open("w", encoding="utf-8", newline="\n") as records:
        for turn, item in enumerate(items, start=1):
            response = session.process(item["text"])
            record = _row_record(
                item["id"],
                turn,
                session,
                response,
                item["text"],
            )
            records.write(
                json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
            )
            if turn % 50 == 0:
                records.flush()
            outcomes[response.outcome.value] += 1
            diagnostic_counts.update(record["boundary_diagnostics"])
            answer_count += record["answer_value"] is not None
            binding_count += bool(record["binding_diagnostics"])
            clarification_count += record["refusal_boundary"] == "clarify"
            refusal_count += record["refusal_boundary"] in {
                "reject_conflicting_premise",
                "decline_without_evidence",
                "not_applicable",
            }
            memory_write_count += sum(
                item.startswith("quantity_fact_recorded:")
                for item in record["memory_write_diagnostics"]
            )
            skipped_memory_write_count += sum(
                item.startswith("quantity_fact_skipped:")
                for item in record["memory_write_diagnostics"]
            )
            order_digest.update(item["id"].encode("utf-8"))
            order_digest.update(b"\n")

    summary = {
        "schema_version": 1,
        "stream_name": stream_name,
        "rows_expected": expected_count,
        "rows_processed": len(items),
        "row_order": {
            "checked_in_input_order": True,
            "sequence_contiguous": True,
            "first_id": items[0]["id"] if items else None,
            "last_id": items[-1]["id"] if items else None,
            "ids_sha256": order_digest.hexdigest(),
        },
        "session": {
            "session_instances": 1,
            "resets_within_stream": 0,
            "turns_final": session.turn,
        },
        "control_counts": {
            "outcomes": dict(sorted(outcomes.items())),
            "numeric_answer_fields_present": answer_count,
            "rows_with_binding_diagnostics": binding_count,
            "clarification_boundaries": clarification_count,
            "refusal_or_no-answer_boundaries": refusal_count,
            "quantity_facts_recorded": memory_write_count,
            "quantity_facts_skipped": skipped_memory_write_count,
            "diagnostic_markers": dict(sorted(diagnostic_counts.items())),
        },
    }
    summary_path = output_dir / "summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return summary


def _write_manifest(run_dir: Path, summaries: list[dict[str, Any]]) -> None:
    before_root = OUTPUT_ROOT / BEFORE_RUN_ID
    paths = (
        R33_CORPUS,
        AUTHORED_STREAM,
        ROOT / "rule_core.py",
        ROOT / "run_r25_r24_5000_coldrun.py",
        ROOT / "r28_structural_audit.py",
        ROOT / "r23_replay_baseline_v2.json",
        ROOT / "test_rule_core.py",
        ROOT / "test_r27_semantics.py",
        ROOT / "test_r23_regression.py",
        ROOT / "test_r31_behavior.py",
        ROOT / "test_r32_readiness.py",
        ROOT / "r25_validation.py",
        ROOT / "test_r25_validation.py",
        ROOT / "test_r34_continuous_replay.py",
        ROOT / "r34_continuous_replay.py",
        *(
            path
            for stream_dir in (
                before_root / "r33_5000",
                before_root / "r34_authored",
            )
            for path in (stream_dir / "rows.jsonl", stream_dir / "summary.json")
        ),
        before_root / "manifest.json",
        *(
            path
            for stream_dir in (
                run_dir / "r33_5000",
                run_dir / "r34_authored",
            )
            for path in (stream_dir / "rows.jsonl", stream_dir / "summary.json")
        ),
        run_dir / "behavior_transitions_unscored.json",
        *(
            (run_dir / "resource_sample.json",)
            if (run_dir / "resource_sample.json").is_file()
            else ()
        ),
    )
    manifest = {
        "schema_version": 1,
        "run_id": run_dir.name,
        "row_evidence_fields": [
            "id",
            "turn",
            "status",
            "outcome",
            "semantic_route",
            "answer_value",
            "answer_unit",
            "source_turns",
            "semantic_evidence",
            "binding_diagnostics",
            "memory_write_diagnostics",
            "memory_binding_evidence",
            "refusal_boundary",
            "boundary_diagnostics",
            "missing",
        ],
        "evidence_scope": (
            "Observed outcomes and diagnostics only; source text and correctness "
            "judgments are omitted."
        ),
        "span_offset_semantics": (
            "Offsets are zero-based Unicode code-point indices with half-open ends."
        ),
        "self_hash_semantics": (
            "This manifest excludes itself from files; no self-hash is claimed."
        ),
        "streams": summaries,
        "files": [
            {
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": _sha256(path),
            }
            for path in paths
        ],
    }
    (run_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _observable_projection(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "outcome": row["outcome"],
        "semantic_route": row.get("semantic_route"),
        "answer_value": row["answer_value"],
        "answer_unit": row["answer_unit"],
        "refusal_boundary": row["refusal_boundary"],
        "source_turns": row["source_turns"],
        "binding_diagnostics": row["binding_diagnostics"],
    }


def _write_behavior_transitions(run_dir: Path) -> None:
    before_root = OUTPUT_ROOT / BEFORE_RUN_ID
    transitions: dict[str, Any] = {}
    for stream_name, stream_dir in (
        ("r33_5000", "r33_5000"),
        ("r34_authored", "r34_authored"),
    ):
        before_path = before_root / stream_dir / "rows.jsonl"
        after_path = run_dir / stream_dir / "rows.jsonl"
        before_rows = _read_jsonl(before_path)
        after_rows = _read_jsonl(after_path)
        before_by_id = {row["id"]: row for row in before_rows}
        after_by_id = {row["id"]: row for row in after_rows}
        common_ids = [row["id"] for row in before_rows if row["id"] in after_by_id]
        outcome_migrations = Counter(
            (
                before_by_id[row_id]["outcome"],
                after_by_id[row_id]["outcome"],
            )
            for row_id in common_ids
        )
        transitions[stream_name] = {
            "rows_compared": len(common_ids),
            "row_order_identity_verified": [
                row["id"] for row in before_rows if row["id"] in after_by_id
            ]
            == [row["id"] for row in after_rows if row["id"] in before_by_id],
            "new_rows_after_only": [
                row["id"] for row in after_rows if row["id"] not in before_by_id
            ],
            "outcome_migrations_unscored": [
                {
                    "before": before,
                    "after": after,
                    "rows": count,
                }
                for (before, after), count in sorted(outcome_migrations.items())
            ],
            "rows": [
                {
                    "id": row_id,
                    "before": _observable_projection(before_by_id[row_id]),
                    "after": _observable_projection(after_by_id[row_id]),
                    "changed": _observable_projection(before_by_id[row_id])
                    != _observable_projection(after_by_id[row_id]),
                }
                for row_id in common_ids
            ],
        }
    report = {
        "schema_version": 1,
        "comparison": f"{BEFORE_RUN_ID} vs {run_dir.name} observable behavior",
        "scoring": "unscored",
        "r34b_tradeoff": {
            "benefit_to_harm_ratio": None,
            "reason_unscored": (
                "No truth labels or correctness judgments were read or generated; "
                "observable transitions do not establish accuracy gains or regressions."
            ),
        },
        "streams": transitions,
    }
    (run_dir / "behavior_transitions_unscored.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def run(run_id: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,40}", run_id):
        raise ValueError("run id must contain only lowercase letters, digits, _ or -")
    corpus_hash = _sha256(R33_CORPUS)
    if corpus_hash != R33_CORPUS_SHA256:
        raise RuntimeError(
            "r33 corpus SHA-256 mismatch; stopped before parsing rows"
        )

    r33_items = _read_items(R33_CORPUS)
    authored_items = _read_items(AUTHORED_STREAM)
    _validate_order(r33_items, "h33-", 5000)
    _validate_order(authored_items, "r34-synth-", None)

    run_dir = OUTPUT_ROOT / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    summaries = [
        _replay(
            r33_items,
            run_dir / "r33_5000",
            "r33_5000_continuous",
            "h33-",
            5000,
        ),
        _replay(
            authored_items,
            run_dir / "r34_authored",
            "r34_authored_continuous",
            "r34-synth-",
            len(authored_items),
        ),
    ]
    _write_behavior_transitions(run_dir)
    _write_manifest(run_dir, summaries)
    return run_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Replay the fixed r33 stream and authored r34 stream continuously."
    )
    parser.add_argument("--run-id", required=True)
    arguments = parser.parse_args(argv)
    output = run(arguments.run_id)
    print(output.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
