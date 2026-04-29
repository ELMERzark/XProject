## 2026-04-29T12:20:43.505194+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，CombatDesignerAgent 收到。我将根据 ProducerAgent 起始的工作流、GameDirectorAgent 的核心循环设计、以及我自身的职责，输出本轮的战斗设计交付物。

---

## CombatDesignerAgent 执行报告

### 1. 理解的目标

本轮我的核心目标是基于 GameDirectorAgent 确立的 **体力管理核心体验** 和 **基本战斗逻辑**，将抽象的体验目标转化为**可被程序员直接实现的、具体到数值和判定范围的战斗参数设计**。

具体来说，我需要为以下两个模块提供精确数据：
- **`core_loop` (M1)**：定义攻击和闪避的基础判定数据（范围、耗时、硬直）。
- **`stats_balance` (M1)**：确定“攻击/闪避消耗”、“伤害计算”、“体力恢复”等数值，确保满足 GameDirectorAgent 设定的“3次攻击击败敌人”和“清晰的体力消耗反馈”。

我的设计将直接指导 `GameplayProgrammerAgent` 如何编写 `CombatComponent` 和 `StatsComponent` 的代码。

### 2. 当前需求与已有系统的兼容性

**状态：无冲突，完全采纳上游设计。**

- **上游约束**:
    - **GameDirectorAgent** 已经明确了核心属性（HP, Stamina, AttackPower）、输入映射、攻击判定方式（Box Collider）以及核心数值表。
    - **ProducerAgent** 和 **TechnicalDirectorAgent**（后续产出）将定义 EBus 接口和 TypeIds。
- **我的策略**:
    - **完全采纳** GameDirectorAgent 的战斗参数假设（如攻击伤害 30，消耗体力 20）。
    - **细化** 这些参数，增加 GameDirectorAgent 未明确定义的**具体判定数值**（如攻击碰撞盒的精确位置、攻击前摇/后摇时间、硬直时长）。
    - **确认与 EBus 契约的对接**：我的设计中提到的“体力不足事件”和“受击事件”需要与 TechnicalDirectorAgent 即将定义的 EBus 事件（如 `OnStaminaDepleted`, `OnHitReceived`）名称保持一致。我将使用占位符名称，等其设计输出后更新。
- **兼容性承诺**：我输出的所有数值和逻辑，都基于 `XXProject` 的 O3DE Gem 结构，不引入任何引擎原生未提供的功能。所有碰撞检测均使用 O3DE 的 `Physics` API 中的 `BoxShapeComponent`。

### 3. 交付清单 (design_doc_spec)

我将输出一份战斗设计文档，内容如下：

#### 交付物：M1 战斗系统设计文档

**文件路径**: `maf/design/combat/M1_CombatSystemDesign.md`

**核心内容**:

1.  **攻击判定详细规约 (Attack Hitbox Spec)**:
    - **判定方式**: 使用 `Shape Collider`（Box Shape），挂载在玩家实体下的一个子实体上。该子实体随玩家朝向移动。
    - **碰撞体尺寸**: `(2.0m, 1.0m, 1.0m)` (长x高x宽)。宽度为1米确保它能覆盖一个标准单位立方体敌人。
    - **碰撞体偏移（相对玩家中心）**: `(1.5m, 0.0m, 0.0m)`。沿玩家正前方偏移1.5米，确保它位于玩家和敌人之间，并覆盖敌人可能的位置。
    - **激活时机**: 仅在 `PlayerState == Attack` 状态下激活。状态持续时间见下文。
    - **判定目标**: 读取碰撞事件，过滤出 Tag 为 `"Enemy"` 的实体。确保不会对自身或友方（当前没有）造成伤害。

2.  **时间轴设计 (Timing Values)**:
    - **攻击前摇 (Attack Windup)**: **0.3 秒**。从按下攻击键到碰撞体激活之间的延迟。这个延迟让玩家有“预备”感，也是Souls-like的风险体现。在此期间，玩家**不可移动，不可闪避**。
    - **攻击活跃帧 (Active Frames)**: **0.2 秒**。碰撞体保持激活的持续时间。
    - **攻击后摇 (Attack Recovery)**: **0.3 秒**。从碰撞体失活到状态机回到 Idle 的硬直时间。在此期间，**玩家仍不可移动或闪避**。总计攻击耗时 0.8 秒。
    - **闪避持续时间 (Dodge Duration)**: **0.4 秒**。按下空格到角色状态机从 Dodge 回到 Idle 的时间。在此期间，玩家不可攻击。角色沿移动方向进行一次短途位移（见下文）。
    - **闪避后摇 (Dodge Recovery)**: **0.1 秒**。闪避动作结束后，角色有极短的不可操作窗口。

