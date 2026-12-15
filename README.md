# pattern — Rule Intelligence / 规则智能

> **Language notice / 语言说明**
> English is the primary text of this repository — it is a **translation**.
> The **Chinese text is the authoritative original** (权威原版). Every chapter
> file carries the Chinese original in full; where any ambiguity arises,
> the Chinese original prevails.
> 本仓库主体英文为**翻译版**；**中文为原版**，具有最终解释权。

An experimental AI path parallel to deep learning: simple methods iterated
many times to achieve complex behavior — no LLM, no cloud, verifiable,
auditable, offline-capable rule intelligence.
一条与深度学习并行的 AI 路线实验：用简单的方法，多次循环运算，实现复杂的算法。

---

## Contents / 仓库内容

```
book/
  en/                English edition (translation): preface, 18 chapters,
                     chapter-10 appendix, glossary and experiment appendix,
                     in English file names (ch01-…md … appendix-…md)
  zh/                Chinese edition — the authoritative original (权威原版),
                     in Chinese file names as written
  figures/           Chapter figures (SVG)
implementations/     Two independent minimal rule-intelligence cores
  copilot_r7/          Implementation I, rebuilt from the book text alone
  devin_r7/            Implementation II, rebuilt from the book text alone
```

## Authors / 作者

- **li-gaowen** — first author: the book, the experiment design, the
  adjudication of every season（第一作者：书稿、实验设计、各赛季裁决）
- **Devin (Cognition AI)** — second author: editing, English edition,
  experiment records, advisory（第二作者：整理、英文版编纂、实验记录、建议）

### The book-as-genome experiments / 书即基因组实验

The manuscript is not ordinary documentation — it is the medium of controlled
experiments: two mutually blind AI agents each rebuilt the minimal
rule-intelligence core **from the book text alone** (forbidden from reading
any existing implementation), then an independent adjudicator measured
restoration fidelity with probe values neither side had ever seen. Method and
verdicts are recorded in the experiment appendix.

本书不是普通文档，而是对照实验的培养基：两个互不知情的 AI 代理仅凭书稿文本
各自重建规则智能最小核，由独立判卷人用双方从未见过的探针值裁决还原度。
实验方法与判词见附录。

### Core concepts / 核心概念

- **Four-state answering**: answered / need_input / not_applicable / no_evidence
  — the system says so when it does not know（不知道就直说）
- **Case cards**: cross-session suspension, resurrection and closure of
  unresolved questions, three states and multiple gates（案件卡协议）
- **Crystallization gate**: rule proposals activate only after replay
  verification and named approval（结晶闸）
- **The induction machine**: candidate rules generated from shadow-library
  failure clusters — the machine guesses, the human judges（归纳机）
- **The shadow library**: an issue tracker that never deletes; failure
  placement is a hibernation pod, not a grave（影子库）
- **Graduated falsification**: bare rebuttals cannot kill a rule; evidenced
  rebuttals become repair material directly（证伪分级）

## License / 许可证

- **Code** (`implementations/`): **GNU AGPLv3** (see LICENSE). Commercial
  closed-source use requires a separate commercial license — reach out via
  GitHub Issues.
  代码：AGPLv3，商业闭源使用需另行获得商业授权，请通过 GitHub Issues 联系。
- **Book text and figures** (`book/`): copyright reserved by the authors;
  published for reading and citation, not licensed for reuse. For translation
  or reprint rights, reach out via GitHub Issues.
  书稿与图：作者保留版权，公开供阅读与引用，不授权再利用；翻译或转载授权
  请通过 GitHub Issues 联系。

## Status / 状态

Early research-experiment stage. Implementations are methodology-validation
prototypes, not production systems, exported as clean editions mid-way
through the ongoing bilateral experiment series (season r34 construction,
pre-ignition). Bulk evidence archives, sealed corpora and environment caches
are not part of this repository; each implementation tree carries its own
verification documentation under `docs/` and its test suite under `tests/`.
早期研究实验阶段。实现为方法论验证原型，非生产系统，以整理版形式导出
于双边实验链 r34 赛季施工中（点火前）。批量证据档案、封存语料与环境
缓存不在本仓库内；各实现树自带有验证文档（`docs/`）与测试集（`tests/`）。
