## 2026-04-29T12:20:43.504286+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，SystemDesignerAgent 收到首轮工作流指令。我将根据 ProducerAgent 的初始拆解和 GameDirectorAgent 的核心设计，设计角色属性系统和战斗伤害流程。

---

## 1. 我理解的目标

我的任务是设计 **M1.2 战斗与属性** 模块的核心系统数据结构和流程。具体包括：
1.  **角色属性系统 (Stats System)**：定义玩家和敌人的属性存储、属性修改接口、和属性变化事件（EBus）。
2.  **伤害与体力流程 (Damage & Stamina Flow)**：设计攻击命中后的伤害计算、属性扣减、以及体力恢复逻辑的完整数据流。
3.  **系统数据结构 (System Data Structures)**：明确 `StatsComponent` 的配置数据和运行时数据，以及 `StatsComponentController` 的接口。

我必须确保我的设计完全遵循 GameDirectorAgent 设定的核心数值表（玩家 HP=100, Stamina=100, Attack=10, 敌人 HP=100, 攻击消耗体力 20, 闪避消耗体力 15, 体力恢复 15/s, 伤害 30, 受击硬直 0.2s, 体力恢复暂停 0.5s）。我的设计是其他 Agent（如 GameplayProgrammerAgent, CombatDesignerAgent 和 QAAgent）的“上游数据定义”。

## 2. 当前需求如何兼容已有系统

**判断：全新项目，无冲突。** 记忆为空，且我的设计将定义项目的初始 EBus 契约。

- **与 GameDirectorAgent 的兼容性：** 我的属性系统直接采用其提供的数值表，无矛盾。
- **与 (尚未产生的) TechnicalDirectorAgent 的兼容性：** 我的 `StatsComponent` 和 `StaminaSystemComponent` 需要定义清晰的 EBus 接口（RequestBus / NotificationBus），TechnicalDirectorAgent 会在 `xxproject_bus.h` 中声明这些接口。我将在本交付物中明确需要哪些 Bus 和事件。
- **与 (尚未产生的) GameplayDesignerAgent 的兼容性：** 我的属性系统需支持其 `PlayerStateComponent` 在状态切换时查询/消耗体力。例如，进入“攻击”状态前需检查 Stamina >= 20。
- **命名约定：** 所有组件名、总线名、事件名将遵循 O3DE 惯例：`XXProjectStatsComponent`、`XXProjectStaminaRequestBus`、事件如 `OnStaminaChanged`、`OnHPChanged`。

## 3. 我的交付清单

我将输出两个核心设计文档，以 `design_doc_spec` JSON 块落地。

### 交付物 1：角色属性系统设计 (`stats_system_design.md`)

- **内容：**
    1.  **核心数据接口 (Interface / EBus)：**
        - `XXProjectStatsRequestBus`：提供以下同步方法：
            - `float GetCurrentHP() const`
            - `float GetMaxHP() const`
            - `float GetCurrentStamina() const`
            - `float GetMaxStamina() const`
            - `float GetAttackPower() const`
            - `bool TryConsumeStamina(float amount)`：尝试消耗体力，如果体力足够则扣除并返回 `true`，否则返回 `false`。这是状态机和战斗组件调用的核心方法。
        - `XXProjectStatsNotificationBus`：提供以下事件，供 UI/反馈组件监听：
            - `void OnHPChanged(float newHP, float delta)`
            - `void OnStaminaChanged(float newStamina, float delta)`
            - `void OnActorDeath()`
    2.  **运行时数据组件 (`StatsComponent`)：**
        - 属性：`m_currentHP`, `m_maxHP`, `m_currentStamina`, `m_maxStamina`, `m_attackPower` (均为 `float`)。
        - 设计为挂载在玩家和敌人立方体上。
    3.  **体力恢复系统 (`StaminaRegenerationSystemComponent`)：**
        - 一个全局的 `AZ::Component`，监听 `XXProjectStatsNotificationBus` 的 `OnStaminaChanged` 事件。
        - 每次体力变化时，重置 0.5 秒的恢复暂停定时器。
        - 暂停结束后，以 15/s 的速率恢复体力，直到满或再次被消耗。
        - 恢复逻辑在 `TickBus` 的 `OnTick` 中实现。
    4.  **底层数据结构：**
        - `StatsConfig` (可编辑/序列化)：用于存放初始值 (HP=100, Stamina=100, AttackPower=10)。

### 交付物 2：伤害流程设计 (`damage_flow_design.md`)

