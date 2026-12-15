# Chapter 2　Same Name, Different Substance: A Comparison with Deep Learning

## 2.1 From match to response: testing a chain

Matching establishes which handler owns a request. Binding assigns evidence from the input to typed slots. A relation specifies the required slots, the permitted operation and the result type; validation determines whether an answer is warranted. A missing premise is not supplied by producing text that looks more like an answer. One useful test holds the wording constant and varies the values; another removes one premise. The first should change the result, the second the **behaviour**.

The interface has four outcomes. `answered` delivers a conclusion and its basis; `need_input` identifies what must be supplied; `no_evidence` means the request is in scope but the evidence does not warrant an answer, so the search stops; `not_applicable` releases the request to another handler. The last two can both yield no answer. Only the latter authorizes fallback.

**Field check | Physics, archived evidence.** Eighteen years earlier, *Latest Explorations in Artificial Intelligence* set a success criterion: given acceleration 10m/s² and mass 2kg, find the resultant force. Its sixteen hand-worked steps included intake, authorization, a fast match reporting no result, parsing, classification, relation lookup, and substitution of values and units. On November 24, 2026, the Windows record for `relation_solver.py` in work order §8.9 shows **20 N** with a derivation and binding positions; changing the values produced **6 N**. Given only mass 2kg, the system asked only for acceleration; supplying `3 m/s²` on the next turn produced **6 N**. It declined the probe containing both velocity and acceleration; an unrelated request passed to another handler. Refusal was this implementation’s policy on the distractor, not a law that extra information invalidates mechanics. The sixteen steps were a design, not a measured runtime trace; this is an archive, not a new experiment.

![Validation of the four response states](../figures/fig2_回答四态.svg)

## 2.2 Where errors are stopped

Routing separates proposing a possibility from asserting a conclusion on the system’s authority. A proposal may be wrong. The gate must be able to discard it on counterevidence, and the commitment layer must not dress an unverified guess as fact. Fluent generation is not such a gate, although a model can be connected to an external verifier. The operative question is who may release the output **after verification fails**.

Keep two accounts: incorrect answers and unrecognized inputs. Refusing everything might keep the first account empty without making the second one disappear.

**Field check | Out-of-development-set wording.** The November 2026 physics test comprised **13 probes and 0 wrong answers**. The same record notes **7** expressions the system did not recognize. Failures ended in safe states such as `need_input` or `not_applicable`. The record does not say that all 13 were solved or establish an error rate for unrestricted language.

## 2.3 Lineage: binding versus derivation

Validation starts by distinguishing two kinds of source. A binding should identify the turn, sentence and character span from which it was taken. A derived value should identify its rule and upstream bindings. Follow the first trail to find what the speaker said; follow the second to find what the system did. Calling both a quotation sends the auditor looking for a result that never appeared in the input. A plausible explanation generated afterwards cannot reconstruct a missing dependency chain.

**Field check | Physics and agriculture.** “Mass = 2kg” points to a source position. “Resultant force = 20N” does not: it is `derived` from mass 2kg and acceleration 10m/s² through the force relation. Mass calculated from density and volume has the same obligation. In a separate local dialogue replay, greenhouse 2 returned **67%**, explicitly labelled simulated humidity. Its source was a simulation table, not a sensor. Removing that qualifier changes the claim without changing the number. The agricultural record is S2T2 in `compare/xrun2_copilot_vs_devinx2_v3.jsonl`; it is not part of the §8.9 experiment.

## 2.4 The place of deep learning

A composite system can replace its candidate generator without transferring decision authority. The generator expands the search by suggesting interpretations, rules or leads to public information. Its recipient replays positive and negative cases, checks sources and obtains named review. Only accepted material enters the rule store; subsequent use leaves a trace. A more capable proposer does not acquire a new execution permission.

**Field check | Design history.** The 2008 drawing labelled this position “integrate information”; it did not prescribe a generator. The original retrospect uses “nineteen years” in discussing the development of generators. That is the author’s historical description, not another measurement of the eighteen-year interval in the physics example. A deep model can occupy the proposal position without taking over review.

## 2.5 Same name, different substance

Compare where systems keep state, where messages may travel, whether a local unit can refuse a request, and whether the chain remains auditable after a unit is replaced. A connection graph alone establishes neither shared memory semantics nor shared responsibility. A single model can excel at generalization; independent units with directed communication, local memory and hierarchical substructures can excel at composition, delegation and diagnosis. These strengths can coexist.

**Field check | Architectural comparison, not a benchmark.** ANN connections, MoE routing, cost tiers and fast versus slow paths have functional counterparts in the author’s earlier design. That observation identifies interfaces worth comparing. It does not show algorithmic identity, biological similarity, historical priority or a speed advantage.

## 2.x The mirror: match by specification, not by belonging

A matching key should describe the attributes required by the task, not the object’s path through a catalogue. Represent requirements and values in corresponding typed slots and compare each slot. On success retain the basis; on failure list the conflicting fields and differences. Catalogue membership still matters for provenance without necessarily restricting the search. This mirrors the previous point: equal names do not guarantee equal substance, and unequal names do not guarantee a difference in substance.

**Field check | Catalogue search and auto repair, illustrative.** “Apple” may denote a fruit or a company; the name cannot determine the category. Conversely, a brand-B query may match part X in brand A’s catalogue on **M8/12V/30A**. M8 against M8 is an exact field match, not “similarity 0.9.” The original gives a separate mismatch: “part Y: current 40A, exceeds spec by 5A.” That is not 40A minus the preceding part’s 30A. Keep the catalogue of origin and each field result in the record. The illustration does not authorize an actual substitution based on those three fields alone.

## 2.y Multi-objective adjudication: not scores, but vertices

First filter by hard constraints and give a specific reason for every exclusion. Next find an extremum along each objective declared by the user; deliver a **complete feasible solution** attaining it, not an isolated score. Finally show what each solution sacrifices. An explicit priority supplied by the user authorizes an ordering. Without one, the system has no basis for inventing an exchange rate between objectives measured in different units.

**Field check | Configuration choice, illustrative rather than a quotation of prices.** For a vehicle build, a national standard is a gate: “part Z fails CN-6b emissions” is a specific exclusion. Suppose safety, environment and price are weighted **0.4, 0.3 and 0.3**: why not **0.5** for safety? Do not decide silently. Present the cheapest, safest and greenest builds instead. In the example the cheapest costs **180,000** and has **2 airbags**; the safest costs **40,000 more** and adds side curtains and active braking; the greenest has the shortest range. “Cheapest, provided everything else passes” authorizes a different, explicit ordering. The person accepting the trade-off chooses; the system makes that trade-off legible.

---

第二章完。第三章：计算观——简单方法如何通过反复迭代形成复杂算法。
End of Chapter 2. Next: how repeated simple operations can realize complex algorithms.
