# Chapter 9 The Learning Loop: From Observation to Evolution


## 9.1 The Final Chapter Tackles the Hardest Thing

Eight chapters in, the hard things have all been said: architecture, neurons, the delegation tree, hardware, engineering. But all of them together are not as hard as this chapter's subject — **learning**. Expert systems died of knowledge acquisition; that was the Waterloo of the entire symbolic route. My system either steps over that corpse or becomes the next one.

First, state the problem precisely. The difficulty of knowledge acquisition is not generation — generating rules is easy; an LLM can draft ten thousand a day. The difficulty is the meshing of three things: **where the raw material comes from, how quality is guaranteed, where admission puts it**. For these three, my answers are three mechanisms that already exist, and together they form the learning loop: material from observation (shadow channel + edge observation ring), quality from the crystallization gate, position from the delegation tree (failure point is insertion point). This chapter weaves the three into one picture.

## 9.2 Raw Material: The System Accumulates While No One Watches

The first material line already runs in dsl_llm: the shadow channel. Whenever a user says something the system fails to understand, the sentence goes not to the trash but into the shadow log — accumulating unattended, mined for patterns, patterns becoming candidate rules. What it learns are **samples of language**: how users actually speak.

The second line is the edge observation ring — an unfinished vision from the 2024 MCU work, now fitted with its last link. MCUs collect environmental data unattended — temperature, current, device states — computing only O(1)-memory incremental statistics locally: counts, means, sliding windows, extremes. Aggregates report to the center on schedule; the center turns regularities into candidate rules, passes them through the crystallization gate, commits them, and distributes rule packs back to the edge for execution. This line learns not language but **experience of the physical world**: what the environment actually did.

```
Shadow channel:        learns "what people said that went
                       unheard" — language samples
Edge observation ring: learns "what the environment actually
                       did" — numerical experience
                       The same idea — accumulate raw material
                       unattended — one facing language,
                       one facing the world
```

Note the common structure of both lines: **the collection end is cheap, passive, around-the-clock**. Here is the parting from deep learning's data engineering — whose data is expensive, human-labeled, one-shot. My raw material is the exhaust gas of system operation, at roughly zero cost. The economics of learning is first of all a waste-recycling problem.

But cheap material is not trustworthy material, and one trap must be spelled out: **frequency can trigger a proposal; it cannot prove anything**. A cluster of highly similar "unhandled" samples accumulated in the log **is only enough to trigger one proposal**: "an intent may exist here; a candidate rule is worth drafting." What it cannot prove are exactly the two vital points. First, it does not prove **what the correct response is** — not one sample carries an answer; high frequency means many people ask, not how to answer. Second, it does not prove **the whole cluster is learned** — after one rule crystallizes, neighboring variants may still go unrecognized; coverage of similar samples must be verified one by one, never extrapolated from a few samples into "this whole class is solved." Frequency is the signpost of the vein, not the ore itself — whether to dig, and whether what comes up is ore, is entirely the crystallization gate's business. A three-sample instance of this shape is filed in §9.5.

## 9.3 Quality Control: The Gate as Sterile Operating Theater

Chapter eight covered the gate's mechanism; here is its position in the loop. Candidate rules come from three sources: hand-writing, catalog templates, LLM drafts. All roads converge — everything enters pending, is replayed, receives named approval, lineage registration, admission. The gate does not block knowledge; it blocks **mutations**: an LLM-drafted rule may be brilliant or toxic, a statistically induced regularity may be truth or coincidence, even a hand-written one may introduce a circular reference. The gate treats all equally — **no regard for pedigree, only for evidence**. This is the layered error view carried through: the proposal layer may bloom a hundred flowers; the commitment layer admits only what survives replay.

This gate is not a deduction's ornament; it has an origin, and the origin is fear. The "nearly ten-year stop" mentioned in the preface — this is what I stopped for.

After finishing the second paper, I pushed the line of thought one step further and derived something that chilled my back: **self-healing**. The logical chain was terrifyingly simple — the system fails closed, which means knowledge is missing; missing knowledge, so search the web; found, so fill it in; filled in, so the rule base grows by itself. No human anywhere in the loop. At the time this struck me as entirely feasible technically — and it was precisely the *feasibility* that frightened me: for a system that forages by itself, digests by itself, and grows by itself, what could the words good and bad even mean? It finds its own food, grades its own homework, acts as its own referee — **progress and degradation are indistinguishable from inside such a system**. More frightening still is the speed of error: with humans in the loop, error is additive; inside a self-healing loop, error is multiplicative — one wrong rule contaminates the queries it generates, the data it selects, the new rules born from it as raw material; the error compounds.