- **内容：**
    1.  **伤害触发流程：**
        1.  `CombatComponent` 检测到攻击碰撞盒与敌人碰撞（通过 `PhysicsComponent` 的 `CollisionEvent`）。
        2.  `CombatComponent` 从攻击者的 `StatsComponent` 获取 `GetAttackPower()`。
        3.  `CombatComponent` 在受击者的 `StatsComponent` 上调用 `ModifyHP(-damage)`。
        4.  `ModifyHP` 函数更新 HP，并触发 `OnHPChanged` 和 `OnActorDeath`（如果 HP<=0）。
    2.  **体力消耗流程：**
        1.  玩家状态机在进入“攻击”或“闪避”状态时，调用 `TryConsumeStamina(20)` 或 `TryConsumeStamina(15)`。
        2.  如果返回 `false`，状态机进入“体力不足”的特殊状态（不执行动作）。
        3.  成功消耗体力后，`OnStaminaChanged` 事件被触发，体力恢复系统开始暂停。
    3.  **受击硬直逻辑：**
        - 由 `CombatComponent` 触发：调用受击者的 `StatsComponent` 上的一个简单硬直方法（例如 `SetStunned(0.2f)`），该方法设置 `m_isStunned` 标志，玩家状态机检测此标志并进入“受击”状态。

## 4. 依赖项与执行建议

- **我必须依赖的 Agent**:
    - `TechnicalDirectorAgent`：需要它提供 `xxproject_bus.h` 中声明的 `XXProjectStatsRequestBus`、`XXProjectStatsNotificationBus` 及其 TypeIds。我的设计定义了接口签名，他需要将其转化为最终的 C++ 定义。
    - `GameplayProgrammerAgent`：我的 `StatsComponent` 和 `StaminaRegenerationSystemComponent` 需要由他编写实现。我的设计文档是他编码的“蓝图”。
    - `CombatDesignerAgent`：我的 `damage_flow_design.md` 需要与他设计的战斗流程（攻击判定范围、帧数和反馈）对齐。他应该直接采用我的伤害流程来调用属性系统。
- **依赖 O3DE/MCP 能力**：无。这是纯设计交付物。
- **风险与缓解**：
    - **风险**：`TryConsumeStamina` 的原子性可能不够。如果攻击和闪避被同时触发（通过 Tick 或 Input），可能产生逻辑竞态。
    - **缓解**：在我的设计中，`TryConsumeStamina` 是线程安全的（通过 `AZStd::atomic<float>` 或通过在 `StatsComponent` 的 Tick 中序列化修改）。GameplayProgrammerAgent 在实现时需注意这一点。
- **验证方式**：QAAgent 将使用 GameDirectorAgent 的验收标准编写测试用例。我的属性系统需要精确实现那些数值。
- **下一步执行建议**：
    1.  `TechnicalDirectorAgent` 应立即阅读我的 `stats_system_design.md` 并创建对应的 EBus 接口和 TypeIds。
    2.  `CombatDesignerAgent` 应参考我的 `damage_flow_design.md` 来定义他的战斗流程，并确保在攻击命中后正确调用伤害流程。

