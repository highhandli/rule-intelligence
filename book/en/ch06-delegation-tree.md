# Chapter 6　The Delegation Tree: Index, Learning, and Thought Unified

## 6.1 A common structure found through a performance problem

That a rule can recognize its input does not tell the system which rule to ask first. A flat collection leaves every query to pay for discovery. Let a node judge jurisdiction first and consult only eligible descendants, and the arrangement of rules becomes a method of finding them. The node of Chapter 4 now has a semantic office: it is the expert answerable for a region of inputs.

**Field check | Looking up a key and finding a path.** A database B-tree searches ordered keys, typically in O(log N). In `温度超过${threshold}度怎么办` (“what if the temperature exceeds this threshold?”), the fixed prefix still admits a prefix or inverted index; an open numerical domain neither requires nor permits listing every filling as a separate key. After that coarse selection, a rule still has to judge the actual value. The original software account describes mostly sequential trials after initial classification. What follows is a capacity calculation for a different arrangement, not a benchmark. At fan-out 100, four branching levels give `100^4 = 100 million` leaf positions and five give `100^5 = 10 billion`. A billion rules, one per leaf, require at least five levels. Along a single path, testing up to 100 branches per level costs roughly 500 evaluations rather than a billion scans. The judgments themselves cost time; every extra branch opened is a separate charge.

## 6.2 Deep learning arrived here too—but the resemblance has limits

“Not all experts need take part” describes an allocation of work, not where the grounds for it reside. A learned router stores preferences in parameters; an explicit router states inspectable conditions. The former can record a selection score. The latter can produce the applicable clause and the input to which it applied. A record of who was chosen is not the same as a record of the provision under which they were chosen.

**Field check | A lineage of mixtures.** Jacobs et al. published *Adaptive Mixtures of Local Experts* in 1991. Shazeer et al.’s 2017 paper, *Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer*, gave sparse gating its modern form. After 2022, MoE came to prominence in large models. The lineage spans more than thirty years. Hundreds of billions of parameters in all, but only tens of billions active per pass, illustrates the scale of sparse activation. Even if the log names expert 37, a score is not a clause of jurisdiction that one can amend independently. The resemblance concerns the division of labour, not the provenance of the knowledge.

## 6.3 Learning is structural surgery on the tree

If Formula 5 collects rules without recording ownership, the inventory grows; accessible knowledge need not. A node’s position determines which inputs it has a chance to see. A failed match therefore yields two things: no answer this time, and knowledge of where the search stopped. The latter supplies a candidate address for learning, not permission to insert.

Local insertion need not rewrite distant rules. In that narrow sense, adding knowledge does not erase the old contents. Observable behaviour still depends on precedence and reachability. The boundary of the operation must include not just the new node but old inputs whose paths may change.

**Field check | Filing an unclaimed input.** Consider a paper audit. A shadow sample retaining the parents traversed, the last judgment and the reason it went unclaimed tells a reviewer where to begin; a global pool of bare utterances does not. If an upstream choice was wrong, the last stop is precisely the wrong candidate address. Replay positive cases for the proposed insertion alongside negative cases that must keep their old route, then submit it to the crystallization gate. Only an admitted node joins routing; no separate index needs training. This differs from a weight update that may disturb existing capabilities, but does not abolish regression checks. A misplaced node must remain identifiable and removable.

## 6.4 Deep thinking is tree-climbing with backtracking

Descent entrusts judgment to a narrower jurisdiction; ascent returns unclaimed work to the nearest fork. The allowed height of ascent and number of redirections constitute a thinking budget. A shallow hit resembles intuition; reconsideration at a fork resembles deliberation. This describes search work, not consciousness. Good routing saves retracing and, under a finite budget, can affect whether an answer is found in time. It cannot change the evidence an answer requires.

The reason for returning matters. Redirect only work outside a branch’s scope. Within scope, ask for a missing input or acknowledge missing evidence. Treat either as “try someone else” and a sound refusal may wander the tree until it finds a node willing to guess.

**Field check | Three paper itineraries.** The second paper described reporting upward when descendants could not take the work. The original chapter accordingly posited a tree allowing at most 2 redirections per query. These are walkthroughs, not execution logs:

1. Environment: “What if the humidity is too high?” goes from root to environment expert to humidity rule. Two levels, 0 redirections, a match and an answer; no live greenhouse reading has been obtained.
2. Mechanics: given velocity 10 m/s and acceleration 2 m/s², find the net force. The environment branch returns the misrouted question as outside its scope; redirection 1 reaches mechanics. Mechanics owns the question but must ask for mass. Velocity cannot substitute for mass in calculating force. The misroute belongs in the shadow record; the missing mass is no reason to redirect again.
3. Health: “How can insomnia be treated?” Suppose the initial branch is inapplicable; the first redirection reaches a health node. Suppose it, too, does not cover the request; the second reaches public search. Without reliable evidence the root can report only that it does not know. The 2 redirections are spent, but even spare budget would not license asking a model to guess past missing evidence.

The software order recorded in the chapter is fast match, detailed match, public search, local LLM. Advancing only when transfer is permitted gives the degenerate case of one successor per station. A working linear chain does not establish that branching search has been deployed.