3.  **碰撞与受击反馈 (Hit Reaction & Knockback)**:
    - **命中判定**: 攻击碰撞体触碰到 `Enemy` Tag 的实体碰撞体，触发伤害事件。
    - **硬直 (Stun)**: 当攻击命中敌人时，**敌人**的状态机进入“受击”状态，持续 **0.2 秒**。在此状态下，敌人不进行任何更新（为后续AI系统保留）。
    - **击退 (Knockback)**: 被攻击命中的敌人立方体，会沿**玩家朝向的相反方向**移动一小段距离。速度：2米/秒，持续0.2秒。
    - **玩家受击**: 当玩家立方体与敌人的攻击碰撞体（攻击模块同理，但对立方体）接触时，玩家也进入0.2秒的受击硬直。

4.  **体力恢复机制详规 (Stamina Regen Spec)**:
    - **恢复速率**: 15 点/秒（确认GameDirectorAgent设定）。
    - **恢复条件**:
        - 玩家当前体力值 < 最大体力值(100)。
        - 玩家当前不处于 `Attack`、`Dodge` 或 `Hit` 状态。
        - 玩家当前不处于 `AttackWindup`（攻击前摇）或 `AttackRecovery`（攻击后摇）子状态。
    - **恢复延迟**: 完成一次攻击或闪避后，体力恢复会停止，并有一个 **0.5 秒** 的恢复禁令。只有当角色进入 `Idle` 或 `Move` 状态后，恢复才重新开始。

5.  **数值对齐 (Numeric Alignment)**:
    - 所有数值与 GameDirectorAgent 的 `combat_params_design.md` 完全对齐。

| 参数 | 玩家 | 敌人 |
| :--- | :--- | :--- |
| 初始生命值 | 100 | 100 |
| 攻击力 | 10 (常亮) | 10 (常亮) |
| 每次攻击伤害 | 30 | 10 (敌人攻击玩家) |
| 攻击消耗体力 | 20 | - |
| 闪避消耗体力 | 15 | - |
| 体力恢复速度 | 15/s | - |
| 生命值归零效果 | 触发游戏结束逻辑 | 立方体下沉并变为灰色 (2s后消失) |

