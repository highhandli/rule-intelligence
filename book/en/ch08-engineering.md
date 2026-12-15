# Chapter 8 Engineering: Fail-Closed, Cost, and Discipline


## 8.1 Two Attitudes Toward Error

Engineering, in the end, is an attitude toward error. Deep learning and my system fork at this root.

Deep learning's attitude is **statistical**: push the error rate low enough and call it a win — as for when and on what the remaining few percent will strike, unknown and unknowable. Fine for recommendation — a wrong video, the user swipes away. But in medicine, finance, industrial control, "not knowing when it errs" is a synonym for "it errs."

Mine is **layered** — the most important engineering concept in this book, worth a full section:

```
Proposal layer:   error is allowed — LLM associations, shadow mining,
                  statistical guesses; they can afford to err,
                  because not a word reaches the user directly
Commitment layer: zero error — once a rule crystallizes into the base
                  it is a promise; when it cannot answer, it fails closed,
                  never may it fabricate
```

Hallucination is terminal in deep learning because there is no layering — the associating layer and the output layer are the same network. Here, hallucination is even a useful thing: **it is raw material for the proposal layer** — the LLM's nonsense is merely a candidate until it passes the crystallization gate. Error itself is not frightening; what is frightening is an error with no floor assigned to it.

But one easily confused distinction must be nailed down, or this section becomes the very marketing it criticizes: **"review cannot be bypassed" is a mechanical fact; "reviewed content cannot be wrong" is not.** These are entirely different things, and they deserve to be unfolded layer by layer.

First, what "cannot be bypassed" actually is. It is a **structural claim**: in this system, no pathway exists from the proposal layer to the commitment layer that skips the crystallization gate. This is not the discipline of "nobody usually bypasses" — it is the architecture of "there is no such pathway," just as a valve losing power is physically closed, not "the operator remembered to close it." Its strength comes from a negative property: to prove it, you do not need to count successful cases — you only need to confirm that no bypass exists.

Second, what "reviewed content cannot be wrong" would be. It is an **epistemic claim**: what passes the gate is true. Layering cannot underwrite this — a reviewer is human, and a human can absolutely approve a factually wrong rule; the system can then stably emit the same wrong answer every time, and determinism lets it be wrong with full confidence. Conflating the two claims smuggles "procedural justice" in as "substantive justice" — every bad ledger in history that argued "our process was complete, therefore our conclusion is trustworthy" is buried in that smuggling.

So what does layering actually guarantee? Three things, all procedural: **the gate is mandatory** (no bypass), **the gate leaves traces** (who drafted, who approved, when, on what grounds — all in the lineage), and **errors are traceable** (the gate and the person can both be named). What it does not guarantee is equally listed: **that the person inside the gate judges rightly**. Hence the correct claim: **this system turns error from "untraceable statistical noise" into "traceable organizational accident"** — accidents will still happen, but every one of them can be filed as a case: a dossier, a responsible party, a dedicated revocation channel. This is not a weakening of the argument but its load-bearing precondition: **it is because humans misjudge that replay and revocation paths must be kept open** — if the gate could guarantee correctness, the entire error-correction loop of §8.3 would be redundant. This distinction is therefore no footnote; it is a load-bearing wall: the full value of a layered system lies not in "it never errs" but in "it can afford to err, every error can be traced, and what is traced can be fixed."

One more cut in the reverse direction: **the gate does not guarantee correctness, but without a gate you cannot even ask "where did it go wrong."** Deep learning lacks even the chance to conflate the two claims — it has no gate; error and correctness are homogeneously distributed in the same weight mass, and "which review put this answer in" is a question that cannot be asked. Layering splits that fog into two things that can be handled separately: the procedural question of admission, and the epistemic question of truth — the former answered by mechanism, the latter by evidence. Once each is in its place, every engineering step has a nameable object.

## 8.2 Fail-Closed: Only a System That Shuts Up May Speak

Industrial control has an old principle: fail-closed — when a system fails, it must come to rest in the safest state. A valve losing power must close, not swing open. I carried this principle from hardware into the semantic layer: **if you cannot answer, say you cannot**.

This is not a posture of surrender; it is the infrastructure of trust. When is a system dangerous? Not when it speaks wrongly — when it speaks wrongly and you cannot tell. When it cannot answer, it says "unhandled" instead of composing something plausible.

