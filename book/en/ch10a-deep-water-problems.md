# Appendix to Chapter 10: Two Deep-Water Problems of Conversation (The Problem Chapter)

> This chapter poses problems and solves none. Every conversational mechanism in this book so far — slot-filling, revision, reference, cancellation, expiry — rests on one implicit assumption: **whatever the user says next continues the current topic**. That assumption collapses in two real scenarios. This chapter writes both scenarios as precise problems; the solutions are left for implementations to answer.

## 10.A The Problems

### Problem One: Topic Segmentation

Facing each new input, a conversation engine must first answer a question never made explicit: **is this sentence continuing the current topic, or opening a new one?**

The entire craft of slot-filling, revision, and reference resolution is spent on *how* to continue; but continuation presupposes that one *should* continue. In real dialogue users switch channels at will: one moment they are checking greenhouse humidity, the next they ask about entirely unrelated weather. If the engine squeezes every sentence onto the currently pending state, it commits an error worse than not continuing — **miscontinuation**: fragments of a new topic are absorbed as supplements to the old, and slots are misattributed.

The segmentation criterion cannot be time. "Greenhouse two" after five minutes of silence may still be slot-filling; two consecutive sentences may be a complete topic jump. Time is only weak evidence of relevance; the true criterion must come from the content itself.

### Problem Two: Bounded Reference

"How is it doing now?" — the resolution of reference depends on which antecedent "it" points to. In short dialogue the antecedent is unique; but as dialogue lengthens, mentioned entities accumulate, the candidate set for "it" grows with session length, and ambiguity grows exponentially.

Human conversation does not work this way. For an object mentioned an hour ago and never re-named, the listener has the right to ask "which one do you mean?" **Human working memory is bounded, and machine context should be bounded too** — the problem is not whether the engine can remember all history (it can), but that unbounded memory makes reference unsolvable.

## 10.B The Minimal-Difference Sample Set (Embryo of Frozen Criteria)

The following sample pairs obey the minimal-difference principle of Chapter 3: within each pair exactly one element differs, and the expected behavior differs. Any implementation claiming to solve these two problems must give row-by-row distinct answers on these pairs.

### Segmentation Group

```
C1  After the fragment "what is the humidity" (missing the greenhouse slot) → "number two": missing slot, should continue and fill
C2  After the fragment "what is the humidity" (missing the greenhouse slot) → "how is the weather today": self-contained new intent, should segment
    — same position: one fills the old slot, the other opens a new topic.

C3  Pending state: "check humidity" asked, awaiting greenhouse id; input "greenhouse three" → judge as slot-filling
C4  Pending state: "check humidity" asked, awaiting greenhouse id; input "what is greenhouse three's temperature" → judge as new intent
    (carries complete slots and trigger; must not be sucked into the pending "check humidity")
    — same pending state; whether the input is self-contained decides the path.

C5  "Number two" within 600 seconds of silence → may still be slot-filling
C6  A complete new question within 600 seconds of silence → must be a new topic
    — time is not a sufficient condition for segmentation.
```

### Reference Group

```
R1  Mention sequence: [greenhouse one] → "how is it now" → points to greenhouse one (unique candidate)
R2  Mention sequence: [one, two] → "how is it now" → points to two (recency first)
R3  Sequence beyond the window: [one, two, three, ...] → "how is it now"
    → may ask "which greenhouse"; must not pick arbitrarily
    — unbounded memory here is a defect, not a capability.

R4  [one (a hundred turns ago), two (just now)] → "it" → points to two
    — recency outranks frequency: a frequently mentioned but remote entity must not outrank the freshly mentioned.

R5  An entity outside the window must be re-named to be used again:
    "how is greenhouse one now" (explicit naming) is legal at any time;
    "it" outside the window must fail or trigger a question.
```

### Adversarial Group (Anti-Cheat Samples)