6.  **EBus 事件假设 & 占位符**:
    - 我假设 `StatsComponent` 会广播如下 EBus 事件，我将在验证后使用：
        - `OnStaminaChanged(float newValue)`
        - `OnStaminaDepleted()`
        - `OnHPChanged(float newValue, float delta)`
        - `OnEnemyDefeated(EntityId enemyId)`

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "M1阶段战斗系统详细设计，包含攻击判定规约、时间轴、受击反馈、体力恢复机制及所有数值参数，直接指导GameplayProgrammerAgent编写CombatComponent和StatsComponent。",
    "source_agents": ["CombatDesignerAgent"],
    "modules": ["stats_balance", "core_loop"],
    "files": [
      {
        "path": "maf/design/combat/M1_CombatSystemDesign.md",
        "content": "# M1 Combat System Design Document\n\n## 1. Attack Hitbox Specification\n- **Trigger**: Shape Collider (Box) attached to a child entity.\n- **Size**: 2.0m (length) x 1.0m (height) x 1.0m (width).\n- **Offset from Player Center**: (1.5m, 0.0m, 0.0m) along player forward direction.\n- **Activation**: Active only during `PlayerState == Attack`.\n- **Target Filter**: Physis collision events. Filter for entities with Tag `\"Enemy\"`.\n\n## 2. Timing Values\n| Action | Windup (s) | Active (s) | Recovery (s) | Total (s) | Notes |\n| :--- | :--- | :--- | :--- | :--- | :--- |\n| Attack | 0.3 | 0.2 | 0.3 | 0.8 | Player cannot move/dodge during any phase. |\n| Dodge | N/A | 0.4 (iframes) | 0.1 | 0.5 | Player cannot attack during dodge. |\n\n## 3. Hit Reaction & Knockback\n- **On Player Hit**: Enemy stun for 0.2s.\n- **On Enemy Hit**: Enemy stun for 0.2s. Knockback: 2m/s for 0.2s opposite player facing.\n\n## 4. Stamina Regen Specification\n- **Rate**: 15 / second.\n- **Condition**: Player in `Idle` or `Move` state. Not in `Attack`, `Dodge`, `Hit` or any sub-state (`Windup`, `Recovery`).\n- **Delay**: After completing an attack/dodge, regen is blocked for 0.5s.\n\n## 5. Numeric Alignment Table\n| Parameter | Player | Enemy |\n| :--- | :--- | :--- |\n| Initial HP | 100 | 100 |\n| Attack Power | 10 | 10 |\n| Damage Per Hit | 30 | 10 |\n| Attack Stamina Cost | 20 | N/A |\n| Dodge Stamina Cost | 15 | N/A |\n| Stamina Regen Rate | 15/s | N/A |\n\n## 6. EBus Event Placeholders\n- `OnStaminaChanged(float)`\n- `OnStaminaDepleted()`\n- `OnHPChanged(float, float)`\n- `OnEnemyDefeated(EntityId)`\n\n## 7. 程序员执行指南\n- `CombatComponent` 应实现攻击碰撞体的创建和生命周期管理。\n- `StatsComponent` 应处理体力恢复逻辑和体力不足检查。\n- 通过 Physics EBus 监听碰撞事件，过滤目标敌人。\n- 使用自定义 `GameplayTag` 组件标记敌人实体。",
        "validation_notes": [
          "GameplayProgrammerAgent 必须严格按照此文档的时间轴和碰撞体参数编写代码。",
          "所有数值必须硬编码（hardcoded），以确保 M1 的快速迭代。未来 M2 中将改为数据驱动。",
          "TechnicalDirectorAgent 应审核此文档，确保其 EBus 占位符与最终定义的 EBus 接口兼容。"
        ]
      }
    ],
    "validation_notes": [
      "本文档是 GameDirectorAgent 设计意图的直接细化。它解决了程序员需要知道但 GameDirector 未明确的精确参数（如碰撞体大小、时间轴）。",
      "QAAgent 应基于此文档的 Timing Values 和 Hit Reaction 编写具体的测试用例。例如，验证攻击前摇是否为0.3秒，硬直是否为0.2秒。"
    ]
  }
}
```

### 4. 依赖项

- **上游依赖**:
    - `GameDirectorAgent`: 其 `combat_params_design.md` 提供了核心数值基础。我的文档是其子集和细化。**已完成**。
    - `TechnicalDirectorAgent`: 我需要他最终定义的 `Physics EBus`、`StatsComponent EBus` 接口名称，以便更新我的占位符。但在M1阶段，使用占位符不影响代码编写。
    - `SystemDesignerAgent`: 需要其 `stats_system_design.md` 明确属性系统如何存储和更新HP/Stamina，我的体力恢复逻辑依赖于此。**待产出**。
- **下游依赖**:
    - `GameplayProgrammerAgent`: 我的文档是他的直接需求来源。他将基于此实现 `CombatComponent` 和修改 `StatsComponent`。
- **O3DE/MCP 能力**: 不涉及。本轮无 Editor MCP 操作。

### 5. 风险、验证与下一步

- **风险**: 战斗时间轴（前摇/后摇）可能过长，导致手感“沉重”而非“战术性”。0.8秒的完整攻击周期在Souls-like中合理，但需要试玩验证。
- **验证方式**: 由 `QAAgent` 编写测试套件，测试玩家在攻击/闪避不同阶段的输入响应。
- **下一步执行建议**:
    1.  `TechnicalDirectorAgent` 应立即 `tech_design_review.md`，列出其将定义的 EBus 接口，并确认 `GameplayTag` 的处理方式。
    2.  `GameplayProgrammerAgent` 可以与 `CombatDesignerAgent`（我）进行一轮设计对齐，确认碰撞体激活/失活的精确代码实现。