A companion discipline must also be erected at the mechanism layer: the claim "every answer carries lineage" breaks down unevenly by entry point — the strength of evidence actually producible differs per entry. The discipline requires that **evidence strength be honestly labeled per entry point**; evidence not presented does not mean evidence does not exist, still less that the answer is correct — and no user reporting errors does not mean there are none; it may simply mean nobody checked. The per-entry evidence table as it stands is in §8.7.

The comparison reveals what this discipline costs and buys: the LLM's training objective contains no option of silence — it is optimized to always produce output. A system that always has something to say is forever unusable in serious settings. Fail-closed sounds like a limitation; it is actually an admission ticket: **first learn to shut up, then earn the right to speak**.

## 8.3 The Crystallization Gate: A Sterile Operating Theater for Learning

Formula 5 is the lifeline, but a lifeline must have a lock. That lock is the crystallization gate — mandatory review before knowledge enters the base. In dsl_llm it is a concrete pipeline: rules may come from three sources (hand-written, catalog templates, LLM drafts), but all roads converge — everything enters the pending queue, gets replayed for verification, and only a **named approval** commits it to the base, the lineage recording who approved, when, on what grounds.

Why named? Because the power to revoke must find its owner. To be precise: "named" here means a **named human reviewer** — organizational accountability, not a cryptographic signature. This is not bureaucracy but the physical form of discipline: when a neural network learns wrongly there is no one to hold accountable — responsibility is diffused across hundreds of billions of weights; here every rule has an origin, a handler, evidence — **err and you can replay, replay and you can locate, locate and you can revoke, revoke and you can hold accountable**.

Only after walking this mechanism's full loop does layering's true value become visible: **it cannot guarantee freedom from error — it guarantees that error is affordable**: it can be discovered, located to a person and a version, revoked alone without shaking the edifice. Compare the neural network: the same error hides in intentional weights, there is no "that rule" to revoke, and the only remedy is another round of retraining fees and a prayer. And the hardest sentence must also be said: **the loop depends on someone noticing — a reported error is the starting point of accountability, and an unreported error will quietly go on being wrong**. That is why replay spot-checks and shadow monitoring cannot be omitted: auditing cannot rely on the kindness of users.

The loop's last link returns to learning — **error is not deleted; it is composted**. A full walkthrough of "an approved-but-wrong answer" is filed in §8.7.

Won't human review be slow? A bottleneck? My view is the opposite: **slowness of review is a feature, not a defect**. Deep learning's "speed" is paid for with full retraining and catastrophic forgetting; here what is slow is each admission, but each admission is a permanent increment that disturbs nothing else. Speed must be totaled: a system retrained twelve times a year, versus a system crystallizing three rules a day but never forgetting — which knows more after three years?

## 8.4 The Cost Structure: Where the Money Is Actually Saved

Chapter seven counted the hardware; here is the full ledger. The rule route's savings distribute across four places, in descending order:

```
① Inference cost: microsecond-scale matching vs GPU forward pass —
   3–4 orders of magnitude (architectural estimate, not a measured ranking)
② Update cost: adding rules = a second-scale increment vs retraining =
   a full retrain on the order of tens of thousands of yuan —
   the true daily expense of a knowledge system
③ Audit cost: lineage built-in vs after-the-fact interpretability research —
   in serious settings this bill outweighs the GPUs
④ Labor cost: rules can be outsourced to domain experts (no ML engineers
   needed) — organizational cost, hardest to count, often largest
```

