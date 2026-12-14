from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from evidence_stream import EvidenceShardWriter, verify_evidence_shards


class EvidenceShardWriterTests(unittest.TestCase):
    def test_writes_and_verifies_ten_thousand_records(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory) / "evidence"
            with EvidenceShardWriter(
                output_dir,
                "turns",
                records_per_shard=1000,
            ) as writer:
                for index in range(10_000):
                    writer.append({"turn": index + 1, "answer": str(index)})

            result = verify_evidence_shards(output_dir, "turns_manifest.json")
            manifest = json.loads(
                (output_dir / "turns_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(result, {"record_count": 10_000, "shard_count": 10})
            self.assertTrue(manifest["complete"])
            self.assertEqual(
                [shard["record_count"] for shard in manifest["shards"]],
                [1000] * 10,
            )

    def test_rejects_modified_shard(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory) / "evidence"
            with EvidenceShardWriter(output_dir, "turns", 1) as writer:
                writer.append({"turn": 1})
            shard_path = output_dir / "turns_00001.jsonl"
            shard_path.write_text('{"turn":2}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "integrity check failed"):
                verify_evidence_shards(output_dir, "turns_manifest.json")


if __name__ == "__main__":
    unittest.main()