## 6.5 Four disciplines

**Keep the path.** A query carries directions already tried and budget remaining; an unrecorded handoff is not a legitimate advance. **Set a ceiling.** The ownership tree is finite, and execution has a step or depth bound of its own; without a warranted decision the root closes the search. **Tend the branches.** People establish the first jurisdictions; Formula 5 may later propose changes. Imbalanced coverage does not correct itself. **Count the time.** Fewer candidates scanned need not mean less waiting. The next level cannot begin until the preceding one has chosen.

**Field check | Acceptance at two stations.** On paper, let A send work to B and B hand it back unchanged. If A can send the same request to B again, no shallow drawing guarantees termination. Consider also an MCU formation: independent judgments at one level may run concurrently, and sufficient results may permit an agreed early stop; messages between levels must still wait their turn. Count repeated directions and the longest serial path separately rather than presenting a node count alone.

## 6.6 One tree, three identities

As an index the tree answers “where shall I look next?” As a learning structure it asks “what was missing here, and where might it belong?” As a thinking process it asks “to which fork may I return?” All three consult the same map of responsibilities. Draw a separate map for each, and their disagreements may conceal precisely what a failure could have taught us.

**Field check | Rereading a drawing.** Eighteen years later the author returned to the second paper’s 2008 drawing. Onto it fit the five-level capacity calculation for a billion rules at fan-out 100, the candidate insertion address left by a miss, and the budget for reporting upward and redirecting. The first is arithmetic, the second a learning design, the third a search contract. The drawing offers a common reading, not a billion-rule experiment.

## 6.7 Ownership is a tree; calling is a graph

Ownership must be unique if indexing, lineage and amendment are to have an address. Calls need not follow descent: they express whose help the current work requires and may travel down, across or up. The tree gives knowledge a home; the graph lets it work beyond the household. Permission for a graph to contain a cycle is not permission for an execution to circle forever. Each expansion remains subject to traversal accounting and termination conditions.

![Ownership edges and call edges](../figures/fig6_委派树.svg)

**Field check | From an old script to compositional coverage.** The chapter records that in 2017 the Pattern rules `xml1` and `xml2` in `file.pt` could call each other: evidence of a call cycle, not of two parents in the ownership tree. Two other measures help: 26 letters allow sentences of unbounded length; a handful of chess rules generate an astronomical game tree. Neither makes every arrangement meaningful. Formula 1’s slots preserve dimensions of variation. Only where dimensions are independent and interfaces compatible may coverage multiply as a Cartesian product. “A hundred thousand rules doing the work of ten trillion” is conditional on sufficient generality, not a measured equivalence. Formula 5 should therefore favour primitives reusable across compositions rather than count additions alone.

## 6.8 The r30 empirical amendment: a tree must pass three acceptance tests

The r30 adversarial season exposed an ambiguity in this chapter: “having a tree” is not enough. Both implementations could produce something they called a tree, yet those structures had very different causal force over later behaviour. If acceptance inspects only path strings or node counts, competitors will optimise the appearance of a tree rather than the work it performs. A delegation tree therefore needs at least three separate acceptance layers.

**The first layer is the audit tree.** Every answer, refusal or redirection must yield the path taken, the final decision, the candidate ownership and the provenance of the evidence. This layer answers whether the event can be examined after the fact. It is necessary but far from sufficient: a path can be assembled retrospectively from logs. Complete audit does not imply that the tree participated in the decision.

**The second layer is the topologically growing tree.** Session facts, witness events or approved rules must become persistent nodes. A node must not merely receive a name; it must enter the candidate set used by later routing and alter the direction, ordering or terminus of at least some subsequent inputs. This layer answers whether the tree really grows, and whether what grows joins the traffic. A `session_fact` label attached after the fact has provenance value, but if it never enters the routing table it is not strong growth.

**The third layer is the semantically productive tree.** Growth must eventually appear as judgeable behavioural gain: more correct answers, fewer wrong answers, fewer silences, or a chain in which shadow witnesses pass through the oracle into approved rules and then produce traceable answers to later inputs. This layer answers whether the tree is useful. Without it, the first two layers may amount only to a more elaborate accounting system.

The r30 fork lay exactly here. The static-semantic implementation achieved the lower failure count through a hard-coded shallow dispatch table and built-in semantic repair, but produced zero oracle proposals; many reference/session paths were assembled retrospectively from trace events. It won through semantic engineering, not through learning-driven growth. The structural-growth implementation made witness anchors persistent nodes that influenced later child selection, and generated rules produced more than a thousand traceable answers; yet its score was unchanged from the previous season, so the new structure did not widen semantic coverage. The former showed that static engineering can score without a tree; the latter showed that a tree does not automatically produce capability. The real target is not “tree shape,” but **a delegation tree that can be audited, genuinely grows, and turns growth into semantic gain**.

---

第六章完。下一章，看看一条委派边落到两块芯片之间，究竟要经过什么。
End of Chapter 6. Next: what a delegation edge must cross when it runs between two chips.