I had no answer. So I put the papers in a drawer, and stopped for nearly ten years.

Nor is that chill a retrospective embellishment — the original paper itself bears its trace, one layer deeper than self-healing. In the second paper, discussing layer ⑥'s "instinct information," I wrote (quoted verbatim):

> A program giving another program (or, like humans, "giving birth to" another program) is precisely this dataset. This dataset can even direct the creation of layers ③, ④, ⑤, ⑧. Since this dataset, like human genetic information, touches the essence of a program (a person), one may ask: what is a program's existence? What is the meaning of its existence? Why does it exist? (What is a human? Why does a human exist? What is the meaning of a human's existence? And what of life itself?) I nearly went mad over this. My research into this original dataset ends here; I hope someone who can bear the mental pressure will continue it.

Note the layering of this passage. At the engineering level, the "original dataset" is the deepest form of the self-healing loop — not merely filling knowledge, but the program replicating and replacing even itself (elsewhere the original states: once the dataset's upgraded version is created, the original may be deleted — "this too can be called evolution"); and pushing that chain to the bottom collides not with an engineering question but an ontological one — once "why does a program exist" is asked, "why does a human exist" cannot be dodged, and the latter has no engineering answer. The chill of self-healing and the vertigo of "nearly went mad" share one source; they differ only in altitude — one at the engineering layer, one at the existential layer.

Nor did the paper's "my research ends here" actually end it — what happened next changed the shape of the word "stop." Two years later I became that "person who could bear the mental pressure": in 2009, following the question "and what of life," I wrote a third paper, *The Origin of Life*. **That paper is lost today**; what follows relies entirely on memory, an evidence grade different from the two verifiable originals — readers should weigh it accordingly.

Its content was not biochemistry; it still revolved around mind. The rough thesis: life is composed of inorganic matter; in Earth's early days, inorganic molecules of great molecular weight and great variety existed in water, colliding constantly under natural conditions, and the collisions produced something like mind — vast numbers of inorganic molecules forming a most primitive computational structure. Therefore life could only originate from inorganic matter and water: water is life's cradle; had some other liquid likewise satisfied "abundant, varied, collidable," it too could have been a cradle. The paper also discussed instinct information, such as cellular phototaxis.

One point of terminology must be declared: **the 2009 original did not use the words ALU/RAM/FLASH — those are my re-encoding of the memory today**. In that encoding: those collision-born primitive computational structures correspond to the most primitive ALU/RAM/FLASH; and instinct information corresponds to the FLASH part — so-called heredity being nothing but the generational copying of FLASH contents. Whether this encoding is faithful to the original, readers cannot verify — it rests on my memory alone, and is marked as such.

This re-encoding can today be drawn as a complete correspondence table (compiled 2026, not original text):

| Hardware term | Counterpart in the first paper | Note |
|---|---|---|
| ALU | comparison-information + integration-information | The first paper's "thinking is comparing"; processing/computation is the model's core |
| RAM | **no counterpart** | The model of that year had no concept of a volatile workspace |
| FLASH | storage-information | Instinct information = the part written before birth, unobtainable from input |

The RAM vacancy is itself worth a look — it is no simple omission. If one must find a shadow of RAM in the originals, the second paper's layer ② data-buffer is the closest thing — but look at how the original writes it: named "buffer," like a volatile workspace; implemented as "save the data received from layer ① into file 2.txt" — a disk file. **The model of that year had not yet made the volatile/persistent distinction** — storage was storage, and even the buffer landed on a file. That distinction came later, from hardware experience. Interestingly, the second paper itself carries a mapping table from mind model to layered structure (input-information → data input, storage-information → data buffer, comparison-information → quick match / syntax analysis / detailed match / data management / simple match, output-information → data output) — that is, the act of "mapping a mind model onto a computing structure" was already being done back then; today's ALU/RAM/FLASH table is one more iteration of the same act.

Thus the three papers close into a ring at one point: the first defined instinct information — unobtainable through input, only inherited from the previous generation; the second deepened it into the original dataset — the means by which a program "gives birth to" a program; the third (in today's re-encoding) found it a physical carrier — the storage part of the primitive computational structure, whose generational copying is heredity.

Recording this memory here today is not a scientific claim — it is the conjecture of an engineering student working in his own framework; its biological correctness is left to biology. Its value is in showing where that chain ran: the first paper built the mind model, the second layered the mind and collided with the question of existence, the third traced mind itself back to the origin of life — and at the end of that chain, mind is not life's product; life is rather the carrier through which "mind-like existence" came to happen. This is the last piece of the vertigo: "why does a human exist" was not answered in the end but dissolved — if life is merely a computational structure collided out of molecules in liquid, the question has no ground left to stand on.

So strictly speaking, the true stop happened only once, right here — **not a fright-driven flight, but a push that reached the bottom**. Having reached the bottom, I put the papers in a drawer, and stopped for nearly ten years.

In passing, note a resonance spanning eighteen years: the three concepts in that original passage are all alive in today's design — "instinct information / original dataset" corresponds to the seed rule base and primitive layer, the minimal knowledge set an infant is born with; "upgraded version replacing the original" corresponds to rule-pack versioning, fingerprints, and replaceability; "a program 'giving birth to' a program being precisely this dataset" maps directly onto chapter seven's rule-pack distribution. And "instinct information" was not coined in the second paper — the first had already defined it: unobtainable through input, only inherited, a feature distinguishing person from non-person; the third paper, *The Origin of Life*, then anchored it in a physical carrier. That is to say the thought "the seed must be innate" runs through all three papers without a break. Even the intuition of *The Origin of Life* can be re-encoded in today's chip vocabulary: molecules colliding into computational structure, isomorphic cores burned with heterogeneous rule packs — formally the same thing: a universal carrier plus local content equals functional differentiation. The direction must be stated clearly: 2009 did not use these words; rather, what 2009 meant happens today to be expressible in the same hardware vocabulary as chapter seven's chip vision (each compute element with its own ALU/RAM/DISK) — two formulations twenty years apart, pointing at the same structural intuition. What frightened me then and what protects me now were the same tree all along.

Looking back now, that was not stage fright — it was an engineer refusing mass production when he had no way to guarantee quality. And the answer was not thought up; it grew inch by inch after work resumed: **self-healing itself is not wrong — what is wrong is healing that nobody signs for.** Hence the layering of proposal layer and commitment layer: searching, drafting, clustering, candidate generation may all be fully automatic — they can afford to err, because not a word reaches the user directly; but activation into the commitment layer must pass a named gate. Evolution said all of this long ago: variation is blind, selection never is — in nature, selection *is* death itself. **A self-healing system with the gate removed is not evolution but cancer: variation remains, selection is gone.**

So every mechanism this book describes reduces to one sentence: **it is not that self-healing is forbidden — it is that every self-healing leaves a signature.**

## 9.4 Admission: The Failure Point Is the Insertion Point

Chapter six covered this; here is the loop's pivotal step. Every "unhandled" in the shadow log carries which station of the tree it died at. That information is the insertion coordinate: new knowledge belongs to the territory of the expert that failed to catch it. Learning is therefore not stacking goods into a warehouse; it is transplanting organs into a tree — every insertion is local, coordinated, revocable.

But insertion is only one of the tree's three ways of growing. The full learning-surgery is three operations:

**① Content insertion — the tree grows taller.** The base truly lacks this knowledge; a new node is inserted at the failure point. Note a graceful property: **insertion has no conflicts** — that a rule needs adding itself proves the existing base could not cover it, so "what if it's a duplicate" structurally does not exist. And where a new rule hangs only decides who can discover it in automatic routing; the right to be invoked is not limited by position — rules have names, and any node may call them by name. Ownership is unique; usage is universal.

**② Route tuning — the tree grows shorter.** Another kind of failure: the base actually holds the knowledge, but the input never reached it. Here the discipline is **dedup before generation** — first search the whole base; if found, learn no new content, learn only "how to get there." The concrete mechanism is shortcut learning: after a leaf fails and reports up or cuts straight to the root, the root dispatches to some child and the route works — this "input-type → that child" mapping is crystallized into a routing rule, so the next similar input skips the root and arrives directly. This recalls the brain's pathway for skill consolidation (the neuroscience details belong to chapter five's to-be-verified scope; this is analogy only): a new movement relies on global arbitration, slow and tiring; once practiced it sinks into a local direct route — **muscle memory is like bypassing the root**. Routing rules are likewise crystallized, registered rules — auditable, revocable; if one goes stale it does not matter — a misroute at worst fails once more, automatically re-routes and re-learns; recovery is automatic.

A key distinction must be made here: this automatic recovery is **not** the self-healing of §9.3. The difference is whether new goods enter the commitment layer — self-recovery only re-routes among **existing rules that have already passed the gate**; not an ounce of new knowledge enters the base, so it needs no re-gating and may safely run automatic. Self-healing fills the base with new knowledge — that must be signed. In one line: **re-routing may be automatic; stocking must be signed.** One boundary: what a shortcut saves is traffic, not the root's authority — execution optimization must never rewrite ownership.

**③ Primitive promotion — the tree grows wider.** When a rule is invoked by more and more cross-branch nodes, it is no expert's private property but a general primitive — it should be promoted to a higher common-ancestor position, or into the public primitive library. Same logic as software refactoring: a utility function referenced by many modules belongs in the shared library.

The three kinds of learning share one crystallization gate and one lineage. **Formula 5 now has its complete definition: it is not a trainer — it is the tree's science of growth.** Trigger, material, generation, quality control, placement, activation, three kinds of continued growth — every step has an explicit mechanism; no gaps. The only real question left is candidate quality — an engineering problem, not a structural one; it is fed by time and data, not by inventing anything further.

The tree learns ever more accurately, routes tune ever better, deliberation gradually becomes intuition — **practice making perfect closes its loop inside the structure**.

### Execution Is Also a Tree: How Skill-Rules Grow

The three surgeries tell how knowledge enters the tree. Half remains untold: **what grows in the tree is not only "understand the world" rules but "change the world" rules** — I call them skill-rules. A discussion on November 27, 2026 broke this open: a rule's execution result may itself contain invocations of other rules — **execution is not the tree's terminal act; execution itself is a tree**.

Installing a piece of software is the cleanest example: it is not one command but a chain of commands, each with its own preconditions. The compound task is the parent rule; the atomic commands are child rules — formula 3 translated verbatim into the execution domain: decomposition descending, integration ascending — the same mathematics as "understanding." Three structural corollaries follow:

**① Preconditions are step-granular fail-closed.** Each command-rule checks its own preconditions before firing; if unsatisfied, it does not ignite. Safety is refined from the whole task down to each step — the same discipline as chapter eight's runtime gate at a finer grain.

**② A failed precondition is not a dead end but a sub-problem.** Missing a dependency? Then install the dependency first — recurse. Classical AI planning (STRIPS) invented a dedicated planner for this; this tree needs none, because **planning is the natural consequence of rule delegation**: a failed precondition check is just a kind of "unhandled," which triggers the already-existing decomposition, clarification, and learning mechanisms.

**③ With no corresponding rule, execute at the local node.** Delegation is opportunistic; local execution is the floor. This mirrors the not_applicable ascent exactly: **what cannot be understood goes upward; what cannot be executed stays put**.

The learning hook thus gains a layer: when execution decomposition hits a missing command-rule, failure-point-is-insertion-point fires again — the system learns not only how to understand new phrasings but how to do new things. Cognitive rules and skill-rules — two kinds of knowledge growing on the same tree.

There is one more ledger entry for this structure: multiplicative coverage is hereby completed. The pattern combinations of the understanding side times the task-decomposition combinations of the execution side — each added level of recursion multiplies coverage once more — **the full mechanism by which a hundred thousand rules stage ten trillion effects is the product of the two sides' multiplications**. So formula 5's criterion for screening primitives lands concretely: a general primitive (clean preconditions, clean slots) contributes hundreds or thousands to the product — the arms race of a multiplicative system is never in count, but in composability.

Finally, the boundary with deep learning's current form. LLMs have taken up tool calling these past two years; seemingly convergent, in fact same-name-different-substance: over there, parameters are chosen by probabilistic sampling, and a wrong pick has no mechanism to stop it; over here, every command-rule carries a precondition guard, slot validation, and an optional runtime gate before execution — **the same word "calling": one fires blindfolded, the other checks the chamber first**.

Later that same day, the structure grew one more level. A metaphor says it all: craftsman A can lay bricks, craftsman B can mix cement, craftsman C can tie rebar; the designer says, "the house is all yours." The craftsmen do not know each other — the complexity sits on no single craftsman, but in the orchestration; that the designer cannot lay bricks himself is no shame — his skill is dispatch. That evening the metaphor yielded five properties of skill evolution:

**First, the late-binding dividend.** Early on, with few rules, the designer caps the roof himself — steps hard-coded into a monolithic rule. Later a roofer is hired — must the work be re-issued to him? If execution steps are invoked by name and matched at runtime (rather than statically welded), the moment the new skill enters the base, old tasks use it automatically — **decomposition happens at runtime, not at storage time**. Early monolithic rules need no rework; they ride the version-upgrade channel. Evolution repays no old debt, because the monolith of that stage was the only correct solution then.

**Second, the two styles coexist as the execution domain's fallback chain.** The designer's do-it-himself version and the craftsman's specialized version should not replace each other — they should coexist: prefer the specialist (better quality); if the specialist is absent or fails, fall back to the generalist (always available) — graceful degradation needs no extra fault-tolerance framework; two rules implement it naturally. One layer deeper: multiple implementations of the same task are not redundant noise but responsiveness to scenario subdivision — a family of variants with different preconditions, routed by context at runtime.

**Third, the system's endogenous innovation mechanism.** Innovation in this tree does not come from nothing; it is a new discovery in combination space, crystallized and fixed: a repeatedly useful ad-hoc orchestration is crystallized by the learning formula into a new compound skill — a capability the base did not have is born, and it is plaintext, nameable, auditable, portable (copy it into another system and it works at once). The honest boundary must also be drawn: combinations within the primitive vocabulary may be self-created; breakthroughs in the primitives themselves still come from outside — but execution-decomposition failures automatically produce requirement signals; **the system can at least shout "what I lack" by itself**.

**Fourth, decomposition creates a market.** A monolithic shadow ("can't build a house") is unchewable by anyone, because master-of-all craftsmen are too rare; cut it into brick-laying, cement-mixing, rebar-tying, and each small gap has someone who can fill it — **the deep value of execution re-dispatch is maximizing the supply surface of solutions**. Granularity decides absorbability: what an insertion point receives is not only a gap but a chopped-up gap.

**Fifth, learning's marginal cost equals the gap's size.** A new shadow usually differs from existing rules by only a small part, the rest already in the base. The price of filling the gap is independent of the task's size — the village's old tile-setter who can only cap roofs can still enter his knowledge into the base, and the system itself wires it into the whole house-building flow. Compared with deep learning's fine-tuning (which stirs the entire weight mass and risks catastrophic forgetting), **this is the democratization of the knowledge supply side**: any ordinary person with one skill is a potential rule author.

A third member thereby joins the learning family's genealogy. What the book has covered so far is "extractive" — rules extracted from phrasings and documents. The skill domain adds "trial-based": enumerate candidate solutions, try them one by one, crystallize whichever agrees with the factual outcome — not deriving rules from answers but screening rules by experiment, closer to how human engineers actually learn. Trial's byproducts are not wasted either: every sub-skill that passed verification enters the base (the goal may have failed, the parts are real); routes tried and failed are recorded as negative knowledge with their failing preconditions annotated, so the pit is not stepped in twice — an immune system stores not only the antibodies that can kill the virus but also the memory that "this move does not work on this kind of virus."

![The execution decomposition tree: decomposition, precondition guards, and failure recursion](../figures/fig10_执行分解树.svg)

[Evidence label: this section is a design deduction finalized in the 2026-11-27 discussion, with no running instance yet; the "multi-command decomposition of software installation" has a corresponding embryonic form in the MCU-version project, to be verified against it after hospital discharge.]

### Voice Control and Voice Programming: A Sentence Grows into a Rule

Today's consumer voice assistants almost all do the same thing: you shout "turn on the light," "play music," "check the weather," it complies — and forgets; shout for a thousand days and it is still the device of day one. Voice here is only a substitute for buttons; **the system grew no new capability from the sentence**. I have in mind a different utterance. In the greenhouse scenario, a grower can say to the system: "turn on the fan" — that is a password; but he can also say: "if the temperature exceeds 35 degrees, turn on the fan."

```
"turn on the fan"                          = an immediate command: execute
                                             once and forget — voice control
"if temp exceeds 35 degrees, turn on fan"  = a conditional rule: condition
                                             slot (temp>35) + action (fan on);
                                             it does not die when uttered,
                                             stored and effective daily —
                                             voice programming
```

A few words' difference yields a different species. A conditional sentence is itself a pattern — **voice upgrades from an input device into a learning channel**, the consumer-grade form of formula 5: the user drafts a candidate rule by mouth, the system confirms on the spot ("does 35 degrees mean air temperature in the greenhouse, or soil temperature?" — need_input doing its work right there), the user adjudicates, and it crystallizes into the base. The one layer that "voice programming" has been missing for a decade of smart devices is exactly this.

The troubles grow on exactly this layer, and they happen to be troubles this system is good at. First, the "high" in "if it gets hot, turn on the fan" is a fuzzy word — the system must ask for its definition; that is the clarification mechanism's job, where other assistants just guess a threshold. Second, rules age and conflict — temperature exceeded but workers are in the greenhouse, or the fan is down for maintenance; on or off? This exposes the maintenance problem of conditional rules — and versioning, revocation, lineage are all ready-made channels; other assistants have no concept of "revoking a voice rule" at all. Third, whose word counts — the owner's and the worker's differ, and the user node (chapter five) is exactly where personal answers live. The fossil layer also has an echo: the "instinct information triggers output" in the 2009 manuscript is today's trigger catalog — the act of a conditional rule already had a slot on the blueprint seventeen years ago.

This section must also register the third member in the learning family's genealogy. The book already has extractive (from documents) and trial-based (from experiments); voice programming opens a third path — **imitative**: the system observes human behavior and drafts repeatedly occurring actions into candidate rules. The explicit form is "if temperature exceeds 35 degrees, turn on the fan" (the user dictates the rule; the system confirms and admits it); the implicit form needs no saying at all — "for several days running you turned the fan on manually when it got hot; shall I store that as a rule?" The system learns while the user works. The crystallization gate still keeps watch (a draft must be adjudicated by a human), the shadow channel is the ready-made observation post, and slow crystallization here again agrees with biology — a child imitating an adult does not learn at one glance but fixes the pattern at the hundredth.

Imitation is no new part. It was already in the first 2008 paper; LoadRunner's record-and-replay once let me recognize its engineering form — except that a macro replays an action sequence and dies the moment the environment changes, while "if temperature exceeds 35 degrees, turn on the fan" replays a conditional relation bound to intent. That step from action to condition is the consumer-grade version of formula 1's placeholder idea. Seventeen years, one part, three generations of carriers — the kernel unmoved.

[Evidence label: this section's scenarios are design deduction (original observation notes in the author's private archive); the current boundary of "no conditional linking" is in dsl_llm's 2026-11-24 capability inventory ("does not support conditional linking such as 'if it rains tomorrow, shut off irrigation'"); the trigger-catalog fossil is in the 2009 manuscript correspondence.]

## 9.5 Field Verification

This section collects the chapter's empirical material: one boundary example, one evidence-status table, and the report cards of two real trainings. Each entry carries its evidence grade in place.

**The boundary example of frequency triggering.** §9.2 said "frequency can only trigger a proposal"; on actual samples it looks like these three (similar questions accumulated in the shadow log):

```
"check the humidity in greenhouse one for me"
"what's the humidity in greenhouse 1"
"how humid is greenhouse one right now"
```

All three are "unhandled" samples; clustered, their shape is highly similar — enough only to trigger the proposal "an intent 'greenhouse-one humidity query' may exist." It proves neither what the correct response is (not one of the three carries an answer) nor that variants like "greenhouse two" and "greenhouse three" are already covered.

**The evidence-status table of the three kinds of "learning."** Three things all called "learning" must be laid out in columns — their evidence statuses differ completely, and saying "my system learns" while mixing them is fabrication:

| Learning type | Content | Evidence status |
|---|---|---|
| ① Freezing a statistical classifier | Train a small, frozen intent classifier that takes up its post with a sha256 | **Reproducible in this version** — the reports and fingerprints of the humidity-v1 and catalog-intent-v1 trainings are on file (below) |
| ② Crystallizing one usable rule | A candidate rule enters the base through pending/replay/named approval | **Reproducible in this version** — dsl_llm's pending queue and approval mechanism have running originals |
| ③ Changing the ownership tree / promoting a public primitive | Route tuning, shortcut crystallization, primitive promotion — structural growth of the tree itself | **Partially reproducible** — running forms appeared in the r29-r30 bilateral seasons; one r30 implementation had persistent witness anchors and generated branches, but semantic productivity is not yet closed |

In one line: ① and ② are facts that have already happened. ③ was a blueprint before r30; after r30 there are instances of structural growth, but they still cannot be priced as successful learning. A structure's survival only proves that candidate addresses and ownership chains can operate. Whether it produces new knowledge must be read from subsequent behavioural gain. Readers should price the three columns separately — and inside ③, keep separate accounts for structural viability and semantic gain.

**The first training: greenhouse humidity intent (humidity-v1).** The agricultural-greenhouse scenario: a user says "check the humidity reading in greenhouse one for me," "how humid is the air in greenhouse two" — the system must decide whether this is a humidity query and which greenhouse. Training set 20 entries, validation set 3, test set 7; the model is a portable binarized multinomial naive Bayes — dependency-free, pure JSON, deterministic once frozen. The report card is a three-column comparison:

```
Plain-rule baseline:   4/7
Nearest neighbor:      6/7
Trained model:         7/7, zero misreads
```

Small numbers, but every detail is discipline. Most worth writing into a book is how the threshold was chosen: on the validation set a threshold of 0.4 produced 1 misread, so 0.6 was chosen in the end — **rather refuse than mis-answer; fail-closed carried into the interior of statistical learning**. The test cases were designed with equal care: the word "number two" is a valid answer when a pending context exists (read greenhouse two) but a refusal when isolated; "what is the humidity in greenhouse nine" — greenhouse nine does not exist, and the correct answer is unknown. And the manifest: every artifact — training set, validation set, test set, model, rule file — carries a sha256 fingerprint. **Lineage discipline extended to the artifact level.** [Reproducible in this version: `runs/humidity-v1/report.json`]

**The second training: catalog intent (catalog-intent-v1).** Same structure — trained model 2/2 versus baseline 1/2, zero mismatches. [Reproducible in this version: `runs/catalog-intent-v1/report.json`]

These two trainings are almost embarrassingly small to call trainings — but their significance lies not in scale but in **form**: they prove statistical learning is not rejected in my system — it is kept in a cage. The cage has four bars:

```
① Small: a single intent in a single domain — no bet on general intelligence
② Validation: train/validation/test splits with public metrics,
   the core metric being zero false positives — not accuracy
③ Frozen: once trained, frozen into a deterministic artifact —
   there is no such thing as runtime drift
④ Fingerprinted: every artifact carries a sha256 — lineage
   checkable, revocable, replayable
```

This is the concrete form of "statistics for the proposal layer, rules for the commitment layer" in the machine-learning era: statistical methods may be used — to perceive, to classify, to draft — but their output must be frozen, verified, and take up its post with credentials. Deep learning treats the continual drift of an enormous model as normal; in my system, statistical learning is compressed into small, dead, auditable parts. **Both are learning — one a living mystery, the other dead evidence** — and in serious settings, only the latter is usable.

**The r30 addendum: oracle activity is not learning gain.** The r29-r30 same-holdout 5000-row comparisons add a necessary warning to this chain. On the static-semantic side, parser and boundary repairs during construction reduced post-phase failure to 618, while the oracle produced zero proposals for a third consecutive season. On the structural-growth side, oracle proposals, review matrices, named approvals and generated rules all existed, and the post phase contained more than fifteen hundred generated-rule answers — yet the strict failure count was item-for-item unchanged from the previous season. The former had semantic gain without a learning chain; the latter had a learning chain without new semantic gain. **Acceptance of the learning loop therefore cannot stop at proposals, approvals or matrix rows; those only prove that the mine and the gate are operating. The loop must continue asking: after approval, which family gained correct answers, lost wrong answers or lost silences? Which generated rule was restrained by the boundary gate on trap inputs?** Without that behavioural-gain table, activity may be nothing more than idle motion.

## 9.6 Closing the Loop: A Complete Evolutionary Picture

![The learning loop, complete: exhaust becomes material, failure becomes an organ](../figures/fig9_学习闭环总图.svg)

Now the whole chain can be drawn — the book's master diagram:

```
                 ┌──── language samples (shadow) ────┐
   material      └──── physical experience (ring) ────┘
   layer                    ↓ unattended; exhaust becomes material
                 ┌──── candidate rule pool ────┐
   proposal      │ LLM drafts / statistical    │  ← error allowed
   layer         │ guesses / hand-writing      │
                 └────────┬────────────────────┘
                          ↓ replay verification
                    ┌──── crystallization gate ────┐
   quality          │ named approval + lineage     │  ← evidence, not pedigree
   layer            └────────┬─────────────────────┘
                             ↓ failure point = insertion point
                    ┌──── delegation tree grows ────┐
   commitment       │ local insertion · zero forgetting │  ← zero error
   layer            │ admission = go-live            │
                    └────────┬──────────────────────┘
                             ↓ rule packs distributed
                    ┌──── edge execution (MCU / many-core) ────┐
                    │ keeps observing while executing — back   │
                    │ to the first line                        │
                    └─────────────────┘
```

The circle closes: **knowledge comes from the world, enters the tree through selection, returns to the world by distribution, and keeps growing in the world**. This is the complete mechanism of "evolving from DSL toward LLM" from chapter one — both operators of evolutionary theory present: variation (the proposal layer's diverse generation) + selection (the crystallization gate). There is no third ingredient, and none is needed.

## 9.7 The Four Formulas Are Everywhere

At this point an observation suppressed for nine chapters can finally be released.

The four formulas keep turning up everywhere, and that "feeling" has a mathematical basis: **they are not an invention of AI — they are the minimal operation set of "combination" itself** —

```
Formula 1 = abstraction (pull a hole out of the concrete, and any
            concrete can fill it)
Formula 2 = disjunction (many forms reduce to one essence)
Formula 3 = composition (the whole is composed of the meaning
            of its parts)
Formula 4 = selection (dispatch fates by form)
Closure   = products of composition may compose again
Formula 5 = generation (the system produces new parts itself)
```

Regular expressions are them; grammar productions are them; logical AND/OR/NOT is them; serial-parallel circuits plus feedback are them; evolution's variation plus selection is them; language itself — morphemes into words, words into sentences, sentences nested at will — is them too. They turn up in too many places because they were never following me; I bumped into them.

This also collects a foreshadowing planted at the book's opening. In chapter one I said philosophy can evolve into algorithms — that was compression: the papers compressed philosophy into direction. The whole process of writing this book has been reverse decompression: digging into the algorithms, we dug back into philosophy. Compression—decompression completed a full circle, losslessly. **What can be losslessly compressed and losslessly unfolded is the essential.** Eighteen years around the circle, the formulas are the same few, but each has grown from an engineering statement into a philosophical one.

Readers can verify it themselves: take any combinatorial phenomenon in your field — chord progressions in music, functional groups in chemistry, clause citation in law — and check it against the four. If it fits, this book was not written in vain.

## 9.8 Back to the Original Question

That Spring Festival question of 2007 — can I build a her — remains unrealized to this day, and I long stopped thinking in those terms. But as the book reaches this point, the account should be settled: **which question has been answered, and which remains open**.

What has been answered is the **question of mechanism**: can a machine understand human speech, honestly say "I can't" when it can't, and give provenance for everything it learns — yes. The first half of this road already runs in 1MB; the nine chapters of this book are its blueprint and its ledger. What remains unanswered is the **question of capability**: whether this mechanism's learning speed can catch the long tail of language, whether it can approach the weight of the word "understanding" within my lifetime — I do not know. §8.6 said it: this question currently has a direction, not an answer. As for that concrete human figure of those days — I have stopped asking it; it belongs to a nineteen-year-old's spring, not to engineering.

What cannot be built is that concrete figure; what can be built is **an honest machine that learns and knows what it does not know** — the sentences it understands will slowly grow in number, what it cannot answer it will honestly call unanswerable, everything it learns it can account for, and it will never fabricate a sentence to look clever. This machine already exists in embryonic form today: 1MB, running on a chip that costs a few yuan, waiting in this laptop on a hospital ward.

What the boy watching anime wanted back then was, more than any result, a kind of companionship — the possibility of being understood. Eighteen years later my answer is unexpectedly plain: the precondition of being understood is being taken seriously — having one's words carefully remembered, not statistically averaged away. A rule engine never forgets a single sentence it was taught. For that alone, this orthogonal road is worth walking to the end.

In the end, both temperatures are still here. The dream *Chobits* gave me remains — only it changed from "build a her" to "build an honest machine"; the chill *A.I.* gave me remains too — only it changed from a vague dread into concrete disciplines: the gate, the lineage, the signature. **The dream gave me the reason to set out; the chill gave me the way to finish.** Nineteen years, and neither was wasted.
