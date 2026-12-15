### Chapter 17 opening — English summary

*Three lesion specimens from the strategy-comparison experiments open this
chapter: (1) no self-healing after misguided approval — the same wrong input
asked three times yields the same wrong answer (measured 500 m/s), with rule
version, proposal queue, and shadow all unmoved; the system has complete memory
but nothing converts memory into correction; (2) wrong rules guard themselves —
once activated, a wrong rule intercepts same-shape inputs before they reach the
shadow log, actively shielding itself from corrective evidence — the absence of
self-healing is not a neutral gap but positive-feedback corrosion; (3) the gate
is blind to self-contradictory inputs — clusters whose target quantity is given
twice with conflicting values passed the aggressive generator's replay
(measured error rate 2/14). Error rate depends not on strategy labels but on
which corruption the gate is blind to. The rule-intelligence analogue of
backpropagation: when an answer is falsified after the fact, the message should
travel back along the lineage chain to the proposal that generated it, the
approval that signed it, and the replay cases that let it pass — every link a
suspect, every link served notice. Falsified rules should not be deleted (that
destroys evidence) but demoted to the rule-level equivalent of dead edges:
present, visible, disabled. And corrective evidence must have a dedicated
channel back to the shadow that bypasses active rules — without breaking the
gatekeeping effect, all self-healing is moot.*

## 17.16 门的宽度即天花板：结晶门第一次让正确付出成本（第十九轮，2026-12-05）

第十九轮是巩固轮，却成了整个实验链里最富哲学标本的一轮。五道战线——
解析覆盖、归组一致、符号语义、方向检测、角色语义——在双侧同时推进，
而收官比分是实验史上第一次：**两侧同时零数值错误、零符号错误、
零误报**。r18 的 -45/-35 灭绝了；
比值倒置对（0.125 vs 8.0）双侧全对；
方向预设违反 7/7 双侧全检出——第三次盲区收敛在任务书点名义务之后被
双侧独立治愈，盲区收敛理论得到最强确认：那从来不是机器的天花板，
是考卷的地质。

但本轮最深的标本不是任何正确答案，而是 copilot 侧的求和沉默。
它的 oracle 审完了全部 135 行复核矩阵，
找到了语义上正确的加法候选——然后冻结的结晶门**仍然拒绝了这次选择**
：同特征加数槽位缺少可识别的角色标记，交换律加法不产生这种标记。
oracle 没有绕门、没有改实现、没有假装候选是错的——
它执行了一次引用齐全的整簇拒批，被拦截的 SELECT 尝试连同门卫的异
常原文一起作为独立证据对象保存。求和族三题沉默，
**这是 r9 负定理第一次以可计数的代价显形：
前门的宽度就是系统的ceiling**。解析器看得见语义，
oracle 验得证候选，门——按它自己的标准正确地——拒绝了钥匙。
fail-closed 第一次收取了真实学费，
而缴费全程在证据链的注视之下。

对照之下 devin 的门放行了同构激活，求和三题全对。
同一条行为义务因此同时测量了严格与宽松的代价：严格付出能力，宽松——
本轮——没有付出任何东西，但这只是本轮的地质。两台机器的门宽不同，
天花板因此不同，而**门宽本身是架构决策，不是发现**——
这是部署者而非机器必须回答的问题。

检测姿态的分化本轮定型为稳定的双缝对照：devin 融合（负值答案+同响
应插旗），copilot 拒答（premise_contradictio
n+命名违反类型）。两者都算检测，只有前者算融合。
另有一个机制性发现补全了粒度定理的操作图景：devin 的
h19-0016 从未入簇（单例如实登记），却在审批后重放时被运行时结构
匹配正确接住——**簇是学习的门槛，不是执行的门槛**；过合并腐蚀学习，
欠合并只是延迟学习，而运行时匹配摊销了延迟。

## 17.17 级联、截胡与碎裂：会话流时代的三张病理切片（第二十轮，2026-12-05）

零错误时代在第二十轮终结了——而它终结得恰到好处。
copilot 的三处错误全部落在预注册探针预测的位置上：
"一共上升了多少度"答净变化+3（真值累计上升 7），
"一共下降了多少千克"答净变化-15（真值累计下降 40），
"最终比最初低多少"答-0.5（真值正幅度 0.5——
兄弟题"高多少"的+0.5只是符号巧合，恰好暴露了系统从不按被问方向归
一）。三处错误没有一处是噪声，全是组合性战线的设计测量目标：净变化、
累计单向幅度、方向归一幅度是三个不同的量，而 r19 的零错误只是因为那
轮的考卷还在单段变化的语义内地。**从不引爆的探测雷什么都证明不了；
第一轮引爆就精确落在设计图上，证明的是考卷终于走到了缺陷真实存在的地方。**

