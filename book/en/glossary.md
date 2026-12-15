# Rule Intelligence: Glossary (shared across the book)

This page defines terms used throughout the book. Later chapters cite them without re-arguing.

## The Four Response States

Illustrated with the physics problem from Chapter 2 ("acceleration 10 m/s², mass 2 kg — find the net force"):

| State | Meaning | In the physics problem |
|---|---|---|
| answered | Answered, with derivation and evidence | Complete problem → 20 N with derivation |
| need_input | Missing parameter — asks only for what is missing | No acceleration → asks only for acceleration, never guesses |
| no_evidence | Understood but empty-handed — honest hold, no fall-through | Question understood, but no such relation in the rule base |
| not_applicable | Not my domain — yields to the next layer | Out-of-domain question |

## Ownership Tree / Calling Graph

- **Ownership tree**: every rule has a unique "home" (which expert node it hangs under) — determining who can discover it in automatic routing, where learning surgery inserts, and its lineage coordinates. The organizational dimension.
- **Calling graph**: a script's `call` may target any node (child / sibling / parent); invocation by name is not limited by ownership. The execution dimension. The tree gives addresses; the graph gives expressive power.

## Static Reference / Runtime Invocation

- **Static reference**: call relationships written literally in rule text (`call local count_marks`), analyzable at admission time — the basis for cycle detection.
- **Runtime invocation**: calls decided dynamically by data during execution — governed by redirection counting (path accounting), which prevents runtime infinite loops.

## No Match / No Evidence

- **No match**: no rule's pattern connects with the input — a coverage problem; goes to shadow as raw material for learning.
- **No evidence**: the pattern connected, the question was understood, but evidence is insufficient — not "didn't understand" but "understood, empty-handed." The two are strictly separated: the former falls through the fallback chain to the next layer; the latter holds honestly.

## Generation / Activation

- **Generation** (proposal): a candidate rule is produced — source irrelevant (hand-written / template / LLM draft / statistical mining); enters pending only, with zero effect. The proposal layer may err.
- **Activation** (approval): takes effect only after passing the crystallization gate — replay verification, named approval, lineage registration. Until then the generated artifact has zero influence on the user's world. **Generation is free; activation is licensed** — frequency may trigger a proposal, but cannot prove correctness.

## The Crystallization Gate

The mandatory review mechanism before knowledge enters the base: pending queue → replay verification → named approval (organizational accountability, not cryptographic signature) → lineage registration → effective on admission. Judged by evidence, not by origin. Applies uniformly to rules, routing shortcuts, and frozen statistical models.

## Fail-Closed

When the system fails or does not know, it stops in the safest state: if it cannot answer, it says so — never fabricates. Extended forms: need_input inquiry, not_applicable yielding, refusal-to-compute with explanation. "First learn to shut up, then earn the right to speak."

## The Shadow Channel

The unattended log of unmatched and unhandled inputs — the raw-material pool of learning. Key discipline: every record carries "at which station of the tree it died" (the failure point is the insertion point).

## Lineage

The complete chain every answer can be traced back through: the version of the rule hit, slot-binding values, script execution steps, the original-text positions of numbers, approval records. Original-text bindings are marked with spans; derived values are marked derived — provenance is never forged.

## Cognitive Rules / Skill Rules

- **Cognitive rule**: a rule that understands the world — mapping input expressions to semantics.
- **Skill rule**: a rule that changes the world — corresponding to an executable action. Every skill rule carries **preconditions** (fail-closed at step granularity: verify before firing, no firing when unmet); an unmet precondition becomes a sub-problem itself (recursive resolution, no separate planner needed). Both kinds of knowledge grow on the same tree.

## Extractive Learning / Trial-by-Fire Learning

- **Extractive**: candidate rules extracted from phrasings and documents, admitted after review.
- **Trial-by-fire**: enumerate candidate solutions, try them one by one, crystallize whichever agrees with the factual result — filtered by experiment rather than reverse-engineered from answers. Byproducts: every verified sub-skill enters the library; failed routes are recorded as **negative knowledge** (annotated with the preconditions of failure, so the same pit is never stepped into twice).

## Late Binding / Variant Family

