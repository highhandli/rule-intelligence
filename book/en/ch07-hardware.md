# Chapter 7　Hardware: From MCU to Many-Core to a Chip Blueprint

*A note on versions: the rule library, learning loop and conversation engine belong in their full form to the server edition, dsl_llm. The edge edition deliberately sheds responsibilities. Its question is which judgments can travel with the device, not how to shrink a whole server. A board may give evidence without testifying for an entire architecture.*

## 7.1 A complete world in 1MB

[Evidence status: done—the two-MCU physical chain ran. The author’s 1MB record concerns the whole image; no build log survives.]

Before deciding whether a judgment can leave its host, draw the measurement boundary. The algorithm alone, the flashable image and the reserved partition answer different questions: how heavy the method is, what actually travels, and how much room was set aside. Residence in the same memory does not make the figures interchangeable.

**Field check | Two boards, one line.** In August 2026 the author flashed `https_server`, the Modbus stack, Wi-Fi, Bluetooth and the rule engine together onto the upper MCU. Across one Modbus bus it directed the lower MCU. Two chips, the upper deciding and the lower executing: chips in the few-yuan range carried the smallest physical chain expressing the division of labour in the second paper. The remembered **1MB** is the whole firmware image, not the engine alone; partition accounting may differ. The original contrasts megabyte-scale firmware with models of several GB, suggesting a gap of up to four orders of magnitude. This is not a compression ratio at equal tasks and capabilities. Chapter 5’s comparison of a neuron running about a million times more slowly than an MCU illustrates that a unit need not be powerful; neither does that ratio establish whole-system performance.

## 7.2 Why the rule engine fits the MCU

Bounded storage calls for rule blocks one can inventory. Without an operating system to rely on, the core needs pure C without a garbage collector or external runtime. Real-time judgment requires a bound on the work a match may perform and a definite stop when judgment fails, rather than a guessed output. Where power loss is ordinary, recovery should begin from approved rules in persistent storage, not a conjecture still awaiting review when the power went out.

**Field check | Who may teach a device after a power cut?** Compare two restarts. A surviving weight file preserves a model’s existing knowledge; a surviving static rule pack can likewise be reloaded. What differs is the work of incremental change. Updating a few rules on the scale of seconds rather than retraining a large model on the board is the chapter’s engineering estimate, not a timing from this device. Sequential matching in O(number of rules) translates into a latency bound only if the work per rule is bounded too. A refusal and a watchdog share an insistence on controlled failure; a watchdog does not certify the result. Under Chapter 9’s crystallization gate and work order §15, the edge observes, collects and reports, then reloads and executes under authority. Candidate generation, approval and signing belong at the centre; a board cannot activate a new rule on its own authority.

## 7.3 The many-core sketch in the second paper

[Evidence status: vision—the many-core design is a sketch. No simulation and no tape-out.]

Independent resources, distinct duties and point-to-point messages admit two different hardware readings. One builds differences into the circuits; the other keeps the cores alike and writes their duties into the contents they load. The latter moves the choice of role from manufacture to loading. It saves designing the same kind of core repeatedly, not the work of communication, storage or verification of the full chip.

![Two hardware forms: a formation of boards and an array of on-chip cores](../figures/fig7_硬件结构.svg)

**Field check | Two kinds of heterogeneity and a biological analogy.** In big.LITTLE the large and small cores already differ as circuits. If the second paper’s nodes became homogeneous cores on the same wafer, they could load routing, domain judgment or sensing duties separately. The difference would reside in rule packs in flash, not in the core layout. This is a paper test of heterogeneity by programming. Chapter 5 draws an analogy with cortical differentiation over hundreds of millions of years of evolution: related substrates can assume distinct duties. The analogy suggests a design question; it cannot supply a chip yield. Reusing one core design may lower verification and production costs. Whether it is cheapest must still be reckoned against a real process and workload.

## 7.4 The last centimetre of the learning loop

[Evidence status: design—the edge observation ring and central crystallization are partly implemented in software; see Chapter 9. Automatic distribution of rule packs back to the edge is not implemented.]

Observation should be close to the scene and approval should have an identifiable owner. Connecting them does not mean writing a statistical regularity straight into the next action. Candidate formation, review and release intervene. Between release and execution lies another check: the receiver must establish the identity of what it has received. Knowledge can then return to the place that furnished it without scattering the authority to decide.

**Field check | Follow a rule pack.** Trace the design: an unattended MCU collects observations, updates a fixed statistic in O(1) work per increment and reports it. The centre proposes a candidate from the regularity; following review at the crystallization gate it stores a version-fingerprinted, signed pack on the server disk. The projected return journey is distribution, verification and preload into instruction memory (IRAM) for execution. Changing packs can change a core’s role. Try a pack with an invalid signature, then a validly signed pack whose fingerprint does not match the target: neither should execute. This design path requires no GPU. It states acceptance conditions, not a successful automatic round trip.

## 7.5 An honest verdict: when silicon is due

Packaging belongs at the end. Verify the rule engine in software, then the learning loop, then delegation across nodes. Two questions remain. Has rule volume made scanning a bottleneck? Is the proportion of general, slotted rules high enough that combinatorial coverage actually pays off? The first asks whether there is work to divide; the second whether the work assigned to the cores will repay repeated use. A workload, not an architectural drawing, must answer both.

**Field check | A design review without a purchase order.** On the same request set, record scan cost as the software library grows. Group by proportion of general rules to distinguish actual reuse from the mere presence of slots; then determine whether latency lies in matching or in waiting for messages. This is a comparison to make, not a curve already obtained. If scanning is not the bottleneck, or composition has not paid off, a formation of MCUs over Modbus remains cheap, replaceable and open to revision. There is no need to etch a still-changing division of labour into silicon. The original provides no threshold for tape-out that has already been crossed.

## 7.6 The hardware side of the ledger

The unit of cost is not a card or a rule but a completed request at stated concurrency, deadline and quality. Avoiding an expensive path yields a saving; it does not settle the account. Equipment, power, cooling, labour and the follow-up on unfinished requests belong over the same denominator. In particular, power is not energy: the latter also depends on the time spent running.

**Field check | An account per hundred requests.** The original estimates from specification-scale figures: tens to hundreds of thousands of yuan per GPU card, kilowatt-class servers, machine-room cooling and operations; on the rule path, MCUs or low-end servers at a few to hundreds of yuan per node and watt-scale power, with unattended operation more plausible. This is not a measured ranking at equal concurrency. “95% intercepted” is a scenario: if 100 requests used to call the model once each and 95 now avoid it, that is 95 calls saved and 5 left. It is not a 95% reduction in total cost. Count the rule path’s time, retries after refusal and human review. The original image of kilowatt-hours spent on microwatt work cautions against using heavy equipment for a light job; the two figures are not readings one can divide. Leave the model its proper work, and leave the final division of costs to comparable deployment records.

---

第七章完。图纸可以先画，账须等证据到齐再结。
End of Chapter 7. A drawing may precede the evidence; a settled account may not.
