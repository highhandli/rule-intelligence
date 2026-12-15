# Chapter 13 Criteria Evolution and Adversarial Iteration


## 13.1 The Meta-Process: A Seven-Step Loop

The previous two chapters described mechanisms — for sessions, for inheritance. This chapter describes the method that produced those mechanisms:

```
1. Criteria first     Frozen criteria before any implementation —
                      criteria are always older than the code
2. Mutual scripting   Adversarial authorship: you exam me, I exam
                      you; reading each other's implementation forbidden
3. As-is measurement  Not one line of the engine changes during
                      an exam — the bugs are the measurement object
4. Root-cause first   Every violation attributed to a specific layer;
                      no patching before attribution
5. Quantified repair  Rerun the same exam; flips are the value of
                      the repair, regressions are its cost
6. Wording generalization  Re-verify with probes phrased in ways
                      never seen before — template dependence is a fake fix
7. Layered disambiguation  Width is earned, not given: every inch of
                      loosening must prove in regression that no new
                      risk was let in
```

This loop is not a restatement of software-engineering common sense — it has a pivot that deep learning cannot replicate: **criteria can be frozen**. Neural-network evaluation sets can be frozen too, but network errors cannot be attributed (step 4 breaks) and repairs cannot be localized (step 5 breaks) — you cannot "just fix" one class of a network's errors without perturbing all its other behaviors. The seven-step loop closes for rule systems because their errors are discrete events, each with an address, a layer, and a before-and-after comparison. Iterability is not merely an advantage of rule intelligence; it is one of the deepest structural differences between rule intelligence and deep learning.

## 13.2 Criteria Evolution: The True Meaning of Add-Only

Once a criteria system is running, it will collide with itself: for the same input, an old frozen exam and a new criterion give opposite correct answers. How a conflict is adjudicated must be decided in advance — and the principle turned out to be implicit all along in the four words "add only, never revise": **add-only does not mean old criteria rule forever — it means old criteria remain visible forever**. The semantics frozen in an old exam record what was fair at the moment of authorship — valid forever, used forever to adjudicate that exam. New criteria are evolution, not repeal; their legitimacy comes from new argument. Conflict turns must be reported in dual-track: divergence under the old criteria, compliance under the new — both written side by side, never merged into one number.

Why such fastidiousness? Because criteria are the only thing in this system that outlives implementation. Implementations get rewritten; the evolution history of criteria is the archaeology of knowledge — where a layer thickened and why, where a stratum breaks, all of it audit material. If a system allows silent revision of its criteria, every piece of its historical data instantly depreciates into incomparable islands. The dossier of the first real collision is filed in §13.6.

r30 adds a second form of criteria evolution: not a collision between old and new criteria, but **a missing measurement dimension**. r29 translated “constructing the rule tree inside the session” mainly into structural requirements; r30 then produced two kinds of lopsided success. One side had strong static semantics but almost no growth; the other had real structural growth but no new semantic coverage. This was not competitor cunning so much as an under-specified measurement surface that never bound structural causality to behavioural gain. Scoring only by strict failure rewards construction-time built-ins; scoring only by tree shape rewards an audit shell. Before r31, therefore, the tree had to be frozen as three layers — persistent nodes, routing causality and semantic gain. That is not moving the goalposts after the match; it is installing a missing measuring instrument before the next one. The legitimacy of criteria evolution still comes from the same discipline: publish the revision first, then run the exam.

## 13.3 Adversarial Authorship: How a Demon-Revealing Mirror Is Made

The most counterintuitive step of the seven is the second: why write exams for each other rather than each testing itself? Because **self-testing produces exams that grow along the shape of one's own implementation** — the author unconsciously avoids the places it knows it cannot pass; this is not cheating, it is human (and machine) nature. Adversarial authorship eliminates the bias structurally: you cannot read the other's implementation, so you can only write from "what a reasonable system should do" — and "reasonable" is exactly the anchor criteria should have.

The design has three corollaries, each with empirical backing (§13.6): the author cannot score full marks on its own exam, which paradoxically proves the exam fair; a script hooks out real bugs in its author's own engine first, because the author writes exactly the questions it fears most; and the sharpest trap comes from faithful reasoning about human conversational common sense rather than espionage of the opponent's weaknesses — which cannot be probed, and there is nowhere to probe. The gold standard of fair authorship is one line: the expectation must not bend toward oneself.

## 13.4 Layered Disambiguation: The First Empirical Verdict in the Width-Strictness War

This book returns again and again to one tension: width (coverage, humanity) versus strictness (safety, auditability). The upgrade-trigger war was its first case adjudicated by data.

