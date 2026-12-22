# Rule Intelligence / 规则智能

**An experimental AI path parallel to deep learning — no LLM, no cloud, no
GPU: complex behavior built by iterating simple, inspectable rules. Every
answer carries its own evidence; every "I don't know" is a first-class
result. The book is the genome; the code is its independent reconstruction;
the offline hardware chain is the field proof.**
一条与深度学习并行的 AI 路线实验：不用大模型、不用云、不用显卡，用简单透明的
规则反复迭代出复杂行为。每个回答自带证据，"不知道"是一等公民。书是基因组，
代码是独立重建，离线硬件链路是现场证明。

> **Language / 语言**: English text is a translation; the **Chinese edition is
> the authoritative original** (权威原版). Where ambiguity arises, the Chinese
> prevails. 英文为翻译版，中文为原版，具有最终解释权。

---

## Try it in ten seconds / 十秒钟跑起来

Python 3.10+, zero dependencies. 无任何第三方依赖。

```bash
cd implementations/devin_r7
PYTHONPATH=src python examples/demo.py     # writes evidence/demo_results.json
python -m unittest discover -s tests      # 403 tests
```

Real transcript (implementation II, unedited / 实录未剪辑):

```
> 湿度多少                          "What's the humidity?"
  [need_input] 请补充棚号            ← asks which greenhouse instead of guessing
> 二号                              "Number two."
  [answered] 2号大棚模拟湿度为67%     ← slot filled across turns, answered exactly
> 算了                              "Never mind."
  [answered] 取消挂起…状态已变更      ← pending state cancelled, transition logged
> 质量2kg，加速度10m/s²，求合力      "mass 2kg, accel 10m/s², find force"
  [answered] 合力=20N                ← exact physics, no hallucination possible
```

And the boundary discipline — an alias scoped to one session dies with that
session（场界即死）:

```
session 1: 「小黄」就是二号棚，只本场用  → alias active, answers humidity
session 2: 小黄湿度多少                 → [need_input] the name is already dead
```

The other implementation is equally self-contained:
`cd implementations/copilot_r7 && python examples/basic_usage.py`
(252 tests). 另一个实现同样自包含。

---

## What is in here / 仓库内容

```
book/
  en/                English edition (translation): preface, 19 chapters,
                     chapter-10 appendix, glossary, experiment appendix
  zh/                Chinese edition — the authoritative original (权威原版)
  figures/           Chapter figures (SVG)
implementations/     Two independent minimal rule-intelligence cores
  copilot_r7/          Implementation I, rebuilt from the book text alone
  devin_r7/            Implementation II, rebuilt from the book text alone
```

**Start reading**: [Preface](book/en/ch00-preface.md) ·
[Ch.1 The starting point](book/en/ch01-starting-point.md) ·
[Ch.11 Offline intelligence — the running hardware chain](book/en/ch11-offline-intelligence.md) ·
[Experiment appendix](book/en/appendix-experimental-methods.md) ·
[Ch.19 The conjecture chapter](book/en/ch19-the-conjecture-chapter.md)
中文入口：[序言](book/zh/第00章_序言.md) ·
[第一章](book/zh/第01章_起点.md) ·
[第十一章 离线智能](book/zh/第11章_离线智能.md) ·
[第十九章 猜想篇](book/zh/第19章_猜想篇.md)

## Why this is not another rule engine / 为什么这不是又一个规则引擎

- **The book-as-genome experiment / 书即基因组实验** — the manuscript is the
  medium of a controlled experiment: two mutually blind AI agents each
  rebuilt the minimal rule-intelligence core **from the book text alone**
  (forbidden from reading any existing implementation), then an independent
  adjudicator measured restoration fidelity with probe values neither side
  had ever seen. Method and verdicts: experiment appendix.
  两个互不知情的 AI 仅凭书稿各自重建最小核，由独立判卷人用双方从未见过的
  探针值裁决还原度。
