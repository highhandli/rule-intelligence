from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any


_MANIFEST_VERSION = 1
_SAFE_PREFIX = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")


class EvidenceShardWriter:
    """Write JSON records into bounded, hash-auditable JSONL shards."""

    def __init__(
        self,
        output_dir: str | Path,
        prefix: str,
        records_per_shard: int = 1000,
    ) -> None:
        if not _SAFE_PREFIX.fullmatch(prefix):
            raise ValueError("prefix must be a safe filename component")
        if records_per_shard < 1:
            raise ValueError("records_per_shard must be positive")

        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=False)
        self.prefix = prefix
        self.records_per_shard = records_per_shard
        self.manifest_path = self.output_dir / f"{prefix}_manifest.json"
        self._shards: list[dict[str, Any]] = []
        self._handle = None
        self._hasher = None
        self._shard_bytes = 0
        self._shard_records = 0
        self._total_records = 0
        self._closed = False
        self._write_manifest(complete=False)

    def append(self, record: Any) -> None:
        if self._closed:
            raise ValueError("cannot append after the evidence writer is closed")
        if self._handle is None:
            self._open_shard()

        raw = (
            json.dumps(
                record,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            )
            + "\n"
        ).encode("utf-8")
        self._handle.write(raw)
        self._hasher.update(raw)
        self._shard_bytes += len(raw)
        self._shard_records += 1
        self._total_records += 1
        if self._shard_records == self.records_per_shard:
            self._finish_shard()
            self._write_manifest(complete=False)

    def close(self) -> dict[str, Any]:
        if self._closed:
            raise ValueError("evidence writer is already closed")
        if self._handle is not None:
            self._finish_shard()
        self._closed = True
        return self._write_manifest(complete=True)

    def __enter__(self) -> EvidenceShardWriter:
        return self

    def __exit__(self, exception_type, exception, traceback) -> bool:
        if exception_type is None:
            self.close()
        elif self._handle is not None:
            self._handle.close()
            self._handle = None
        return False

    def _open_shard(self) -> None:
        shard_number = len(self._shards) + 1
        path = self.output_dir / f"{self.prefix}_{shard_number:05d}.jsonl"
        self._handle = path.open("xb")
        self._hasher = hashlib.sha256()
        self._shard_bytes = 0
        self._shard_records = 0

    def _finish_shard(self) -> None:
        if self._handle is None or self._hasher is None:
            raise RuntimeError("no open evidence shard to finish")
        self._handle.flush()
        os.fsync(self._handle.fileno())
        path = Path(self._handle.name)
        self._handle.close()
        self._shards.append(
            {
                "path": path.name,
                "record_count": self._shard_records,
                "byte_length": self._shard_bytes,
                "sha256_file_bytes": self._hasher.hexdigest(),
            }
        )
        self._handle = None
        self._hasher = None
        self._shard_bytes = 0
        self._shard_records = 0

    def _write_manifest(self, complete: bool) -> dict[str, Any]:
        manifest = {
            "schema_version": _MANIFEST_VERSION,
            "prefix": self.prefix,
            "complete": complete,
            "records_per_shard": self.records_per_shard,
            "record_count": self._total_records,
            "shards": list(self._shards),
        }
        temporary_path = self.manifest_path.with_suffix(".json.tmp")
        with temporary_path.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(
                manifest,
                handle,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            )
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, self.manifest_path)
        return manifest


def verify_evidence_shards(
    output_dir: str | Path,
    manifest_name: str,
) -> dict[str, int]:
    directory = Path(output_dir)
    if Path(manifest_name).name != manifest_name:
        raise ValueError("manifest_name must not contain a directory path")
    manifest = json.loads(
        (directory / manifest_name).read_text(encoding="utf-8")
    )
    if manifest.get("schema_version") != _MANIFEST_VERSION:
        raise ValueError("unsupported evidence manifest schema")
    if manifest.get("complete") is not True:
        raise ValueError("evidence manifest is incomplete")

    prefix = manifest["prefix"]
    records_per_shard = manifest["records_per_shard"]
    if not _SAFE_PREFIX.fullmatch(prefix) or records_per_shard < 1:
        raise ValueError("invalid evidence manifest settings")

    total_records = 0
    for index, shard in enumerate(manifest["shards"], start=1):
        shard_name = shard["path"]
        expected_name = f"{prefix}_{index:05d}.jsonl"
        if shard_name != expected_name:
            raise ValueError("evidence shard sequence is invalid")
        shard_path = directory / shard_name
        hasher = hashlib.sha256()
        byte_length = 0
        record_count = 0
        with shard_path.open("rb") as handle:
            for raw in handle:
                if not raw.endswith(b"\n"):
                    raise ValueError(f"unterminated evidence record in {shard_name}")
                json.loads(raw.decode("utf-8"))
                hasher.update(raw)
                byte_length += len(raw)
                record_count += 1
        if record_count < 1 or record_count > records_per_shard:
            raise ValueError(f"invalid record count in {shard_name}")
        if index < len(manifest["shards"]) and record_count != records_per_shard:
            raise ValueError(f"non-final shard is incomplete: {shard_name}")
        if (
            record_count != shard["record_count"]
            or byte_length != shard["byte_length"]
            or hasher.hexdigest() != shard["sha256_file_bytes"]
        ):
            raise ValueError(f"evidence shard integrity check failed: {shard_name}")
        total_records += record_count

    if total_records != manifest["record_count"]:
        raise ValueError("evidence manifest record count does not match shards")
    return {
        "record_count": total_records,
        "shard_count": len(manifest["shards"]),
    }