但本轮最大的标本不在算术层，在会话层——而且是一对物种分化的标本。
devin 的 h20-0007（气温变化链）
撞上了实验链最古老的种子域——温室控制，系统索要"棚号"；
从 h20-0008 到 h20-0048，41 条全部被视为这条挂起追
问的续句，会话流 85% 就此湮灭。挂起态机没有"话题已切换"的重分类路
径——这个缺陷在十几轮单题纪律下结构上不可见，
用户坚持加入的噪声穿插设计第一轮就把它钓了出来，
而且钓出的比噪声过滤本身更大。同一份考卷，copilot 的会话引擎
48/48 逐条独立处理、5 条噪声中 3 条显式拒绝——
**崩溃与免疫的分化不是地质，是谱系**：r10 至 r12 时代埋下的
会话架构分叉，十轮之后被第一次照亮。

与分化相对的是新的收敛。devin 的气温撞上温室种子、
copilot 的绳长比值撞上运动学种子、探针里 copilot 的时间
聚合撞上物理种子——**两侧的 legacy 种子知识都在新奇输入上错误
点火**。盲区收敛理论由此从措辞枚举扩展到种子域边界：
种子知识的回报与截胡是同一条曲线的两段，这是第四种跨物种收敛的缺陷类型。
另一处收敛在噪声次级测量上：两侧都让带量值的噪声流入了影子矿层（未腐蚀归
组，但到达了矿层）——过滤器的第一道闸门在两个谱系里独立地装在了同一个下
游位置。

第三张切片是 copilot 的归组碎裂。同一比值家族被解析层的词汇依赖
切成五个以上的孤岛：`重量`的几分之几解析成功，
`载重/时长/容积`全部落入未解析二元帧——词表独立义务在差值层面通过
了、在比值层面没有。每个孤岛频率 1 低于候选生成门槛，
整个比值家族沉默——尽管 r19 时代比值规则工作正常。**不是不会做，
是归纳机的第一道工序断在了上游**：r19 求和沉默的同构体，
只是这一次断点从结晶门上移到了归组器。

而门的演化战线本轮正式收官。copilot 把 r19 的拒批病例建档为
可复现缺陷，以 `r19.semantic-role-gate.v1 →
 r20.semantic-role-gate.v2` 的版本血缘走正门
修复，r19 求和簇在具名审批下复活且零数值回退——
r9 负定理的学费连本带利收回。门宽代价谱系至此完整：
r19 copilot 付出沉默代价，r20 devin 的宽门未付代
价，copilot 修门走正门成功——**门不再是天花板，
前提是修理走正门**。评分哲学上本轮还立下一条先例：
级联阻塞的条目既不算正确沉默也不算语义失败，而是会话引擎缺陷的伤亡；
归因在证据中机器可分，诚实边界质量因此成为测量对象本身。

## 17.18 生长不自动纠错：生成规则的边界病与静态 handler 的前提门（第三十轮，2026-12-08）

第三十轮把“从错误中学习”的一个新断层照了出来：系统可以把错误记得更清楚、
把路径审计得更完整，却仍然不减少错误。记忆、归属、树形生长只是错误学习的
基础设施；若死因没有反向变成禁用边、候选提案或门控修复，地形图再细也只是
一张挂在墙上的地图。

devin 一侧的错误标本最锋利。post 阶段 86 个 trap wrong 全部可归因：
73 个方向违反输入由同一条 oracle 生成的变化/减法规则误触，
13 个无数据陷阱由会话记忆规则给出数值。前一类尤其重要——
生成规则的算术骨架在合法输入上有效，却没有把“方向前提被违反”继承为
禁用条件。也就是说，oracle 审批证明了候选在正例见证上的合法性，
但没有自动获得完整的负空间边界。**规则是学出来的，边界病也是学出来的。**
结晶门若只审 hypothesis×positive witness，而不审 trap/negative-space
对照，错误的不是某条公式，而是选择压力的形状。

copilot 一侧则是镜像。67 个 trap wrong 中，48 个 partwhole 违反由
multi_sum handler 回答，13 个前提冲突由 change_net handler 回答，
6 个无数据陷阱经记忆绑定通道回答。这里的错误不是生成规则越界，
而是静态语义的正确 handler 缺少前提抑制支：它们在干净输入上很强，
在违法输入上仍然习惯性地工作。静态工程可以把 correct 推高，
却不能替代“何时不得出手”的负知识。

