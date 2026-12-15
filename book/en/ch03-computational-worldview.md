# Chapter 3　The Computational Worldview: Simple Methods, Iterated, Realize Complex Algorithms

## 3.1 Within a step and beyond it

Before composing operations, specify what one step accepts, what it changes and when it ends. Repetition can accumulate structure only if a result can enter the next step. I do not ask the basic unit to foresee the whole computation. I ask that its successor should not have to guess what the result means.

**Field check | Engineering recollection.** The author articulated this view in November 2026. Hardware and embedded systems at university were followed by more than a decade of server development; sustained MCU work began in 2024. The three settings pose different tests: can instructions compose, can the result be relied on at scale, and does it still run under tight limits? CPU addition, shifts and jumps, or MCU register reads and writes, repeated a few hundred million times can do work no single instruction describes. That is an order of magnitude, not a benchmark.

## 3.2 What is being repeated?

Counting iterations misses the essential distinction. Numerical computation passes intermediate values to further numerical transformations; meaning is judged by the behaviour of the whole. Semantic computation passes named matches, bindings and results, with places where an auditor can stop. Common principles of composition do not confer common powers of generalization. When two candidates explain the old inputs equally well, one new input on which they must disagree is worth more than ten further agreements.

**Field check | A held-out control case.** “Turn on the fan when it is hot” and “turn on the fan above 30 degrees” can agree on three training examples and disagree on a fourth, unseen one. If the fourth helped generate the candidates, it cannot adjudicate between them independently. This is the rationale for holding out a case, not a reported accuracy.

![Where the iteration takes place](../figures/fig3_双路线对照.svg)

## 3.3 Let the result re-enter

Composition can continue because its product still satisfies the original interface. In `C = A + B`, look to the left: next time C may stand where A stood, or where B stood. Retain the names, inputs and call relationships at each level, and the final result admits a backward trace. Ten thousand rules laid side by side remain ten thousand special cases, not depth.

**Field check | Rule execution.** In the book’s parent–child example, the child returns a count and the parent computes with it. This demonstrates reuse of a returned value. The comparison with a forward pass ends at the interface; it does not identify the two training mechanisms.

## 3.4 Self-similarity as a clue

Recursion lets the same construction act on an earlier product. The scale changes; the relationship remains recognizable. A short description may generate an extensive structure, but shape alone cannot identify its unique generating process. I value the intuition because it suggests a question one can test, not because it supplies the answer.

**Field check | Natural forms, analogy only.** Against a background of billions of years, the original places neurons, branching vessels, alveoli and coastlines alongside one another: branching can be described without registering every branch. The contrast with models containing trillions of parameters asks where complexity resides. It does not show that one fractal law explains all growth or that a model memorizes every detail.

## 3.5 Where complexity goes

Simplifying a unit changes the address of complexity; it does not abolish it. Put choices in orchestration and one should be able to identify the deciding node, its grounds and the consequences of changing it. Distribute choices across parameters and verification takes a different form. I would make the lower layer easy to implement and the upper layer answerable for its decisions. Orchestration, termination and replay are the price.

**Field check | Resource constraints.** The design calls for uniformly programmable, homogeneous simple cores; software close to the machine, without a runtime or GC on the target; and orchestration and iteration above. This is a deployment choice, not a claim about every host-side tool.

### The compression view: matching is compression

A rule describes a family of inputs; composition describes permitted connections using finite interfaces; an index avoids visiting every candidate. These are three distinct economies. Minimum description length (MDL) counts the description itself and the residuals it cannot explain. Seen this way, Formula 5 collects failures in shadow, proposes a better representation and judges it by replay, not by brevity alone.

**Field check | Representation and retrieval, a theoretical lens.** The discussion of 2026-11-27 used the short expression `温度超过${x}度` (“temperature exceeds x degrees”) for a family of statements. An unbounded slot admits infinitely many instances, not a measured infinite compression ratio on finite data. “A billion leaves, five hundred evaluations” illustrates indexed search; it is neither a fresh timing result nor a bound for every tree.

## 3.6 What a self-proof can establish

Iteration needs an intermediate product the next round can challenge. Propose a relationship, find its boundary, revise it: keep what survives the counterexample, not what has merely been repeated. The author owes the reader the same discipline. A recollection can explain how a thought formed without serving as the experiment that validates it.

**Field check | Writing, a personal account.** In two days and dozens of exchanges with an AI assistant, the author connected ideas accumulated over more than a decade. One question, objection or correction at a time was enough. The original describes an order-of-magnitude change in the speed of composition; without a timed control, it is not a measured tenfold speedup.

---

第三章完。下一章：节点如何协作，以及谁负责把结果带回来。
End of Chapter 3. Next: how nodes cooperate, and who brings the result home.