[Evidence label: all four rows are architectural estimates and experience-based estimates awaiting real deployment data — item ①'s single-match latency in particular has no on-machine timing on file.]

Item ④ is perpetually omitted. Half the expense of deep-learning projects lies in the scarcity of ML engineers. In a rule system, the people writing rules are those who know the business — warehouse keepers write warehouse rules, physics teachers write physics rules. ML engineers need only maintain the engine itself, and the engine barely changes once written. **Returning knowledge work from scarce professions back to domain experts may be this system's deepest cost advantage** — and it is the very thing expert systems failed to do back then, the difference being: back then experts had to "translate" their knowledge for programmers; now experts write directly.

## 8.5 Traps and Disciplines

Finally the unromantic part — the pits stepped in along the way, each mapped to a discipline:

**The rule-explosion trap**. Beyond a certain count, no one governs the rules — this is how expert systems died in the 1980s. The answer is chapter six: the ownership tree plus the calling graph, the index grown on the body itself, learning as structural surgery.

**The primitive-corruption trap**. Once script primitives may be freely generated, the back door stands open — LLM-generated scripts could invoke anything, and fail-closed becomes decoration. Hence primitives are registered, and formula 5's generation range is confined to registered primitives and templates. The boundary of freedom is the boundary of safety.

**The circular-reference trap**. Rules calling each other can form cycles — a feature, as chapter six said — but without redirection counting it is a death loop. Graphs can exist because traversal keeps accounts.

**The determinism complacency trap**. Tests all green, demo flawless, and one assumes the system reliable — wrong. A deterministic system's reliability lies not in "tested behavior" but in **structural impossibility**: hallucination is impossible because no mechanism generates free text; forgetting is impossible because there is no global update. The last discipline: **never mistake luck for structure — for anything reliable, state why it is structurally reliable**.

## 8.6 An Honest Boundary

This chapter has been all strengths and disciplines, so by my own rule the boundary must be drawn, or it is marketing.

The rule system's mortal point is **knowledge acquisition** — the rock on which expert systems died. My answer (shadow + crystallization gate + edge observation ring) is currently a design, not a verified fact: the loop runs its controlled version in dsl_llm, but whether learning speed can chase the long tail of language — **there is no answer to that today, only a direction**. Second: disambiguation, context-sensitivity, humor and metaphor — the most human parts of language; what rules can do here today is shallow, and the LLM proposal layer will not be removable in the visible future. My judgment is that the territory will be taken over inch by inch — but how many years "inch by inch" means, I do not know. Honesty is worth more than optimism — the interest on every argument in this book must be paid out of the uncertainty of these two boundaries.

## 8.7 Field Verification

This section collects every case, figure, and walkthrough this chapter depends on. Each entry carries its evidence grade in place.

**Case one: the loop after an approved-but-wrong answer.** Walk the crystallization gate through its most unfavorable case: **a user-approved but factually wrong answer**. Suppose shadow mining produced the candidate rule "water boils at 90 degrees" (sourced from an LLM drafting slip), and reviewer Lao Wang, bleary-eyed that day, approved it. The rule enters the base, and from then on every user asking about the boiling point gets the same stable wrong answer — note that **the system's stability is an accomplice here: it is wrong in exactly the same way every time, wrong with full confidence**. The loop's five steps:

```
① Discovery:  a user reports "the boiling point is wrong"
              (or a replay spot-check catches it)
② Location:   lineage leads to the rule id, version fingerprint,
              admission record — who drafted it (an LLM proposal),
              who approved it (Lao Wang), on which day
③ Revocation: that one version is taken down; no other rule
              is touched — local insertion's inverse: local revocation
④ Replay:     the same input "what is water's boiling point" is replayed,
              confirming the system returns to fail-closed "I don't know"
              — a safe state ten thousand times better than a wrong answer
⑤ Archiving:  the incident goes on file; the input enters shadow as
              learning material; the correct rule "100 °C (at standard
              atmospheric pressure)" re-enters through the normal gate
```

**Evidence table: what each entry point can actually produce** (as implemented in dsl_llm today):

| Entry | Nature of the answer | Evidence actually producible |
|---|---|---|
| Relation solver (physics) | Numeric computation result | Slot bindings with original-text positions, dependency chains of derived values, the four states |
| Rule match (.pt hit) | Templated answer/action | The id of the rule that fired, the rule-pack version fingerprint |
| Approved read-only plan | Reviewed operational plan | The approval record (who, when, on what grounds) |
| Ordinary chat (LLM fallback) | Generated text | **Almost no evidence** — only the fact "this answer did not pass the crystallization gate; it is proposal-layer output" |

The last row is why this table exists: an answer from the ordinary-chat entry is essentially an LLM generation — it has *no* lineage to show. What can be produced is not "why it is right" but the fact that it never passed the commitment layer. Merging all four entries into one sentence — "every answer carries lineage" — hides the weakest behind the strongest.

**Measured figure: the blind probes.** Thirteen blind probes, zero wrong answers — not because the system is clever, but because it is **forbidden to be clever**: without grounds, not a word may be spoken. Denominator and source: those 13 were out-of-dev-set physics phrasings on that one occasion [archived record: worklog §8.9]; the same worklog records 7 probes the system failed to recognize at all — zero wrong answers does not mean all answers correct; do not merge with `data/evaluation/pairs-v1.jsonl`.

**Cost figures re-checked.** Of §8.4's four savings, ①'s "3–4 orders of magnitude" is an architectural estimate, not a measured ranking [evidence label as above]; ②③④ are experience-based estimates. Per review criteria the original figures are kept and their evidence grade restated — readers should read them as directional estimates, not a leaderboard.