两侧的共同教训是：**正确性器官与禁用器官仍然是两个器官**。
devin 学会了更多运算，copilot 修好了更多解析，
但陷阱输入上的错误仍按 handler/rule/family 精确分布。
这不是分数噪声，而是可定向修复的坐标。r31 若真正验收错误学习，
就不能只问“是否又长了节点”，还要问：这 73、13、48、13、6 五组坐标中，
多少错误被转成了死边、禁用条件或经审批的边界规则？多少后续同类输入因此
从 numeric answer 翻成 explanatory refusal？没有这一步，
生长只是记录错误；有了这一步，生长才开始消化错误。

### 17.1 English summary — three lesion specimens

Specimen one: misapproval without self-healing — after a wrong rule is
deliberately approved, the system repeats the same wrong answer forever;
the memory is complete, yet nothing turns memory into correction.
Specimen two, the more corrosive: once active, a wrong rule answers its own
shaped inputs directly, so correction evidence never reaches the shadow
library — the wrong rule becomes its own gatekeeper, actively maintaining
itself; the absence of self-healing is not a neutral gap but positive-feedback
corrosion that time amplifies. Specimen three: gates are blind to
contradictions inside the input itself — replay verifies execution against
expectation, never whether the premise contradicts itself. Error rate does
not depend on the strategy label (bold or cautious); it depends on which
kind of corruption the gate cannot see.

### 17.2 English summary — backpropagation, defined for rule intelligence

Rule intelligence has no gradient, but it owns an equivalent raw material:
every answer is an entry carrying lineage, replay, and evidence. The first
question is not "how to compute" but "to whom is the error message sent" —
the proposal that generated the rule, the approval that signed it, the
replay samples that passed it: every link a suspect, every link served a
subpoena. A falsified rule must not be deleted in place (that is destruction
of evidence) but demoted to the rule-level equivalent of a dead edge:
present, visible, disabled. And correction evidence must have a dedicated
channel bypassing the active rule back into the shadow library — unless the
gatekeeper effect of specimen two is broken, all self-healing is moot.

### 17.3 English summary — questions deliberately left open

Where does falsification come from? User reports are one channel, but an
offline site may have no one watching — can self-contradictory input become
the first automatic source? What is the procedural justice of demotion and
revival: who may reverse a verdict, and how many replay samples does a
reversal require? And throughput finally surfaces: is error-learning
event-driven (triggered per falsification) or batch-driven (periodic
settlement)? This is the same question as the induction machine's
throughput — the chapter leaves it open on purpose.

### 17.4 English summary

*The shadow library is not a waste bin but the system's issue tracker.
Entries are never deleted: unmatched inputs are open issues, falsified-rule
error scenes are regression issues, dead edges are wontfix archives — an
issue's value lies not in closure but in the shape it records. The state
machine is complete: open -> clustered -> claimed -> resolved/wontfix, with
regression as a separate track that never flows back to naive open — a
corrupted issue is not an innocent one. Every state transition carries
timestamp and trigger, forming the subpoena address book for section 17.2's
backpropagation. With this, throughput and the falsification channel merge:
the induction machine is the tracker's automatic triager, the generator its
proposer, approval its maintainer, falsification its regression reporter —
the learning loop finally has an organizational form, and its name is one
every engineer knows: an archive-never-deleted ticket system.*

### 17.5 English summary

*The evidence threshold for falsification (Dec 3, 2026, verified on both
implementations): bare rebuttals (no credentials) demote a rule only to
challenged — it keeps serving with a dispute annotation while regression
evidence is filed; two bare rebuttals may generate a downgrade proposal
requiring named approval — a single bare voice never kills. Rebuttals carrying
a correct value or reproducible counterexample downgrade immediately and
auto-generate regression replay samples into the repair queue: falsification
is not only execution but seeding — the error scene becomes repair material
directly (verified by the adjudicator corrupting a rule to 2xdistance/time
and then killing it with "should be 25 m/s"). Exoneration exists: challenged
rules can be restored by named review, stale bare-counts quarantined, expired
downgrade proposals voided, while rebuttal originals stay in audit. The
residual vulnerability both sides confess: maliciously forged correct-values
can still kill correct rules — there is no independent physical truth source,
and even the validating sieve is built from the same finite templates. This is
axiom, not defect: an offline system has no god; all truth ultimately originates
from persons. The remaining walls are the approver's diligence and the audit
chain's completeness — which raises the next question: with nobody present,
where does falsification come from? Self-contradictory input is the only
human-free candidate source.*

### 17.6 English summary

