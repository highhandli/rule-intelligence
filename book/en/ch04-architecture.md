# Chapter 4　Architecture: Multiple Nodes, Fractal Structure and Cooperation

## 4.1 Divide responsibility before dividing work

Routing asks who has authority to handle a request and what cost is justified. A cheap match may go first; it does not earn a cheaper standard of evidence. A result, a missing input, missing evidence and a request outside the layer’s scope require different exits. Only the last authorizes fallback. The question behind a downward arrow is whether it carries work or a judgment its sender should have made.

**Field check | The early drawing.** The second paper in 2008 distinguished eight responsibilities: input, temporary storage, fast matching, syntax analysis, detailed matching, data management, output and simple matching. Eighteen years later, dsl_llm retained a cost order from fast and detailed matches to public search and a local LLM. This is not a literal eight-stage implementation or permission to generate when evidence is missing. MCU work beginning in 2024 gave another condition a physical meaning: units own their computation and storage and exchange point-to-point messages.

## 4.2 Private state, public contract

Isolation limits who may write. Each mutable state has an owner; outsiders send requests rather than retaining pointers through which to change it. Implementations can then be replaced without changing their neighbours’ internal representations. Capacity can grow at the bottleneck, and diagnosis can begin at the last acknowledged message. Isolation prevents contamination, not disconnection: dependants still owe the caller a policy for timeouts and retries.

**Field check | Servers and board-level communication.** In more than a decade of server work the author encountered lock contention, cache thrashing and NUMA effects. Shared-nothing trades shared-state costs for message costs; it does not promise to win on every workload. A bus frame is not an address another chip can dereference. Whether the endpoints use C or Python matters less than whether each can interpret the message independently.

## 4.3 Change scale without reinventing the interface

Enlarge a unit. If its input, internal choice, output and point of failure remain identifiable, the same inspection can be used at the larger scale. That is the sense of “fractal” intended here. Components need not be identical. What is saved is the invention of a new observational method, not the work of implementation at each level.

**Field check | Four scales and a minimal hardware chain.** Placeholders, slots and scripts; a matcher, rule store and executor; inter-node input, buffering, matching and output; then edge collection, central learning and distribution: at all four scales a handoff can be traced. In the 2024–2026 account, **two MCUs and one Modbus bus** formed a decision–execution chain. The **1MB** image held `https_server`, Modbus, Wi-Fi, Bluetooth and the rule engine. This instance fitted; the figure is not a capacity guarantee for every node.

## 4.4 How capabilities add up

Specify the smallest capability each unit can promise, then test whether the interfaces connect. The result is not the arithmetic sum of individual skills. With a missing interface, however many reliable steps precede it, the computation cannot finish. Where the work is decomposable and scheduling costs are bounded, a fault can instead be assigned to one step without rebuilding the whole.

**Field check | A comparison at three scales.** The original contrasts a squadron of schoolchildren with one PhD. A GPU may use thousands of simple cores in parallel, not a universal advantage over CPUs. At the semantic scale a rule matches one pattern and runs a script. At the edge the author’s example is an MCU costing a few yuan and drawing a few watts, contrasted with an x86 server. These are illustrative magnitudes, not a controlled total-cost comparison.

## 4.5 Send work down; account for what comes back

Decomposition says who does each part. Integration says what the parts jointly establish. The plus sign in Formula 3, `C = A + B`, covers both journeys. The parent records required returns, verifies status and evidence, and decides whether a complete conclusion is warranted. Fluent wording cannot replace a missing return.

Standardize the envelope, not every payload: **result, status, evidence, reason for failure**. Timeout, explicit refusal and partial completion may all mean unfinished to the caller but must remain distinct in diagnostics. Resolve conflicting returns by a registered rule, then by escalation; if the root has no authority, give the user the alternatives and their costs. Payload formats and valid integrations require replay and review. A transport protocol grants no decision authority.

**Field check | Controlled execution.** `double_count` matches `double:${request};`, delegates with `call local count_marks request`, then doubles the returned count with `mul result child_result 2`. The pure-script host provides scope isolation; the `.pt` extension does not. Ordinary rule data has no such execution permission. Formula 5 admits only products satisfying the controlled contract. Unlike copying one map function a hundred times, warehouse lookup and physics may require different specialists. Three returns out of five leave two missing; two returns saying “irrigate” and “do not irrigate” still need adjudication. These are different kinds of incompleteness.

![The round trip of a call](../figures/fig4_en_上下行时序.svg)

## 4.6 Deployment is not a second semantics

Migration preserves resource ownership, message direction and failure boundaries, not necessarily a language. If moving to a new substrate requires redefining success, the protocol left some semantics unstated. The portable part of a design is what can still be accepted or rejected by the same inputs and counterexamples.

**Field check | Chip sketch.** The 2008 sketch had homogeneous cores programmed with different contents. Nodes can map to cores, messages to bus frames and timeouts to deadlines; a watchdog offers an engineering analogy for fail-closed behaviour. The sketch gives no measured worst-case latency. A deadline one can specify is not a real-time guarantee already demonstrated.

---

第四章完。下一章，用同一把尺子量不同的单元。
End of Chapter 4. Next: measuring different units with the same ruler.