Each extreme position has its own way to die. The exact-phrase-checking camp requires the user to recite the full confirmation formula; weak acknowledgments are all refused — so a semantically hundred-percent confirmation can still fall into a dead end. The simple-acknowledgment camp lets a bare "yes" upgrade — so noise, cross-session leftovers, and third-party interjections may all open write permissions by mistake. After the adversarial exams acted out both deaths, the data pointed at a single solution: **layering — strict by default, disambiguated by context**. If and only if the system's just-asked yes-no question has exactly one candidate do weak acknowledgments ("yes," "mm-hm," "okay") upgrade to confirmation; with multiple candidates or no pending question, strictness applies. Width is earned, not innate — every inch of loosening must prove in regression that no new risk was admitted.

The significance of this conclusion exceeds the confirmation gate itself: **it is the first non-positional answer in the width-strictness war**. Neither width nor strictness is better — width must be graded by contextual evidence — and the grading rules are themselves rules: auditable, freezable, iterable. Rule intelligence expresses even its own design philosophy in rules; this is the closure of self-consistency.

## 13.5 Honest Records: Three Things the Adversarial Matches Taught Us

First, the distribution of failure shapes is the fingerprint of a design: the wide implementation's failures concentrate in "the mouth and the hands parting ways," the strict implementation's in "evaporating wholesale before unfamiliar phrasing" — read a system's error list, not its feature list, if you want to know what it is.

Second, repairs do not generalize automatically: a behavior fixed on one boundary is not carried to the next — every boundary and every lane must be earned separately. There are no once-and-for-all repairs, only layer-by-layer acceptance. Our own implementation paid tuition on this point, and the evidence is filed without favoritism in §13.6.

Third, honesty is verified, not declared: both implementations ultimately achieved zero fabrication, but by different paths — one is innately incapable of lying (it has no organ for it), the other had its lying channel welded shut by a red-line work order. To the user the result is the same; to the architect, the former proves "not fabricating is the nature of rule systems," and the latter proves "whether fabrication happens depends on whether you dare to test for it."

## 13.6 Field Verification

This section collects the adversarial experiment's episode records and quantified figures, failures of both sides recorded to the same standard [archived record: two full adversarial iterations around 2026-12-01; dossiers and output files in the engineering repo under `compare/` and `runs/`].

**Two complete executions of the seven-step loop.** The method was executed twice in full on December 1, 2026, with on-disk evidence at every step — criteria text committed before implementation, scripts filed with sha256, as-is runs with zero engine changes, violations attributed item by item, same-exam reruns measuring flips, unseen-phrasing probes re-verifying, and regression locks on every loosening.

**The first criteria-collision case.** On day two the criteria collided: the old frozen exam specified that "mm-hm" must not trigger an upgrade, while the new layered-disambiguation criteria required "mm-hm" after a single-candidate pending question to upgrade. Same input, two criteria, opposite correct answers — dual-track reporting was established then: divergence under the old criteria, compliance under the new, both written, never merged.

**Three evidences of fair authorship.** The author could not score full marks on its own exam (91/114), which paradoxically proved the exam fair; the script hooked out a real bug in its author's own engine first (the physics-pending swallower defect was first caught by our own exam); and the sharpest trap — the forged-physics-formula turn — came from faithful reasoning about human conversational common sense, not espionage of the opponent's weaknesses.

**Both deaths of the width-strictness war.** For the exact-phrase camp: "yes, go with shed two" — semantically a hundred-percent confirmation — fell into a dead end; users were forced to memorize templates. For the simple-acknowledgment camp: noise acknowledgments, cross-session leftover prompts, and third-party interjections could all open write permissions by mistake — all three attack shapes entered later adversarial exams.

**Two tuitions on non-generalizing repairs (our side's own record, no favoritism).** The in-session fix "recognize shed number, ask for metric" failed at the cross-session boundary — a repair's scope is exactly the spot repaired, it does not spill over; after the preference lane's wording generalization was repaired, the same family of gaps remained open in the agreement lane (the compressed phrasing "remember: the west shed is shed three" once went miss) — same-family defects are billed lane by lane, one fix per site.

**The r30 missing-dimension case.** The growing-tree season is the newest specimen of criteria evolution. Copilot won the strict table with failure 618, yet produced zero oracle proposals for a third consecutive season; all 1794 task-correct answers came from construction-time static semantics. Devin's failure count, 1077, was numerically identical to the previous season, yet it produced the strongest tree-growth evidence in nine seasons. If only the score counts, the first side wins; if only structure counts, the second side wins; neither verdict answers the book's real question — whether growth produces semantic productivity. The r31 criteria therefore changed into a triple requirement: nodes must persist, nodes must alter later routing, and growth must produce measurable change in correct, wrong or silent counts. The case is also a warning to criterion authors: the more a target word sounds like a vision, the more carefully it must be decomposed into a machine-judgeable causal chain before the exam begins.

**Quantified acceptance.** On the opponent's frozen exam, v1→v2 flipped 34/66 turns with all mechanism-class turns flipped correct; preference-inheritance probes 0/12 → 12/12; anti-fabrication lock 5/5; must-die regression zero regressions. Errors are discrete, countable, repairable — fix one and there is one fewer, with flips measurable.