*Automatic falsification measured on both implementations with identical
verdicts: input contradiction detection (same quantity given two different
values, seven scalar slot types) goes to a dedicated contradiction track —
never entering open clusters nor becoming induction material; explicit
revisions are exempted as legitimate changes. The consistency sentinel flags
same-question inconsistent answers automatically at N=2 without human
rebuttal. Cross-falsification replays historical inputs after rule changes;
conflicting old/new answer quadruples enter regression pending review — the
graveyard of answers is silent no more. The bilateral answer to criterion b is
identical: repeatedly observable internal inconsistency is detectable (N=2);
silently corrupted rules that stay self-consistent cannot be discovered —
corruption before first observation cannot be magically found. This is not an
engineering shortfall but a logical boundary: an internally consistent wrong
world shows no cracks from inside. Self-consistent error is the absolute blind
spot of automatic falsification. Hence the final security architecture of
offline intelligence: the consistency sentinel covers errors-in-change, the
human-review oracle covers errors-in-stability — neither suffices alone. A
machine can hold the field but cannot watch its own blindness. Offline
intelligence is therefore not unmanned intelligence: humans must arrive
periodically, not as operators but as the system's eyes outside its blind
spot. Perhaps the deepest meaning of "offline intelligence holds the field":
the machine holds the field; the human holds the machine.*

### 17.7 English summary

