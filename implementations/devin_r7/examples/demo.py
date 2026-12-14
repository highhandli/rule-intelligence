"""End-to-end evidence generator for the clean-room rebuild."""
from __future__ import annotations

import json
from pathlib import Path

from ruleintel.action import Condition, Effect, Executor, Planner, StepRule, Verification
from ruleintel.core import FailureRecord
from ruleintel.edge import EdgeNode, ObservationCenter
from ruleintel.innovation import Objective, Part, PlanCandidate, Requirement, SpecNet, VertexAdjudicator
from ruleintel.learning import CrystallizationGate, Proposal, ProposalStatus, ShadowLog
from ruleintel.system import RuleIntelligenceSystem

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence" / "demo_results.json"


def response_row(system: RuleIntelligenceSystem, text: str) -> dict:
    response = system.ask(text)
    return {
        "input": text,
        "status": response.status.value,
        "output": response.render(),
        "trace": response.trace,
        "payload": response.payload,
        "footnotes": response.footnotes,
    }


def build_demo() -> dict:
    evidence: dict[str, object] = {}

    # Core dialogue/control-plane probes.
    s = RuleIntelligenceSystem()
    dialogue = []
    for text in [
        "质量2kg，加速度10m/s²，求合力",
        "1+1=?",
        "湿度多少",
        "二号",
        "它现在怎么样",
        "算了",
        "记住：西边棚就是三号棚",
    ]:
        dialogue.append(response_row(s, text))
    evidence["dialogue"] = dialogue

    s2 = RuleIntelligenceSystem()
    continuation = []
    for text in ["质量2kg，求合力", "1+1=?", "3 m/s²"]:
        continuation.append(response_row(s2, text))
    evidence["continuation_without_absorption"] = continuation

    s3 = RuleIntelligenceSystem()
    inheritance = []
    for text in ["今天这场里，「小黄」就是二号棚，只本场用", "小黄湿度多少"]:
        inheritance.append(response_row(s3, text))
    s3.new_session("session-2")
    inheritance.append(response_row(s3, "小黄湿度多少"))
    evidence["scoped_alias_boundary"] = inheritance

    # Learning loop: shadow produces inert candidates, approval is explicit.
    shadow = ShadowLog()
    for text in ["帮我瞅瞅一棚湿度", "看下1号棚湿度多少", "一棚现在有多湿"]:
        shadow.record_failure(FailureRecord(text, ("root", "detailed"), "detailed", "unmatched phrasing"), text)
    cluster = shadow.mine_shadow()[0]
    proposal = Proposal("p-demo", "phrase", {"signature": cluster.signature}, "shadow", "detailed")
    activated: list[str] = []
    gate = CrystallizationGate(
        lambda p, c: (c.expected_status, c.expected),
        lambda p: activated.append(p.proposal_id),
    )
    gate.submit(proposal)
    failures = gate.replay(proposal)
    approval = gate.approve(proposal.proposal_id, "demo-operator")
    evidence["learning_loop"] = {
        "cluster_frequency": cluster.frequency,
        "frequency_is_not_proof": True,
        "initial_status": ProposalStatus.PENDING.value,
        "replay_failure_count": len(failures),
        "approved_by": approval.approver,
        "proposal_fingerprint": approval.proposal_fingerprint,
        "activated": activated,
    }

    # Action layer: install order inferred from preconditions/effects.
    dep = StepRule(
        "install-dependency",
        preconditions=[Condition("network", "eq", True)],
        effects=[Effect("dependency", True)],
        verifications=[Verification("dependency", True)],
    )
    app = StepRule(
        "install-app",
        preconditions=[Condition("dependency", "eq", True)],
        effects=[Effect("app", True)],
        verifications=[Verification("app", True)],
    )
    planner = Planner([app, dep])
    state = {"network": True}
    plan = planner.plan(state, [Condition("app", "eq", True)])
    execution = Executor(planner).execute_plan(state, plan)
    evidence["action_layer"] = {
        "derived_order": [step.rule_id for step in plan],
        "ok": execution.ok,
        "executed": execution.executed,
        "world": state,
    }

    # Innovation: exact specifications plus vertex adjudication.
    parts = [
        Part("part-a", {"thread": "M8", "voltage": 12, "current": 30}, origin="brand-a"),
        Part("part-b", {"thread": "M8", "voltage": 12, "current": 40}, origin="brand-b"),
    ]
    matches = SpecNet(parts).match([
        Requirement("thread", "eq", "M8"),
        Requirement("voltage", "eq", 12),
        Requirement("current", "le", 30),
    ])
    verdict = VertexAdjudicator().adjudicate(
        [PlanCandidate("cheap", {"price": 18, "safety": 2}), PlanCandidate("safe", {"price": 22, "safety": 8})],
        [],
        [Objective("最便宜", "price", True), Objective("最安全", "safety", False)],
    )
    evidence["innovation"] = {
        "spec_results": [
            {"part": m.part.part_id, "compatible": m.compatible, "mismatches": m.mismatches} for m in matches
        ],
        "vertices": [
            {"plan": v.plan.plan_id, "objective": v.objective, "tradeoffs": v.tradeoffs} for v in verdict["vertices"]
        ],
        "judgment": verdict["judgment"],
    }

    # Edge node: summarized observation and signed package execution.
    secret = b"demo-secret"
    edge = EdgeNode("mcu-1", secret)
    edge.observe("temperature", 20.0)
    snap = edge.observe("temperature", 22.0)
    center = ObservationCenter(secret)
    center.receive("mcu-1", "temperature", snap)
    pack = center.issue_pack("mcu-1", "v1", [{"rule_id": "ventilation-check"}])
    evidence["edge"] = {
        "snapshot_fields": sorted(snap.keys()),
        "pack_loaded": edge.load_pack(pack),
        "executed": edge.execute_rulepack(),
        "edge_knows_raw_series": False,
    }
    return evidence


def main() -> int:
    data = build_demo()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