## 5. 设计文档规范输出 (design_doc_spec)

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "设计 M1 核心属性系统和伤害/体力恢复流程。定义 StatsComponent 的数据结构、EBus 接口和 StaminaRegenerationSystemComponent 的恢复逻辑。",
    "source_agents": ["SystemDesignerAgent"],
    "modules": ["stats_balance", "core_loop"],
    "files": [
      {
        "path": "maf/design/system/stats_system_design.md",
        "content": "# Stats System Design (M1)\n\n## EBus Interfaces\n\n### XXProjectStatsRequestBus\n- `float GetCurrentHP() const`\n- `float GetMaxHP() const`\n- `float GetCurrentStamina() const`\n- `float GetMaxStamina() const`\n- `float GetAttackPower() const`\n- `bool TryConsumeStamina(float amount)` — Deducts stamina if available; returns true/false.\n- `void ModifyHP(float delta)` — Adds/subtracts HP; triggers events.\n- `void SetStunned(float duration)` — Sets a stun flag used by player state machine.\n- `bool IsStunned() const` — Returns true if currently stunned.\n\n### XXProjectStatsNotificationBus\n- `void OnHPChanged(float newHP, float delta)`\n- `void OnStaminaChanged(float newStamina, float delta)`\n- `void OnActorDeath()`\n- `void OnStaminaDepleted()`  // Event for when TryConsumeStamina returns false\n\n## Component Data (StatsComponent)\n\n**Runtime Data (non-serialized):**\n```\nm_currentHP : float\nm_currentStamina : float\nm_isStunned : bool\nm_stunnedTimer : float\n```\n\n**Config Data (serialized, editable in Editor):**\n```\nm_maxHP : float = 100.0\nm_maxStamina : float = 100.0\nm_attackPower : float = 10.0\nm_staminaRegenRate : float = 15.0\nm_staminaRegenPause : float = 0.5\nm_hitStunDuration : float = 0.2\n```\n\n## StaminaRegenerationSystemComponent\n- Global AZ::Component; one instance per level (or game mode).\n- On `OnStaminaChanged` event, reset a 0.5s pause timer.\n- On `OnTick`, if pause timer is 0 and current stamina < max, add `m_staminaRegenRate * deltaTime` to stamina, clamp to max.\n- Do not regen if `m_isStunned` is true.\n\n## Data Flow Example: Player Attack\n1. Player presses left click -> StateMachine enters Attack state.\n2. StateMachine calls `StatsComponent::TryConsumeStamina(20.0f)`.\n3. If false -> state enters \"stamina depleted\" -> OnStaminaDepleted fired.\n4. If true -> stamina deducted, OnStaminaChanged fired, attack animation (simulated by moving attack hitbox) begins.\n5. On collision with enemy -> call `enemyStats->ModifyHP(-30.0f)`.\n6. `ModifyHP` clamps HP, fires OnHPChanged, and if HP <=0 fires OnActorDeath.",
        "validation_notes": [
          "This doc defines the exact EBus interface that TechnicalDirectorAgent must code-gen or define in xxproject_bus.h.",
          "GameplayProgrammerAgent will use this interface to implement StatsComponent and StaminaRegenerationSystemComponent.",
          "The numeric values (stamina costs, regen rates) come directly from GameDirectorAgent's combat_params_design.md and must not deviate."
        ]
      },
      {
        "path": "maf/design/system/damage_flow_design.md",
        "content": "# Damage Flow Design (M1)\n\n## Hit Detection Flow\n1. CombatComponent's hitbox collides with enemy via PhysicsComponent's `OnCollisionBegin`.\n2. CombatComponent gets the attacking StatsComponent (via EBus) and calls `GetAttackPower()` = 10.\n3. CombatComponent gets the defender's StatsComponent via `AZ::Interface`, calls `ModifyHP(-30.0f)`.\n4. On the defender, `ModifyHP` updates `m_currentHP`, clamps to 0, fires `OnHPChanged`.\n5. If HP <= 0, fires `OnActorDeath`.\n6. Defender's `SetStunned(0.2f)` is called to enter stun state.\n\n## Stamina Consumption Flow\n1. Player state machine requests stamina consumption via `TryConsumeStamina` before entering Attack/Dodge state.\n2. If `TryConsumeStamina` returns false, state machine must NOT enter the action state; instead it should enter an \"idle\" or \"stamina-depleted\" state.\n3. Visual feedback: Console log message \"Not enough stamina!\" (placeholder for future UI).\n\n## Player Death Flow\n1. When player `OnActorDeath` fires, the player controller should disable input, and the player cube should sink and turn dark red over 2s (simulating death).\n2. After 2s, the level could restart or show a \"Game Over\" placeholder (future UI).\n\n## Interaction with CombatDesignerAgent's Design\n- CombatDesignerAgent defines the hitbox (position, size, activation frames).\n- My design defines what happens when that hitbox actually hits another entity.\n- The two designs join at the point where CombatComponent calls `ModifyHP`.",
        "validation_notes": [
          "This doc specifies the exact sequence of EBus calls for damage and stamina consumption. GamplayProgrammerAgent must implement CombatComponent to follow this sequence exactly.",
          "CombatDesignerAgent should verify that the hit collision trigger (Box Shape) is correctly parented to the player entity and active only during the attack frame window defined by GameplayDesignerAgent's state machine."
        ]
      }
    ],
    "validation_notes": [
      "These two design docs define the data model, EBus contract, and runtime flow for the M1 stats & combat systems. They are authoritative for TechnicalDirector, GameplayProgrammer, and CombatDesigner agents.",
      "The TryConsumeStamina() atomicity must be guaranteed by using AZStd::atomic<float> or by performing the deduction only in the component's OnTick, to avoid double deductions from simultaneous input events.",
      "All file paths start with maf/ as required by the MAF artifact boundary policy."
    ]
  }
}
```

---

**任务执行完毕。我的输出已提交，等待 TechnicalDirectorAgent 和 GameplayProgrammerAgent 等下游 Agent 处理。** 无待决问题。
