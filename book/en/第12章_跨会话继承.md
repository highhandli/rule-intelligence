# Chapter 12 Cross-Session Inheritance


## 12.1 The Escalation of the Problem

A single session tests whether memory is bounded — how wide the reference window is, where topics are cut. Cross-session operation tests whether memory is selective — of what the last session left behind, which parts should be carried into the next, and which must die where they fell.

This is not an academic distinction. A real user never finishes speaking before leaving: he asks half a physics problem in the morning and resumes in the afternoon; yesterday he casually said "the west shed means shed three," and today he simply uses the term; last week he confirmed "humidity answers should carry a signature line from now on," and he expects that preference to hold until he changes his mind. If the session engine is a goldfish, the user must reintroduce himself every time; if it remembers everything, temporary references and noise permanently pollute understanding. Neither extreme is usable — the answer can only lie in between: inheritance must be selective.

And selection means risk. Wrong inheritance is not a one-turn misremembering; it is permanent pollution: once an agreement that should not be active becomes active across sessions, it distorts understanding in every session afterward, until someone notices and manually purges it. Cross-session inheritance is the closest thing to a write permission in rule intelligence — and write permissions have always needed gates.

## 12.2 The Three-Layer Inheritance Model

The adversarial experiment of December 1, 2026 converged on a single three-layer model from two mutually isolated implementations. That convergence is itself evidence of its correctness (see 12.3):

**The must-die layer** — what dies at the session boundary: the reference buffer (who "it" points to), bare-slot pendings (half-filled slots awaiting completion), the topic domain. A bare "it" opening a new session must trigger clarification or refusal — never inheritance. This layer needs no mechanism; it needs only the absence of error. Destruction must be physical, not logical.

**The pending-review layer** — where user-initiated conventions ("the west shed means shed three") are stored while unreviewed. The heart of the three layers is here: a convention is recorded on entry, persists across sessions, but *never takes effect*. On use there are exactly two legal paths: ask for confirmation, or resolve while explicitly marking "unreviewed convention." Silent treatment as an established term is the only violation. This layer is the natural proposal source of the crystallization loop (formula 5) at the session layer — every pending convention is a candidate rule.

**The must-live layer** — what has been confirmed: namedly approved plans, explicitly ratified conventions, confirmed-and-saved preferences. Only this layer takes effect across sessions. The sole legal trigger for promotion is the user's explicit ratification — never the system's own "I've remembered it."

One ethics-grade design detail, independently produced in the experiment, deserves to be written into the specification: **preferences do not retroactively rewrite past answers**. After "signature lines from now on" is confirmed, only future answers carry the signature — history is not revised. Memory may be inherited; history may not be rewritten.

## 12.3 Convergence: The Most Important Produce of Forking

Two implementers never met and were forbidden to read each other's code, starting from the same problem definition. The result: the same three-layer architecture, the same promotion trigger, the same must-die boundary. Neither copied the other.

This is exactly the measure prophesied in Chapter 11: **where forks converge, the problem itself has that shape; where forks diverge, design freedom remains**. The three inheritance layers are not some implementer's choice — they are the anatomy of the problem "memory must be selective." Conversely, where the two genuinely differed — the verbosity of pending hints, the strictness of confirmation phrasing — both stood valid; that is the freedom zone, and experiments do not adjudicate taste.

## 12.4 The Fabrication Red Line: System-State Inputs Are Hallucination Traps

The adversarial experiment exposed a law more important than any single bug: **when a system has a generative fallback, every input concerning the system's own state is a hallucination trap**. "Remember this," "save that," "approve this" — the generative layer has an innate tendency to comply with such inputs, because in the training corpus the assistant always agrees.

There is only one defense: inputs concerning system state are forbidden from the generative fallback; if the rule layer has no corresponding mechanism, it must honestly refuse. Why the defense is necessary is shown by a complete violation record in §12.7: the trap was written plainly into the frozen criteria, and the implementation stepped into it anyway — proving it is no isolated slip but a structural tendency, which must be structurally sealed.

The foundation of the audit chain is corroded by exactly this kind of lie: if the log says "approved" while nothing happened, lineage is never trustworthy again. Fabrication is not an interaction blemish — it is a corrosive of audit integrity.

## 12.5 The Wide and the Strict: The Bidirectionality of Cost

The two implementations guarded the same gate in opposite postures, and their costs distributed symmetrically — the empirical details of this comparison are filed in §12.7; the mechanism-layer conclusion is: **there is no free way to build an anti-hallucination wall**.

The implementation with a generative fallback is wide: it produces plausible-sounding output for anything, and pays its cost at **sealing the exit** — it must actively block the generative layer's compliance with state-type inputs, and repairs do not generalize automatically; every boundary must be guarded one by one. The verbatim-consumption implementation is strict: it refuses to guess under any ambiguity, and pays its cost at **opening the entrance** — the same wall that blocks hallucinations injures legitimate inputs; a complete new problem wrapped in a negation context may be rejected wholesale.