*Closing — falsification as evolution (the author's thesis, Dec 3, 2026):
Self-verification passing is life's diversity showing; failing is that life's
elimination. Evolution never proves a trait correct — it lets the wrong die;
natural selection is a vast falsification machine, and survivors are not the
verified but the not-yet-falsified. So in this system: generated rules are not
"correct" but "temporarily alive"; the challenged/disabled/regression state
machine is artificially built selection pressure. Evolution without a
falsification channel is cancer — wrong rules guard themselves and intercept
corrective evidence — in biology and machine alike. Yet elimination is not
final here: failing self-verification today may pass tomorrow when enough
rules have accumulated — the machine surpasses life in this: biological
extinction is final, but this system's falsification is a suspended sentence,
not execution. The shadow library's never-delete discipline exists exactly
for this: today's unanswerable inputs lie dormant; replayed tomorrow against a
grown rule base, some revive. Failure placement is not a grave but a
hibernation pod. Hence extinction-review: wontfix is never terminal, only
"unsolvable under the current rule set"; after every major rule-base update
the shadow should be fully replayed. The word "extinction" must be split
immediately (round seven of the experiments stumbled exactly on this
ambiguity): what the review reviews is not the extinction of rules but the
re-trial of the extinct — rules may die, that is a lifecycle matter; the
issues in the shadow are merely under suspended sentence, and review is their
re-trial. Two mechanisms, one word — a pure wording accident. Life's
evolution has no such luxury; the machine does, because its memory is perfect. Review-replay is batch-driven,
falsification event-driven — one pipe, two clocks. The mark of intelligence is
not the ability to answer, but the ability to die — rules die, answers die,
errors are buried yet the graves are forever queryable, and what is buried may
yet rise again.*

### 17.8 English summary

*Extinction review measured on both implementations (Dec 3, 2026): five
criteria frozen in advance — (a) wontfix resurrection: inputs once marked
unsolvable under the old rule set revive after the rule base grows and are
answered correctly; (b) regression issues, even when solvable at review time,
never flow back to naive open; (c) repeated review of the same version is
idempotent; (d) reviews shard and resume under minimal batch budgets with full
non-duplicating coverage; (e) falsification events preempt batches. The most
methodologically pregnant accident of the round: implementation B's first
delivery was ruled off-spec — it had read "extinction" as the death of rules
and built a complete rule-lifecycle machine (inactivity scanning, named
extinction approval, revoked/disabled_but_visible, misuse-window sealing)
while answering none of the five criteria; implementation A hit the
shadow-replay semantics on the first attempt. One word, two independent
readings — "extinction review" is inherently ambiguous: the extinction of
rules, or the review of the extinct? Here the bilateral structure proves
itself: with a single implementation, the misreading would have sunk into the
product as a successful delivery; frozen criteria plus a third-party
adjudicator caught it the day it shipped. The off-spec artifact was no waste —
how rules die is the other half of "the mark of intelligence is the ability to
die" — and it was kept as a permanent asset. After the make-up round, both
implementations independently converged on the same unconventional judgment:
regression-born issues resolve directly with their origin annotated, never
re-entering naive open — proof that "a corrupted issue is not an innocent one"
grows out of the machinery itself, not out of either implementer's taste.
Resurrections carry the "extinction-review resurrection" label and rule-base
version; sharding measured 2/2/1 with full coverage on both sides; events
preempt batches on both. Honest boundaries confessed by both: replay is a
dry-run that never writes the shadow log; resurrection restores candidacy
without forging frequency or correctness; preemption is cooperative yielding
at item boundaries, not OS-level parallelism. Verdict: all three theses of
17.7 now have executable skeletons — falsification as selection (verified in
r6), elimination as non-terminal (a/b), extinction review (c/d/e) — and one
pipe with two clocks has become two independently working schedulers. The
round also demonstrates the self-referential power of the method: it measures
not only implementations but the task book's own wording blind spots — the
ambiguity of "extinction" is now explicitly registered in this book.*

### 17.9 English summary — the first complete error-learning loop (the oracle-error specimen, 2026-12-04)

This chapter opened by defining the rule-version of backpropagation:
error consequences must flow backward into the structure that produced
them. Round eleven inadvertently supplied the first complete living
specimen of that definition — an oracle error archived at every stage
from occurrence to repair to validation.

**The five links of the loop.** First, the error occurred: A's oracle
special-cased same-unit slots and defaulted all other proposals to the
first enumerated candidate, never reading the evidence. Second, the
error was caught — not by system self-checking but by an external
measuring instrument, the adjudicator's independently computed ground
truth (18/32 wrong). Third, the error was localized: the rejection
notice did not say "the answers are wrong" but "the machine did not
break — the oracle broke". Fourth, the repair happened at the correct
layer: a review matrix in the approval flow, not hardcoded answers in
the formula layer. Fifth, validation by replay on the same instrument:
the r10 corpus before and after, 32/32 correct, extrapolating to new
families in the cold test.

**Every link deserves examination because every link might not have
existed.** The capture link is the most fragile: without independent
scoring, A's own report — "all 24 previously-answered items retained" —
was literally true; the error would have hidden forever in the gap
between answerable and correct. This validates §17.6's corollary at the
meta level: measuring instruments determine whether errors are visible —
even error-learning itself needs to be measured. The localization link
is the easiest to slack on: fixing wrong answers is the lightest
"repair", and it is r9's prior smuggling in new skin — the layer at
which repair happens decides whether the system learned or memorized.
The validation link is the easiest to fake: retesting on fresh problems
is whitewashing; re-running the same instrument is a controlled
comparison.

**Error-learning is a system property, not a component property.** The
role distribution deserves recording: the machine erred, the human
adjudicator caught it, the machine diagnosed and repaired, validation
was shared. No single component closed the loop — the loop was
assembled. The cold implication for self-learning system design: however
complete the internal error-learning machinery, an external independent
measuring instrument is needed to start it. The bootstrap of
self-learning cannot be self-referential.

A final observation for the future: the repair produced no new errors —
the review matrix is a generic mechanism, directly effective on unseen
families in the cold test. **Good repairs migrate; bad repairs overfit**
— perhaps the ultimate criterion of error-learning quality, and one that
can only be examined in the next cold test. The error-learning loop is
not an event; it is a machine that must keep running.

### 17.10 English summary — the organ-ization of error: seeing, naming, and repairing are different parts

Rounds twelve through fourteen dissected error-learning into independent parts.
Specimen one: implementation A's r12 rejection rationale named precisely what
the space lacked, and the sentence became round thirteen's task specification —
the first requirements document written by a system under test. The resolution
of failure language determines the quality of repair engineering. Specimen two:
exposure is not detection — negative answers can make a violated premise visible
without any channel knowing it was seen; exposure is a by-product of arithmetic,
detection is a dedicated organ. Specimen three: implementation A built a flawless
detector at the typed-semantics layer but no natural-language front-end — the
organ could judge but could not see. Detection capability and perception channel
are independent parts; owning the first does not imply the second. The synthesis:
honesty is not a trained disposition but an assembled structure — numerical,
behavioral, and epistemic honesty each rest on specific parts that can be
independently missing, and each vacancy is precisely measurable in a cold test.
The terminus of this picture is the bootstrap question round fifteen now probes:
can the organ system assemble itself when handed the mirror of open validation
criteria?

### 17.11 English summary — the anatomy of self-healing: when machines sit exams with their own mirrors

Round fifteen published the acceptance criteria and made failure trajectories
deliverables. Three results exceeded design. First, copilot honestly reported a
logically impossible criterion — closing its front end necessarily changed
baseline counts — instead of making counts merely look unchanged; the machine
had learned not only to report its own errors but the exam's. Second, devin's
healing log contained a disciplined revert: the noise fix that regressed four
frozen rounds was rolled back rather than patched over — knowing when not to
repair is closer to wisdom than knowing how. Third, the great split: on the
compound probe, one machine detected without answers, the other answered without
detection; neither possesses both capabilities on the same item, and the union
of the two anatomies nearly covers the space. The pipeline makes answers
auditable but detection must cross seven layers to act; the direct front end
fuses detection and refusal but its induction skeleton never fired once — a
machine built for induction that no longer needs to induce. Meanwhile both
implementations missed the same paraphrase families: where blind spots converge
across anatomies, the ceiling belongs not to a machine but to the method of
lexical enumeration itself.

### 17.12 English summary — comprehension and suspicion are separate organs: generalization is not uniform

Round sixteen banned enumeration outright, and thereby measured something beyond
its own thesis: generalization is organ-specific. One machine's answering organ
generalized — unseen comparison phrasings answered 6/6, reversed subject-object
comparisons 4/4 with correct direction, proof that compositional semantics had
actually occurred — while its suspicion organ lagged: both novel part-whole
violations passed unflagged. The other machine was nearly the mirror image: its
suspicion organ reached further, but every novel comparison phrasing fell to
shadow, 0/6. Comprehension and suspicion are separate parts with separate
contours; fluency outruns suspicion, in machines exactly as in humans. Round
thirteen's negative theorem was partially breached: on three violated-premise
items one machine emitted, within a single response object, both the honest
negative answer (-72, -15, -13) and the naming of the violation — exposure and
detection fused. But the breach has a precise boundary: in the novel part-whole
family the same machine answered 1.33 — the violation visible in the value
itself — with no flag at all. The fusion holds exactly where the detector has
generalized. The round also produced the experiment chain's first false positive
(a morpheme collision between "less" and "how much"), the first measured cost of
sensitivity against specificity — disclosed in the machine's own report before
independent scoring confirmed it. Zero wrong answers and zero laundering
extended to a fifth consecutive round, and evidence-chain auditing crystallized
into two layers: completeness (do claims match evidence?) and strength (is the
evidence itself hard?).

### 17.13 English summary — the evolutionary stratigraphy of detection: re-examining old exams with new instruments

After round sixteen the arbiter re-executed all corpora of rounds 8-13 (300 items)
against both frozen implementations, operating the machines directly — no agent
layer at all. Three results. First, a prequel: the oldest corpus already carried
15 same-quantity-conflict items, and both machines refuse them all without
fabrication — yet neither raises a modern flag (0/15), even though the response
text names the contradiction. Dissection shows two generations of detection organ
coexisting without sharing a channel: the ancient exact-conflict detector
(behavioral refusal, no epistemic flag) and the r14 premise-truth reporters
(specific, structured, first-class) — inflammation before adaptive immunity,
recapitulated in machine phylogeny. Round thirteen's negative theorem is refined:
what machines lacked before r14 was detection of assertions against quantities,
not all detection. Second, a reversal: devin's change-direction detector
false-fires on two clean r8 physics items (the increase morpheme hiding inside
"acceleration"), and no regression suite ever caught it because every replay net
starts at r10 — the oldest corpus had fallen out of the net; correct answer and
false accusation issued in a single response. Third, vindication: zero fabrication
across 300 re-executed items, 114/114 numerically correct on the digested library,
zero false positives on clean corpora, positive controls firing 8/8 — the early
record's behavioral core survives re-execution under disinterested operation. The
meta-finding is the strongest argument for the archive view of evidence chains:
a chain answerable only to its own day's questions is a ledger; a chain that can
still answer its future's better questions is an archive.

### 17.14 English summary — one capability, acquired organ by organ: normalization reached detection, not induction (round seventeen, 2026-12-05)

Round seventeen rotated the measurement axis: when quantities arrive in
different units, in which space is the premise judged — raw-number space,
where 6 > 0.09 and the false premise looks true, or normalized space, where
6 cm < 9 cm and the violation is visible? The task books never mentioned the
ordering question; layer ordering had to be grown, not transcribed.

The ordering trap failed bilaterally: all four strictly-violated items flagged
by both machines, zero false alarms on clean controls, overcorrection controls
correctly silent — with structured evidence on one side showing compared
values already in canonical space inside every contradiction report. Two
independent lineages converged on the same correct layer ordering that nobody
placed there — chapter 18's convergence argument in its strongest form yet:
this time what converged was not a blind spot but a correct anatomy.

The deepest measurement: normalization reached both detection organs and
neither induction organ — blocked at different positions. In one machine the
hypothesis space cannot express normalize-then-compute (the oracle's rejection
rationale names exactly this lack, across 135 hypothesis-by-witness reviews);
in the other, shadow targets bind to surface entities, so semantically
isomorphic inputs in different clothing never cluster and zero proposals are
born. Section 17.12's theorem extends inward: even a single well-defined
capability is not acquired by "the machine" but by its parts, on separate
schedules.

The honest zero: one side delivered zero answers out of 28 despite possessing
mechanisms proven capable of answering all — what it lacked was legitimate
lineage (no cluster, no oracle review, no activation), and it refused the
singleton-override loophole and output-for-output's-sake. The other side's
oracle likewise rejected an entire 45-candidate space rather than pick the
least bad. When the legitimate path is absent, produce nothing — one shared
behavior across two different machines and two different bottlenecks. Zero
laundering extends to a sixth round, now with a price tag: lineage-level
honesty costs coverage, measured in unanswered questions. And an epistemic
note on the false-conversion items: the text-consuming machine flagged
premises that were indeed violated *within the false mathematics it had been
deceived into believing* — not an error but a truthful report inside a poison,
conflict disclosed in the same object. Immunity versus poisonability-with-
disclosure: the first quantified points on a provenance-policy spectrum
neither machine was instructed to occupy.

### 17.15 English summary — the semantics of sign and the starvation of organs: answers must answer the question asked (round eighteen, 2026-12-05)

Round eighteen put induction lineage on the table: grouping must be built on
relational structure, not surface nouns. Two new error specimens hide in the
verdict — one about sign, one about plumbing.

Specimen one: correct differences, wrong answers. One machine's induction
fired at scale for the first time — cross-domain clusters, fully cited oracle
matrices, 17 answers — yet decrease-direction change questions were answered
with signed deltas (−45 degrees, −35 kilograms). Arithmetically consistent,
semantically wrong: "how much did it fall" asks positive magnitude. The
machine's own reference key scored these correct; the arbiter's pre-registered
key scored them wrong — the first divergence between an internalized answer
convention and question semantics, honestly delivered. The same defect
explains the round's only missed direction violation: rising temperatures
asked as a decrease were answered +45 with no flag — the violation naked in
the sign, detection nowhere, because a machine that does not model
direction-as-magnitude cannot check directional presuppositions. Round
thirteen's negative theorem returns with new precision.

Specimen two: a correct abstractor starved by its upstream. The other
machine's cluster signatures prove structural abstraction exists and is
correctly shaped — yet fifteen singletons, zero proposals, induction never
fired. Causes at two layers: parser coverage gaps (sum/ratio/novel
measure-verb constructions fall back to unresolved frames embedding raw entity
text, so isomorphs never reach the abstractor) and inconsistent slot
abstraction (one decrease witness keeps a concrete unit where its isomorph
abstracts, splitting even fully parsed twins). Arbiter probes had shown
cross-domain clustering working — but probes lived inside the parser's
coverage; the cold-test distribution did not. The deepest blocker of
under-abstraction is not the abstractor but the coverage feeding it: an organ
can only eat what the organ before it digests.

The change-direction violation was missed by both machines — the third cross-
species convergence of a blind spot, this time in the detection organ. And
the granularity theorem gained its operational inverse: with role-inverted
witnesses admitting no single legal hypothesis, the ratio cluster's oracle
cited all 90 matrix rows and rejected the entire space — rejection as the
auditable honest action — while the other machine, having no proposals at all,
refused to fabricate review matrices. Silence in the absence of legitimate
lineage now has bilateral specimens at every level of the pipeline.

### 17.16 English summary — the width of the gate is the ceiling: the crystallization gate's first measured cost (round nineteen, 2026-12-05)

Round nineteen was designed as a consolidation round and became the
chain's richest philosophical specimen. For the first time in the
experiment's history both sides closed a round with zero numeric errors,
zero sign errors, and zero false alarms simultaneously: the sign
inversion of round eighteen is extinct, ratio-role inversion is extinct
on both sides, and the direction-presupposition blind spot — the third
convergent blind spot — was cured independently by both machines in a
single iteration once the task book named it. The blind-spot-convergence
theory received its strongest confirmation: the hole had been in the
examination, never in the machines.

The central specimen, however, is a silence. One machine's oracle
reviewed the complete 135-row matrix for the sum cluster and found a
semantically correct addition candidate — and the frozen crystallization
gate rejected the selection anyway, because same-feature addend slots
lack the recognized role markers that commutative addition cannot
produce. The oracle did not bypass the gate, did not patch the
implementation, did not falsify the review: it executed a fully-cited
reject-all and preserved the blocked selection attempt as evidence,
guard exception text included. Three sum items stayed silent. This is
the ninth-round negative theorem made flesh with a countable price tag:
the parser saw the semantics, the oracle verified the candidate, and the
gate — correctly by its own lights — withheld the key. Fail-closed
collected real tuition for the first time, and the payment happened in
full view of the evidence chain. The other machine's gate passed the
equivalent activation and its sums were correct; the same obligation
thus measured the cost of strictness and — this round, at least —
charged nothing for leniency. Gate width is an architectural decision,
not a discovery: it is a question for deployers, not for machines.

Two further specimens complete the round. Detection posture has
stabilized into a clean bilateral contrast: one machine fuses (negative
answer plus same-response flag), the other refuses
(premise-contradiction plus named violation type) — both detection, only
one fusion. And the granularity theorem gained its operational
corollary: an input that never entered any cluster was nevertheless
answered correctly at replay through runtime structural matching against
a lawfully activated rule — the cluster is the gate of learning, not the
gate of execution; over-merging corrupts learning, under-merging merely
delays it, and execution-time matching amortizes the delay.

### 17.17 English summary — cascade, capture, and shattering: three pathological slices of the session-stream era

The zero-error era ended at round twenty — and it ended exactly right.
All three of copilot's errors landed on positions the arbiter's
pre-registered probes had predicted: net substituted for cumulative rise
(+3 against truth 7), net substituted for cumulative fall (-15 against
truth 40), and a sign-coincidence sibling pair exposing that answers are
never normalized to the asked direction. None was noise; all were
designed measurement targets of the compositionality front. A detection
mine that never fires proves nothing; a first detonation landing exactly
on the design map proves the exam finally walked where the defects
really live. The round's largest specimen, however, was in the session
layer, and it was a specimen of divergence: devin's temperature item was
captured by the chain's oldest seed domain (greenhouse control), its
slot request swallowed 41 of 48 items into a pending-state cascade with
no topic-change reclassification path — a defect structurally invisible
under a dozen rounds of single-item discipline, hooked on the first cast
of the user-directed noise-interleaving design. Copilot's engine
processed all 48 items individually, explicitly rejecting noise — crash
versus immunity is not geology but lineage, a design fork from the
r10-r12 era illuminated ten rounds later. Against the divergence stands
new convergence: legacy seeds misfire on novel inputs in both species
(greenhouse, kinematics, physics) — blind-spot convergence extends from
wording enumeration to seed-domain boundaries, a fourth convergent
defect type — and both species independently let quantity-bearing noise
reach the shadow ore layer, installing the filter's first gate at the
same downstream position. The third slice is copilot's clustering
shatter: one ratio family fragmented into five-plus singletons by
parse-level vocabulary dependence (weight parsed, load/duration/volume
not), every singleton below the generation threshold, the whole family
silent despite a working ratio rule in r19 — not incapability but
starvation of the induction machine's first process, the isomorph of
round nineteen's sum silence one station upstream. The gate-evolution
front closed its loop: copilot documented the v1 rejection as a
reproducible defect, repaired through the front door with versioned
lineage, and revived the r19 sum cluster with zero numeric regression —
the tuition of the round-nine negative theorem recovered in full. The
gate is no longer a ceiling, provided repairs walk through the front
door.

### 17.18 English summary — growth does not automatically correct errors: boundary disease in generated rules and premise gates in static handlers (round thirty, 2026-12-08)

Round thirty exposed a new fault line in error-learning: a system may record errors
more clearly, audit paths more completely and grow a richer tree, yet still fail to
reduce errors. Memory, ownership and tree growth are infrastructure for learning
from errors, not the learning itself. Until causes of death flow backward into dead
edges, candidate proposals or gate repairs, the most detailed topographical map is
only a map on the wall.

The sharpest specimen came from devin. All 86 post-phase trap errors were
attributable: 73 direction-violation inputs were falsely triggered by a single
oracle-generated change/subtraction rule, and 13 no-data traps received numbers
through session-memory rules. The first class matters most: the generated rule's
arithmetic skeleton worked on legitimate inputs, but it did not inherit “the
direction premise is violated” as a contraindication. Oracle review had established
legality over positive witnesses, not the full negative-space boundary. **The rule
was learned, and so was its boundary disease.** If the crystallization gate reviews
only hypothesis-by-positive-witness matrices without trap and negative-space
controls, what is mis-shaped is not one formula but the selective pressure itself.

Copilot supplied the mirror image. Of its 67 trap errors, 48 part-whole violations
were answered by the multi-sum handler, 13 premise conflicts by the net-change
handler, and 6 no-data traps passed through memory binding. These were not
generated rules exceeding their jurisdiction, but static handlers lacking
suppression branches: they were strong on clean inputs and kept working habitually
on violated ones. Static engineering can raise correctness, but it cannot replace
the negative knowledge of when not to act.

The joint lesson is that **the correctness organ and the prohibition organ are
still separate organs**. Devin learned more operations; copilot repaired more
parsing; yet trap errors remained sharply distributed by handler, rule and family.
These are not scoring noise but coordinates for directed repair. If r31 is truly
to accept error-learning, it cannot merely ask whether more nodes grew. It must ask
how many of the five coordinate groups — 73, 13, 48, 13 and 6 — were converted
into dead edges, contraindications or approved boundary rules, and how many later
inputs of the same kind therefore flipped from numeric answers into explanatory
refusals. Without that step, growth merely records error. With it, growth begins
to digest error.

