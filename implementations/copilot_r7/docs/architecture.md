
# Architecture notes

## High-level shape

The implementation is centered on `ConversationSession` in `rule_core.py`. A session receives one natural-language turn at a time and returns a deterministic response object. Internally it maintains compact conversational/quantity state rather than relying on an external model or service.

Major implementation concerns visible in the code and tests:

1. **Input semantics** — parse quantity facts, comparisons, ratios, part-whole relations, changes, references, and question intent into explicit semantic assertions.
2. **Memory and reference binding** — retain canonical entity/measure bindings, source turns, conflict/update ordering, and evidence needed to answer delayed references.
3. **Conservative answerability** — answer only when a supported semantic route and sufficient bound evidence exist; otherwise return a non-answer boundary.
4. **Arithmetic and units** — normalize compatible units where supported, preserve incompatibility boundaries, and avoid fabricating answers across incompatible dimensions.
5. **Change semantics** — distinguish cumulative change, net change, final state, directional comparisons, and signed vs unsigned surfaces.
6. **Premise truth/conflict reporting** — surface contradictions and false-premise conditions explicitly.
7. **Learning/candidate machinery** — shadow observations, clusters, generated hypotheses, seed relations, and review gates are represented as deterministic data structures. Frequency alone is not treated as correctness evidence.
8. **Evidence streaming** — JSONL shard writing and verification support bounded-memory replay/audit workflows.

## Replay harness

`r34_continuous_replay.py` replays an ordered stream through a single `ConversationSession` and emits rows containing outcome, answer projection, source-turn evidence, diagnostics, semantic route, and memory-binding evidence. It intentionally omits source text and hidden labels from replay rows.

The public authored stream included in this export is a regression fixture authored in the original workspace. It is not a hidden evaluation corpus.

## Boundary philosophy

The system prefers an explicit non-answer to a guessed answer. A semantic surface being similar to a supported construction is not enough: tests cover negative controls such as incompatible units, part-whole/ratio confusion, wrong-direction premises, and ordinary mixed-unit sums.