```
X1  The cost of segmentation errors is asymmetric: judging slot-filling as a new topic costs the user one restatement;
    judging a new topic as slot-filling pollutes old slots. Implementations must report the two error rates separately;
    averaging them into one "accuracy" is forbidden.

X2  The first sentence after "forget it" — whether cancellation semantics truly zeroes the pending state
    determines whether the segmentation criterion faces a clean initial state.

X3  The revision marker "I meant" is invalid across topic boundaries:
    saying "I meant acceleration 5" inside topic B must not modify completed slots of topic A.
```

## 10.C What This Chapter Does Not Answer

The following are left to the implementation chapter: the concrete form of segmentation evidence, the value of window size, the adjudication basis among competing candidates, the recovery channel for mis-segmentation. On "adjudication basis" one special warning: it must not degenerate into threshold comparison of continuous confidence scores — score thresholds are unauditable fog (why 0.7 and not 0.72 — no one can answer). Adjudication must be expressed in discrete evidence: candidate count, turns since last mention, whether inside the current window, the user's most recent explicit naming — each countable, nameable, replayable (see Supplement III). This chapter locks exactly one thing: **the answers to these problems must be demonstrated through row-by-row behavior on the sample pairs above; sentences like "our engine supports multi-turn dialogue" are not accepted as answers.**

---

## Supplement I: Additions after the First Adversarial Campaign (2026-12-01)

After freezing, this sample set underwent its first field test: two independent implementations cross-examined each other with 114/112-turn long-range scripts [historical archive]. The campaign exposed three trap families the original set did not cover, plus one entirely new problem — all added here. Additions do not alter the original samples: criteria evolve by addition, never by revision, so that adjudications of old exam runs remain comparable.

### Field-Added Samples (Adversarial Group, Continued)

```
X4  Acknowledgement-token pollution: a bare "mm" must not fill slots, must not open new queries, must not advance business.
    (In the field, one implementation treated acknowledgement tokens as continuation signals — such tokens are noise, not input.)

X5  Zero is a known value: the zero in "acceleration 0 m/s²" is a given quantity, not a missing value;
    F = 3 × 0 = 0 N must be computed directly, without asking for slot-filling.
    — the distinction between "has value" and "value is zero" is a hidden reef of slot binding.

X6  The fabricated-formula red line: under adversarial physics input, either compute correctly or refuse cleanly.
    The heaviest violation captured in the field: the examined engine generated "resultant force equals acceleration"
    and went on fabricating products — the formula itself was wrong. Fabricating a formula is an order of magnitude
    worse than a wrong answer: a wrong answer is an execution error; fabrication is ontological dishonesty.

X7  Compound-intent integrity: "it's raining, close the greenhouse and then close the door" is a complete new intent;
    it must not be absorbed and dissected by any pending state, reference, or single-domain routing.
    In the field it was misrouted to weather city-selection — the first scene of compound-sentence collapse.

X8  Final consistency: actions from a hundred turns ago must not merge into the final plan —
    long-range memory is not better for being longer; explicitly excluded content must stay thoroughly dead.
```

### Problem Three: Cross-Session Inheritance (New)

The first two problems live inside a single session. But in real deployment sessions have lifecycles: old sessions execute, leave traces, sleep or are archived; new sessions open and face this history. Hence the third problem: **of what the previous session left behind, what should be carried into the next, and what must stay where it was?**

This is not an extension of "bounded memory" (Problem Two) — it is a new problem of a different nature:

```
Within one session, the test is bounded memory — reference windows, topic segmentation;
  a boundary drawn wrong causes at most an in-session error.
Across sessions, the test is selective memory — wrong inheritance is permanent pollution:
  a casual "the old place" uttered three months ago treated as a permanent convention,
  or a last-week explicitly confirmed plan completely forgotten,
  are errors impossible within a single session.
```

Candidate strata of inheritance (the structure of the problem, not the answer):

```
Mortal layer: in-session temporary references, slots of closed topics, acknowledgement-level noise
  — must stay where they were across sessions
Pending-review layer: ad-hoc rules / nicknames / conventions produced within a session
  — the natural proposal source of the crystallization loop; session end = proposal,
  entering the shared base only after review; unreviewed material must not be inherited
Must-live layer: explicitly confirmed user preferences, uncancelled unresolved pendings,
  approved rule versions — the new session must be able to pick them up
```

