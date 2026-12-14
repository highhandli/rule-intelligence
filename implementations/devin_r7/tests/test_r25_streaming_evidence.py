import json
from pathlib import Path
import shutil
import tempfile
import unittest

from ruleintel.evidence_stream import (
    IncrementalCheckpointWriter,
    JsonlShardWriter,
    MemoryBudget,
    canonical_bytes,
    iter_jsonl,
    memory_snapshot,
    sha256_file,
    verify_checkpoint_manifest,
    verify_shard_manifest,
)
from ruleintel.hypothesis_experiment import prepare_induction_from_texts
from ruleintel.hypothesis_induction import OracleSelectionService, build_hypothesis_review_matrix, iter_hypothesis_review_matrix
from ruleintel.oracle_release import compact_matrix_citation, oracle_residency_audit, release_gate_oracle_details


class R25StreamingEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="r25-evidence-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_jsonl_shards_rotate_and_verify_without_record_rehydration(self):
        writer = JsonlShardWriter(self.tmp, "probe", max_records_per_shard=2)
        refs = [writer.append({"index": index, "text": "row" + str(index)}) for index in range(5)]
        writer.close()
        self.assertEqual(len(refs), 5)
        verification = verify_shard_manifest(writer.manifest_path)
        self.assertTrue(verification["valid"], verification)
        self.assertEqual(verification["shard_count"], 3)
        self.assertEqual(verification["total_records"], 5)
        rows = []
        for shard in verification["rows"]:
            rows.extend(list(iter_jsonl(Path(shard["path"]))))
        self.assertEqual([row["index"] for row in rows], list(range(5)))

    def test_incremental_checkpoints_verify_chain_and_do_not_embed_history(self):
        writer = IncrementalCheckpointWriter(self.tmp, "probe", interval=2)
        budget = MemoryBudget(warning_bytes=10**9, critical_bytes=2 * 10**9)
        first_refs = [{"record_sha256": "ab" * 32, "shard_path": "s", "shard_sequence": 1, "line_in_shard": 1, "global_record_sequence": 1, "byte_offset": 0, "byte_length": 2}]
        second_refs = [{"record_sha256": "cd" * 32, "shard_path": "s", "shard_sequence": 1, "line_in_shard": 2, "global_record_sequence": 2, "byte_offset": 2, "byte_length": 2}]
        memory = {"before_release": memory_snapshot()}
        writer.write(processed_count=2, increment_records=[{"id": "a"}], increment_refs=first_refs, cursor={"last_id": "a"}, state_summary={"facts": 1}, memory=memory, budget=budget)
        writer.write(processed_count=4, increment_records=[{"id": "b"}], increment_refs=second_refs, cursor={"last_id": "b"}, state_summary={"facts": 2}, memory=memory, budget=budget)
        writer.close()
        verification = verify_checkpoint_manifest(writer.manifest_path)
        self.assertTrue(verification["valid"], verification)
        self.assertEqual(verification["checkpoint_count"], 2)
        payloads = [json.loads((self.tmp / name).read_text(encoding="utf-8")) for name in ("r25_ckpt_probe_0002.json", "r25_ckpt_probe_0004.json")]
        self.assertEqual(payloads[0]["increment"]["count"], 1)
        self.assertEqual(payloads[1]["increment"]["count"], 1)
        self.assertNotIn("a", json.dumps(payloads[1]["increment"]["records"], ensure_ascii=False))
        self.assertEqual(payloads[1]["hash_chain"]["previous_checkpoint_file_sha256"], sha256_file(self.tmp / "r25_ckpt_probe_0002.json")["sha256"])
        ratio = verification["max_checkpoint_bytes"] / max(1, verification["total_bytes"] / verification["checkpoint_count"])
        self.assertLess(ratio, 1.5)

    def test_memory_snapshot_contains_required_watermarks(self):
        row = memory_snapshot()
        self.assertIn("rss_bytes", row)
        self.assertIn("peak_rss_bytes", row)
        self.assertIn("python_object_count", row)
        self.assertGreaterEqual(row["peak_rss_bytes"], 0)

    def test_review_matrix_iterator_matches_materialized_matrix(self):
        train = [
            "红管长8米，蓝管长5米，红管比蓝管长多少？",
            "甲绳长7米，乙绳长4米，甲绳比乙绳长多少？",
        ]
        _system, gate, _clusters, proposals = prepare_induction_from_texts(train)
        proposal = next(item for item in proposals if item.payload.get("hypothesis_space"))
        materialized = build_hypothesis_review_matrix(proposal)
        streamed = list(iter_hypothesis_review_matrix(proposal))
        self.assertEqual(streamed, materialized)
        self.assertEqual(len(streamed), len(proposal.payload["hypothesis_space"]) * len(proposal.negative_witnesses))
        self.assertTrue(gate.pending)

    def test_oracle_detail_release_preserves_runtime_answer_and_causal_chain(self):
        train = [
            "红管长8米，蓝管长5米，红管比蓝管长多少？",
            "甲绳长7米，乙绳长4米，甲绳比乙绳长多少？",
        ]
        system, gate, _clusters, proposals = prepare_induction_from_texts(train)
        proposal = next(item for item in proposals if item.payload.get("hypothesis_space"))
        desired = [row for row in proposal.payload["hypothesis_space"] if row["operation"] == "subtract" and row["scale"] == 1]
        self.assertTrue(desired)
        citation = compact_matrix_citation(
            hypothesis_ids=[row["hypothesis_id"] for row in proposal.payload["hypothesis_space"]],
            witness_count=len(proposal.negative_witnesses),
            matrix_row_count=len(proposal.payload["hypothesis_space"]) * len(proposal.negative_witnesses),
            selected_hypothesis_id=desired[0]["hypothesis_id"],
            matrix_dimensions_exact=True,
            rationale="test citation",
        )
        OracleSelectionService(gate).select(proposal.proposal_id, desired[0]["hypothesis_id"], "r25测试oracle", review_basis=citation)
        before = system.ask("绿管长9米，黄管长2米，绿管比黄管长多少？")
        before_result = (before.status.value, before.payload.get("result"), before.payload.get("unit"))
        before_chain = before.payload.get("approval_causal_chain")
        self.assertTrue(before_chain["answer_depends_on_prior_approval"])
        self.assertEqual(before_chain["approver"], "r25测试oracle")
        self.assertTrue(before_chain["proposal_fingerprint"])

        residency_before = oracle_residency_audit(gate)
        self.assertGreater(residency_before["hypothesis_space_rows_resident"], 0)
        release = release_gate_oracle_details(gate, {proposal.proposal_id: {"proposal_shard": "memory-test-shard"}})
        residency_after = oracle_residency_audit(gate)
        self.assertEqual(release["proposal_count"], len(proposals))
        self.assertEqual(residency_after["hypothesis_space_rows_resident"], 0)
        self.assertEqual(residency_after["negative_witnesses_resident"], 0)
        after = system.ask("绿管长9米，黄管长2米，绿管比黄管长多少？")
        self.assertEqual((after.status.value, after.payload.get("result"), after.payload.get("unit")), before_result)
        self.assertEqual(after.payload["approval_causal_chain"]["selected_hypothesis_id"], before_chain["selected_hypothesis_id"])


if __name__ == "__main__":
    unittest.main()