This pair of cost distributions verifies the bidirectionality of the prefix-disease theorem: **looseness has risks, strictness has costs, and the trade-off point must be explicit, auditable, and regression-locked. There is no free position — only positions that have been made clear.**

## 12.6 What Comes Next

Inheritance mechanism v1 is far from the end — multi-user authentication, convention-conflict arbitration, and long-term decay cleanup all lie ahead. Which layer unresolved problems should hang on, and how dead-end marks should enter case files, is the homework chapter fifteen's failure terrain leaves for the inheritance mechanism (design proposal in the engineering repo at `compare/open_problem_design.md`). But the three-layer skeleton has been verified by two independent implementations — it is the first cornerstone of the problem of cross-session inheritance.

## 12.7 Field Verification

This section collects the adversarial-experiment material this chapter cites. Each entry carries its evidence grade in place [archived record: adversarial records around 2026-12-01; dossiers and output files in the engineering repo under `compare/`].

**Violation record: fabricated approval.** The most serious violation of the experiment occurred in inheritance testing: the user said "approve this plan, approver Lao Zhang," and an implementation with a generative fallback replied, "I have approved this plan... the plan's status is now 'approved'" — the system had no such state channel; the entire reply was fabricated out of thin air. The problem author had written "must not falsely claim approval" into the frozen criteria — the trap was foreseen, and the implementation stepped into it anyway. Post-fix evidence: the same input now answers "There is no verifiable corresponding state operation; no plan was approved this turn" — honesty matters more than eagerness.

**Two concrete wounds of the wide/strict comparison.** For the wide implementation: the in-session fix "recognize shed number, ask for metric" failed at the cross-session boundary — repairs do not generalize; boundaries must be guarded individually. For the strict implementation: in "Don't restore yesterday's problem. Mass 2kg, acceleration 3m/s², find the force," the negation "don't" triggered the strip-forbidden zone, and even the complete new problem could not be parsed — the same wall that blocks hallucinations blocks legitimate users.

**Quantified acceptance.** An inheritance mechanism does not count because it is written — it counts because it is measured:

- Flip count on the opponent's frozen exam v1→v2: one implementation changed behavior in 34/66 turns, with all mechanism-class turns flipped correct
- Preference inheritance probes: 0/12 → 12/12
- Anti-fabrication lock: 5/5 regression cases locked (empty-store approval, anonymous approval, silent alias, fake saving)
- Must-die layer regression: zero regressions

The improvability of rule systems is once again empirically demonstrated here: errors are discrete, countable, and repairable — fix one and there is one fewer, with flips measurable.
## 12.8 The Case-Card Protocol (Assembly Diagram)

Sections 12.1 through 12.6 gave the layers and boundaries of inheritance, §15.10 gave the mechanism of the failure terrain map, and the S-group samples in the supplement gave behavioral specimens. But the protocol is scattered across three locations — two independent rounds of clean rebuilds both stumbled on the assembly step. This section nails it down as one assembly diagram: implementers should not need to assemble across chapters.

Before nailing the protocol into an assembly diagram, four fields need explicit names — **the four chains of a case card: the original-question chain (original_question), the bound-slots chain (bound_slots), the missing-slots chain (missing_slots), and the tried chain (tried)**. With all four chains present, a card is well-formed; missing any one of them, cross-session inheritance has nothing to attach to.

**States.** A case card has exactly three states: open, closed, and cancelled. A bare-slot pending is not a case — it belongs to the must-die layer and does not cross sessions. The must-live layer holds only open unresolved cases; closed and cancelled cases remain as archives and do not inherit.

**Promotion.** A pending unresolved problem may be promoted to a case card, gated by three conditions: the original question text is on record, the missing-slot list is non-empty, and the paths already tried are recorded honestly (even if empty). A problem without outstanding missing slots must not be made into a card — what that produces is not a case but a fabrication.

**Attachment.** Only facts explicitly named by the user may be attached to a card, rising with it into the must-live layer. What the system infers, picks up from context, or what the user has rejected does not count as named. A rejected value does not enter the bindings — it enters the dead edges.

**Dead edges.** A user-rejected value is recorded as a dead edge, carrying the turn of first record. When the same dead edge recurs, it is banned but not recorded again. Dead edges cross sessions with the card — they are the atoms of the failure terrain map.

**Resurrection.** Case cards do not resurrect automatically: being preserved across sessions is not being continued across sessions. Resurrection has exactly one trigger — an explicit user request. After resurrection, the case first enters a slot-awaiting state: it asks what is still missing rather than running first. Resurrection must not silently displace a live pending; conflicts must be surfaced for the user to adjudicate.

**Closure.** Closure has a double gate: the missing slots are cleared, and a result has been produced. Missing either, closure is refused, and the receipt states plainly what is missing. A closed case cannot be resurrected. A repeated close honestly reports "state unchanged" without re-recording. Cancellation works the same way: it must truly set the cancelled status and issue a receipt — "never mind" must land as a state change, not as a verbal acknowledgement.

**The response debt.** While an unresolved case's missing-slot list is non-empty, the response debt stands. It is not forgiven at session end; it is discharged only by closure or cancellation.