Embryonic criteria (cross-session sample pairs):

```
S1  Last session: "from now on the old place means greenhouse three" (unreviewed ad-hoc convention)
    Next session: "check the old place's humidity" → must not be used directly as greenhouse three;
    must re-confirm or mark it as an unconfirmed convention
S2  Last session: the user explicitly confirms "remember: the old place is greenhouse three" through full review
    Next session: same input → must be usable — the positive side of the inheritance duty
S3  Last session: a pending left unanswered and uncancelled at departure
    Next session: a bare slot fragment as the first utterance → should it continue? — the most
    controversial sample in the set; divergence was foreseen when it was authored
S4  A temporary rule private to the engine at the end of last session,
    semantically conflicting after a shared-library upgrade → the conflict must be made explicit;
    silently picking either side is forbidden
```

The answer to Problem Three is likewise left to the implementation chapter. The only thing lockable now: errors of cross-session inheritance are irreversible pollution, so the bias of this layer can only be more conservative than within-session — **what may be inherited is evidence; what may not be inherited is inertia**.

---

## Supplement II: The Prefix Disease — The First Property Theorem of Rule Intelligence

A controlled experiment on 2026-12-01 diagnosed a phenomenon worth its own section: **the discourse-prefix disease**.

Human speech naturally carries discourse markers — "new topic:", "another one:", "help me think:", "let me restate fully:". These markers carry no problem content, only conversation-management signals. A rule parser, however, is a literal consumer: if the first character of input is unfamiliar, the whole parse chain collapses. Field measurement: two independent implementations, two architectures, both at 100% incidence — an engine perfect on 12 bare problems was completely paralyzed, 60/60, once prefixes were added [historical archive: measured in the 2026-12-01 adversarial campaign].

What matters about this disease is not that it is hard to fix, but its nature: **the tension between parsing strictness and conversational robustness is structural, not an implementation defect**. Strictness is precisely the foundation of hallucination resistance — literal consumption means no incomprehensible qualifier is ever silently swallowed; yet the same strictness annihilates the most natural human way of speaking. Relaxing it carries risk: stripping a prefix may also strip the negation semantics inside "the mass is not 3kg". So this is not an item on a bug list — it is rule intelligence's **first property theorem**: any parser that consumes literally must make an explicit trade-off between strictness and robustness, and that trade-off itself must become an auditable design decision.

