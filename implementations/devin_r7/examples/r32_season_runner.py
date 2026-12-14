"""r32 season-parameterized same-holdout runner wrapper.

Construction authorization does not fire this runner.  The wrapper proves that
season identity, corpus identity, artifact names, oracle identity, checkpoint
cost policy, sparse observability export policy, and freeze reference are
external configuration, then refuses to start unless the separate r32 firing-
order document is present.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))

import r29_r24_5000_sameholdout_cold_test as seasonal_runner


def load_config() -> dict:
    return json.loads((ROOT / "examples" / "r32_season_runner_config.json").read_text(encoding="utf-8"))


def configure() -> dict:
    config = load_config()
    freeze_path = ROOT / config["freeze_manifest_path"]
    if freeze_path.exists():
        freeze_doc = json.loads(freeze_path.read_text(encoding="utf-8"))
        config["frozen_file_count"] = int(freeze_doc.get("file_count_unique") or 0)
    return seasonal_runner.configure_season(config)


def fire_authorization_present() -> bool:
    doc = ROOT / "r32-FO-DEVIN-001.md"
    return doc.exists() and "r32-FO-DEVIN-001" in doc.read_text(encoding="utf-8", errors="replace")


def main() -> None:
    config = configure()
    corpus_path = ROOT / config["corpus_file_name"]
    if not fire_authorization_present():
        print(json.dumps({
            "format": "r32_runner_fire_gate_refusal.v1",
            "season": config["season"],
            "runner_parameterized": True,
            "corpus_file_name": config["corpus_file_name"],
            "corpus_present_in_workspace": corpus_path.exists(),
            "output_dir_name": config["output_dir_name"],
            "artifact_prefix": config["artifact_prefix"],
            "evidence_tag": config["evidence_tag"],
            "embed_checkpoint_records": config["embed_checkpoint_records"],
            "sparse_growth_export": config["sparse_growth_export"],
            "fire_started": False,
            "blocking_reason": "separate r32 firing authorization document r32-FO-DEVIN-001.md is absent",
        }, ensure_ascii=False, sort_keys=True))
        raise SystemExit(2)
    seasonal_runner.main()


if __name__ == "__main__":
    main()