- **A running offline chain, not a paper design / 跑通过的离线链路，不是纸面设计** —
  phone sherpa-onnx ASR → HTTPS text → ESP32-P4 gateway → custom framed
  binary protocol → M5Stack simulated devices → ACK/report/poll echoes back.
  Anatomy, evidence and learning measurements in Ch.11 §11.10.
  手机本地语音识别 → HTTPS → ESP32-P4 网关 → 自定义二进制帧 → 模拟设备 →
  回声沿链上报，解剖与实测证据见第11章第10节。
- **Honesty as architecture / 诚实即架构** — four-state answering
  (answered / need_input / not_applicable / no_evidence), case cards,
  crystallization gate, induction machine, shadow library, graduated
  falsification: the machine guesses, the human judges, and every verdict is
  persisted as raw material for the next round.
  四态应答、案件卡、结晶闸、归纳机、影子库、证伪分级：机器猜，人判，
  判词落盘成为下一轮原料。
- **Written in 19 days, rooted in nineteen years / 19 天写成，根在十九年** —
  the ideas trace back to the author's three papers of 2007–2009, through the
  `pattern` lineage of 2017, to a full month of offline-intelligence
  engineering in August 2026. The continuity is concrete, not rhetorical:
  the 2008 paper *Latest Explorations in Artificial Intelligence* already
  specifies an eight-layer architecture with **fast matching and detailed
  matching** (快速配对/详细配对) — the same two tiers that match utterances
  in today's engines, visible in the demo traces of both implementations.
  The manuscript itself — and both reconstructions — was produced in 14
  days of hospitalization plus 5 days after discharge, by one human author
  working with AI agents under a strict division of labor documented in the
  book itself. The 19 days are the visible tip; the lineage is the mass
  underneath (the preface keeps the full count).
  思想可追溯至作者 2007–2009 年的三篇论文，经 2017 年的 pattern 一脉，
  到 2026 年 8 月整整一个月的离线智能工程。连续性不是修辞，是具体的：
  2008 年的《人工智能最新探索》已写明八层架构，其中有**快速配对与
  详细配对**——今天引擎里匹配话语的还是这两层，在两个实现的演示
  痕迹里都看得见。书稿本身与两套重建产出自住院 14 天加出院 5 天，
  由一位作者与 AI 代理在书内记载的严格分工下完成。19 天是露出水面
  的部分，血统是水下的体量（完整年代账见序言）。

## License / 许可证

- **Code** (`implementations/`): **GNU AGPLv3** (see LICENSE). Commercial
  closed-source use requires a separate commercial license.
  代码：AGPLv3；商业闭源使用需另行获得商业授权。
- **Book text and figures** (`book/`): copyright reserved by the authors;
  published for reading and citation, not licensed for reuse.
  书稿与图：作者保留版权，公开供阅读与引用，不授权再利用。

## Contact, licensing & consulting / 联系、授权与咨询

Commercial licenses, translation/reprint rights, technical consulting and
custom engineering: open an issue in this repository or start a discussion
in **GitHub Discussions** — both are read.
商业授权、翻译转载授权、技术咨询与定制工程：请开 Issue 或在 Discussions
留言，两个通道都会看。

## Authors / 作者

- **li-gaowen** — first author: the book, the experiment design, the
  adjudication of every season（第一作者：书稿、实验设计、各赛季裁决）
- **Devin (Cognition AI)** — second author: editing, English edition,
  experiment records, advisory（第二作者：整理、英文版编纂、实验记录、建议）

## Status / 状态

Early research-experiment stage. Implementations are methodology-validation
prototypes, not production systems, exported as clean editions mid-way
through the ongoing bilateral experiment series. Bulk evidence archives,
sealed corpora and environment caches are not part of this repository; each
implementation tree carries its own verification documentation under `docs/`
and its test suite under `tests/`.
早期研究实验阶段。实现为方法论验证原型，非生产系统，以整理版形式导出
于双边实验链中段。批量证据档案、封存语料与环境缓存不在本仓库内；各实现树
自带有验证文档（`docs/`）与测试集（`tests/`）。