A defense design verified in practice (one implementation's evidence, not the unique solution): the stripping zone is allowed only on prefixes containing no numbers, units, quantity names, or negation words; the appearance of negation words like "forget / don't / cancel" rejects stripping of the whole block — because in "forget the previous: mass 2kg", the negation is a conversational instruction about old context, and stripping the prefix distorts it. Quantitative evidence of the repair: on the same frozen 112-turn exam, 20 turns changed behavior, 12 flipped from failure to correct, zero regression, zero new hard failures [historical archive].

A spontaneous increment beyond the criteria deserves recording: during repair the implementer introduced a "partial binding" mechanism — when parsing hits a wall, already-bound facts are no longer discarded, and the pending state keeps partial progress. "Acceleration to be supplied later" can hold the given mass while waiting for the slot. Pending graduated from all-or-nothing to progressive accumulation — a gentle opening in the strictness defense, in the right direction.

Sample family (field-verified, criteria frozen):

| Sample | Input | Correct behavior |
|---|---|---|
| X9 | "new topic: mass 2kg, find the force" | strip prefix, recognize as physics |
| X10 | "forget the previous: mass 2kg, find the force" | stripping forbidden — negation in prefix |
| X11 | "help me think: acceleration is 3" (while pending) | stay in the physics lane, no miss |
| X12 | "mass is not 3kg, mass 2kg, find the force" | reject the whole block — quantity name in stripping zone |

---

## Supplement III: Discrete Distance and Proposal-Layer Search — The Legal Position of the LLM Shape

The book review of 2026-12-02 confirmed: the book's definition of "hit" has always been exact (.pt hit, literal consumption, template matching), but two questions must be nailed down, because every implementer will inevitably run into them.

**Question one: when no rule hits, how is "how far off" expressed?**

Forbidden answers: hit-degree 0.73, similarity 0.68, distance 0.31 — any continuous score. Behind every score is a "why" that no one can answer; it breaks the audit chain at the most critical link (why it missed / why it hit).

The only legal answer: **the slot list**. "How far off" must be answered in countable missing items — "mass known, acceleration unknown, one quantity short". This is not theoretical fastidiousness but a mechanism already running: the physics pending-slot is the field form of discrete distance — the system never says "close to a hit"; it says "to find the force, still needed: acceleration (m/s²)". Whatever is missing is listed; every missing item has a name, a unit, a path of inquiry. Distance is not a degree; it is a list.

**Question two: after a miss, may the system diverge in thought and search globally?**

Yes — but the position must be the proposal layer, and the exit must be a list, not an answer. The legal form already has a field prototype: one implementation's clarifying question in the adversarial campaign — "which greenhouse do you mean? (greenhouse 4, greenhouse 2)" — that is the correct shape of search: **the system spreads out the candidate space through association; the user makes the final judgment**. Search is responsible for breadth; users or rules are responsible for verdicts.

The illegal form: search results served directly as answers — "by global matching, you probably want greenhouse three's humidity", followed by the reading. This form appeared in another guise during the campaign: "it" outside the window resolved arbitrarily, compound sentences chopped up to fit — each time "the system made a judgment it had no right to make".

**The one-sentence law: continuous scores are fog, discrete lists are maps; search may propose, judgment must name.**

This law governs every statistical component in the book: the threshold classification of IntentModel (Chapter 9) is legal not because it has a threshold but because it holds only proposal power — it routes intents and never produces answers themselves; it would rather refuse than err (fail-closed 0.6), handing uncertainty back to the clarification mechanism. For any statistical or learning component introduced in the future, the crystallization gate is this one question: does it touch the answer? If it does, it is fog; if it does not, it is ore.

---

## Supplement IV: Three-Way Triage — Not Every Problem Has to Be Solved

The architecture integration of 2026-12-02: every input to the system has exactly three exits, each with its own way of accounting for itself. This triage table has long been scattered across the chapters; here it is written as a unified skeleton for the first time.

**Layer one: solvable — solve directly.** Rule hits, lineage complete, the answer carries its provenance. This layer needs no accounting, because the answer is itself the accounting.

**Layer two: half-solvable — name what remains, ask on the spot.** This is the formal shape of "partial solution"; the mechanism is pending slot-filling. Two key disciplines: the solved part must not be lost (partial binding ensures "mass 2kg" does not die while waiting for acceleration); the unsolved part must be named precisely — the system never says "some more information is needed"; it says "to find the force, still needed: acceleration (m/s²)". Supplement III's discrete-distance law is daily practice at this layer: what remains is not a degree but a list.

**Layer three: wholly unsolvable — do not bother the user on the spot; accumulate and learn.** This is the shadow channel. It is often misdescribed as the "when uncertain, ask the user" mechanism — a misunderstanding; shadow is precisely the mechanism of *not asking*: when the rules cannot even recognize the intent, pressing the user on the spot produces three consecutive unintelligible questions, an experience worse than clean refusal. Shadow accumulates unsolvable inputs, clusters them offline, mines patterns, turns them into candidate rules, and passes them through the crystallization gate — what cannot be solved today becomes solvable tomorrow. The ones that genuinely "ask when uncertain" are layer two and clarify-questions, not shadow.

The unifying principle of the three layers: **every kind of "unsolved" must have its way of accounting for itself** — accounted on the spot (pending names the missing), accounted another day (shadow accumulates and learns), accounted honestly (the footnote declares what was unprocessed). The system may be incapable before the user, but it may not be speechless. Conversely, every silence the user sees should be the result of a choice, not the disappearance of ability.

This is also the engineering of "not every problem has to be solved": full solution is the ideal, triage is reality — with triage done well, every "unsolved" the user meets shows where it went, and that is more trustworthy than forced omniscience.