- **Late binding**: execution steps are invoked by name and matched at runtime — the moment a new skill enters the library, old tasks use it automatically; decomposition happens at runtime, not at storage time. Early monolithic rules go through the version-upgrade channel rather than being rewritten.
- **Variant family**: multiple implementations of the same task (the generalist do-it-yourself version, the specialized craftsman version) coexist with distinct preconditions, routed by scenario at runtime — forming the execution domain's fallback chain (prefer the specialist, fall back to the generalist on failure). Multiple implementations are not redundancy but responsiveness to scenario subdivision.

---

## Supplementary Terms (added in the 2026-12 final review)

- **Specification net**: knowledge organized by specification slots rather than by category trees — trees organize by name, nets by fact. Matching is slot-to-slot exact comparison, emitting lists of mismatches, never similarity scores.
- **Negative space / contraindication**: the other half of a rule's or part's identity — where it does not apply. A rule without stated boundaries is not universal but a time bomb; when boundaries are unclear, default to inapplicable (fail-closed).
- **Vertex adjudication**: multi-objective decisions are made not by weighted scoring but by Pareto vertices — one complete feasible plan per user-declared objective, with trade-off lists handed to the user for judgment. Scoring is judging on the user's behalf; the sole legal exception is an explicitly declared user priority.
- **Precondition-effect graph**: the directed graph of declarative step-rules (precondition + effect + verification). Order is not knowledge but a topological ordering derived from dependencies; process turns from rail track into graph.
- **Three-level verification**: admission check (before candidacy), execution check (re-verify preconditions at the moment of action), acceptance check (verify effects after action). The act is sandwiched between two nameable inspections.
- **Topography of failure**: the structured record of tried paths and how each died — which slot was missing, which verification failed, which contraindication intercepted. Innovation is pathfinding on a map marked with dead ends, not on a blank one.
- **Answer debt**: the operational definition of an open problem — a debt the system owes. For physics: missing slots non-empty; for the farm: pending unanswered. Answered residue and user-owed confirmations do not count.
- **Case card**: the cross-session persistence form of an answer debt — original question + bound slots + missing slots (the cause of death) + tried[] dead-edge records, promoted at session end into the pending-review layer.
- **Field verification**: the designated passages/sections of a chapter where all empirical material lives — mechanism sections carry zero cases; cases and figures appear only here, each with its evidence grade. Mask the case names and the mechanism logic must still stand.
- **Discrete distance**: the gap between system and human, or between systems, must be expressed as nameable slot lists, never continuous scores. Scores are fog, lists are maps; search may propose, judgment must name.
- **Layered disambiguation**: strict narrow matching by default; widening is permitted only for a unique candidate, and even then is held as a pending question until user confirmation. Width is earned, never default.
- **Jisi-guangyi (pooling minds for wide benefit)**: the technical definition — pooling minds is not averaging opinions but letting each thinker push at their own extreme angle; the benefit is the union of differences, not their intersection. The book's completeness is measured by fork convergence.
- **Fork convergence**: two independent implementations evolving separately yet converging on isomorphic architecture under equal criteria — the strongest form of evidence that a mechanism is right.
- **Receipt**: the audit voucher of a write operation — object, original value, and hierarchy all made explicit. A receipt claiming a state change that did not happen is a false report, the integrity red line of a rule system.
- **Honest footnote**: the truthful declaration when input is only partially consumed. Fully consumed input forbids gilding; wording must never promise what was not done. Body is the answer, footnote the boundary, signature the identity — three separate layers.
- **Scope**: the lifecycle boundary of state — session-local, long-term, verification scope each with distinct semantics. Scope revocation is immediate; on same-name conflicts the local shadows the long-term, and revocation lifts the shadow.
- **Bootstrapping**: applying the method recursively to itself — the system's first object of study is itself: rule base as dataset, topography of failure as open problems, review gate as peer review.
- **Mutation budget**: the licensed quota of mutation-generated candidate rules, proportional to verification strength — the more trustworthy the filter, the freer the imagination. Hallucination is mutation uncontrolled plus selection pressure absent.
- **Directed mutation**: raising mutation density in the neighborhood of dead edges per the topography of failure — directionality applies only to the proposal distribution, never to the standard of judgment.
- **Notes on the origin of life**: the seat in this book of the lost 2009 paper — mutation, selection, heredity are both the core algorithm of evolution and the complete form of rule intelligence's innovation chain; a verifiable system capable of evolution is a shared candidate definition of intelligence and life.
