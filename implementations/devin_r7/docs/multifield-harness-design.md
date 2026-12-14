# r28 多场会话树 harness 设计（原型）

## 目标与边界

多场 harness 的目标是把“场”作为显式会话边界，而不是把历史文本拼接后冒充状态继承。r28 只交付小规模机制原型；它不替换当前正式单线 harness，默认 feature-gated 关闭，正式 runner 若接入必须显式开启、可关闭，并把 schema/prototype hash 纳入 freeze manifest。

## 核心模型

每个场有显式生命周期：

1. `field_opened`：场界打开，分配场 ID 与开启 turn；
2. 场内槽位绑定/注入；
3. `field_closed`：场界关闭，场寿命结束；
4. 必死层槽位在关闭时物理销毁，而不是打不可见标志。

每场压缩态只保留三件套：

- **槽位**：当前场内合法活跃的实体/量值槽，含 layer、value、unit、position、provenance；
- **值-缺口**：场内仍缺的槽位或未决问题；
- **血缘**：场界、绑定、注入、引用解析/拒识等事件的 append-only lineage。

压缩态不包含 transcript/history_text。跨场传递的单位是结构化 slot injection，不是自然语言历史拼接。

## 三层继承纪律

| 层 | 跨场权限 | 原型行为 |
|---|---|---|
| must_die | 无 | 仅本场可用；场关闭时从压缩态物理移除 |
| pending_review | 无静默权限 | 可持久为候选记忆，但 active=false，不能注入、不能解析裸引用 |
| must_live | 仅显式继承 | 先经具名确认升级，再经具名/显式 injection 进入新场；确认本身不自动污染新场 |

这形成两条防线：未确认记忆不能静默生效；即使是合法长期事实，也必须留下 confirmation + injection 两段 provenance。

## 裸代词与跨场引用

裸“它/前者/后者”只能在当前场的压缩槽位中解析：

- “它”：当前场恰好有一个合法 active slot 时可解析；
- “前者/后者”：当前场至少有两个按 position 排序的合法注入槽位时可解析；
- 无合法同场先行词时显式 `need_input`/拒识，不得跨场猜测；
- 每次解析或拒识都写入 lineage，reference chain 携带 slot、layer、provenance。

## 与现有单线系统的改造点

若未来接入正式系统，需要改造以下边界，而不是旁路它们：

1. `ConversationEngine.prepare`：把当前单一 `SessionState` 扩展为 field-scoped state resolver；输入先进场界路由器，再进入 memory/reference resolution。
2. `ConversationQuantityMemory`：事实提交需带 field_id 与 layer；must-die 事实不得进入跨场索引。
3. `InheritanceStore`：pending/must-live promotion 与 multi-field injection receipts 对齐，避免双套相互矛盾的记忆权威。
4. `RuleIntelligenceSystem.new_session`：session 与 field 不再同义；session 可包含多场树，field close 不必然销毁全部长期记忆。
5. shadow/session/replay/checkpoint：checkpoint 事件必须记录 field boundary、slot injection、inheritance receipt，而不只记录文本 turn；replay 必须按场重建 compressed state。
6. 输出协议：跨场缺槽/拒识仍是显式非答案 payload，不能携带内部解析出的最终值。
7. freeze manifest：加入 prototype schema、feature flag、field/inheritance receipt 计数与 hash。

## r28 原型 probes

`tests/test_r28_multifield_harness.py` 覆盖四个机制陷阱：

1. 必死层复活陷阱：上一场临时事实在新场静默生效；
2. 待审层静默生效陷阱：未确认记忆改变新场引用解析；
3. 必活层升级确认通道：确认后仍需显式 injection，reference chain 完整；
4. 裸“它/前者/后者”：无合法同场注入时拒识，合法注入时按语义位置绑定。

原型实现位于 `src/ruleintel/multifield_harness.py`，默认 disabled；测试显式构造 enabled prototype，不影响正式单线 runner。
