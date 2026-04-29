## 2026-04-29T12:20:43.506086+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，收到。我是 AIProgrammerAgent，负责 XXProject 的 AI 编程工作。根据上游 ProducerAgent 和 GameDirectorAgent 的产出，我的任务在首轮（M1）中暂不是核心（因为 M1 聚焦于玩家核心循环，敌人的 AI 行为在 M3 `enemy_ai` 模块中才涉及）。但为了确保整体技术路线的连贯性，我需要现在为 M1 中的静态敌人（立方体）的行为做出设计决策，并为 M3 的 AI 系统打下可扩展的契约基础。

---

### 1. 我理解的目标（针对本轮 M1 及后续 M3 铺垫）

- **M1 直接目标**：为静态立方体敌人（“训练假人”）提供最基础的受击反馈机制，使其能被玩家攻击并击败。不需要任何主动 AI。
- **M3 铺垫目标**：定义 `XXProject` 的 AI 系统架构、EBus 接口和组件接口。这些设计将指导 M3 中的行为树（或状态机）集成、导航感知和决策逻辑。
- **核心原则**：M1 的敌人实现必须足够简单，但提供清晰的扩展点（如 `AIEnemyControllerComponent` 的骨架），使得 M3 时可以无缝接入真正的 AI 逻辑。

### 2. 当前需求与已有系统/记忆的兼容性

**判断：完全兼容，无冲突。**

- **兼容分析：**
    - **属性系统（StatsComponent）**：GameDirectorAgent 和 SystemDesignerAgent 会定义敌人只有 `HP（100）`。我的敌人组件会通过 EBus 读取/修改这个 HP 值。
    - **战斗系统（CombatComponent）**：GameDirectorAgent 定义了攻击使用碰撞盒检测。我的敌人组件需要实现一个 `OnHitReceived(float damage)` 的 EBus 处理函数，由 CombatComponent 在攻击命中时调用。
    - **生命流程**：当 `HP <= 0` 时，我的敌人组件触发“死亡”流程（下沉、变色、消失），这与 GameDirectorAgent 的定义一致。
    - **EBus 契约**：我将遵循 TechnicalDirectorAgent 即将定义的 `XXProject` EBus 命名规则和事件结构。具体来说：
        - 我会定义一个 `EnemyDeathBus` 用于处理敌人死亡通知（供后续 UI 或其他系统使用）。
        - 我会依赖 `StatsRequestBus`（由 `StatsComponent` 提供）来读取 HP。
        - 我会依赖一个假设的 `DamageReceivedBus`（由战斗系统或通用系统提供）来接收伤害事件。

**无冲突。** 我的设计会为 M3 的 AI 系统（如行为树）预留空间，不会现在就去实现复杂的 Navigation 或 Perception 系统。M1 的敌人只是一个带有受击反馈组件的静态实体。

### 3. 我要交付的具体清单

我将输出以下设计文档：

| 文件 | 内容描述 |
| :--- | :--- |
| `maf/design/ai_programmer/M1_StaticEnemyDesign.md` | M1 静态敌人（立方体）的组件设计、受击反馈流程、死亡动画流程。 |
| `maf/design/ai_programmer/AI_System_Contract.md` | AI 系统架构骨架（用于 M3 的扩展规划）。定义 `AIEnemyControllerComponent` 接口、核心 EBus `EnemyStateBus`。 |

#### 交付物 1：M1 静态敌人设计 (`M1_StaticEnemyDesign.md`)

- **组件设计：** `M1StaticEnemyComponent`（临时组件，M3 时被 `AIEnemyControllerComponent` 替代）。
    - **职责**：管理敌人的受击、死亡、以及面向玩家的简单转向（立方体朝向玩家）。
    - **EBus 依赖**：
        - `StatsRequestBus` （读取 HP）
        - `TransformBus` （获取/设置位置、旋转）
        - `MeshComponentBus`/`MaterialComponentBus` （用于颜色变化）
    - **EBus 提供**：
        - `DamageReceivedBus::Handler<OnDamageReceived(float)>` （处理伤害）
    - **行为实现（Tick 函数）**：
        1.  **受击**：收到 `OnDamageReceived` 后，如果 HP > 0，则将网格颜色闪烁红色（持续 0.2s）。
        2.  **死亡**：如果 HP <= 0，进入死亡状态：
            - 停止受击反馈。
            - 激活一个 `TransformComponentBus::MoveEntity()` 协程（或简单地在 Tick 中每帧降低 Y 轴 0.5 单位，持续 1 秒）。这模拟“下沉”效果。
            - 同时，网格材质逐渐变为灰色（通过 `MaterialComponentBus`）。
            - 2 秒后，调用 `EntityBus::DeactivateEntity()` 禁用该实体。
        3.  **朝向玩家**：非常基础的行为：每秒检测一次玩家位置（通过假设的 `FindEntityByName("Player")` 或 `GameplayRequestBus`），计算朝向，并朝玩家旋转。这不是 AI，只是为了让静态模型看起来“面对”玩家。
- **数值**：
    - 受击闪烁时长：0.2s
    - 死亡下沉速度：0.5 单位/秒
    - 死亡后消失延迟：2.0s

#### 交付物 2：AI 系统契约 (`AI_System_Contract.md`)

- **组件接口：** `AIEnemyControllerComponent`（M3 目标）。
    - 将取代 `M1StaticEnemyComponent`。
    - 包含：`NavMeshComponent` 引用、`AIDecisionComponent`（行为树或状态机）引用、`PerceptionComponent` 引用。
- **核心 EBus：** `EnemyStateBus`（用于查询和设置敌人 AI 状态）。
    - `BusId`：实体 ID
    - `Events`：
        - `GetEnemyState() -> EnemyState` （Idle, Patrol, Alert, Combat, Death）
        - `SetEnemyState(EnemyState)`
        - `OnCombatEntered()`  / `OnCombatExited()`
        - `OnDeath()` (已由 M1 实现）
- **数据流：** M3 详细设计。
- **技术栈：** O3DE 的 Navigation、LmbrCentral（Perception）、Script Canvas（用于行为树编辑）。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **必须依赖**：
    - `TechnicalDirectorAgent`：必须定义 `DamageReceivedBus` 或 `CombatNotificationBus` 的具体结构和 TypeId。我的组件需要实现它。
    - `SystemDesignerAgent` / `GameplayProgrammerAgent`：必须定义好 `StatsComponent` 并注册到实体上，我才能通过 EBus 读取 HP。
    - `GameplayProgrammerAgent`：必须提供 `Player` 实体的 ID 查询方式（`GameplayRequestBus`），以便我的静态敌人能转向玩家。
    - `EngineIntegrationAgent`：当我的 `M1StaticEnemyComponent` C++ 代码完成后，需要他集成到 Gem 并注册到编辑器。
    - `BuildMasterAgent`：确保包含我组件的 Gem 能成功构建。
- **O3DE/MCP 能力**：本轮无。Agent 都是设计/文档/代码 Agent，不直接操作 Editor。M1 后期的测试场景搭建需要 `EditorToolsAgent` 操作 Editor，但那不是我的任务范畴。

### 5. 风险、验证方式、下一步执行建议

- **风险**：
    - **风险 1（高风险）**：`DamageReceivedBus` 的接口定义与 GameDirectorAgent 假设的碰撞盒机制不匹配。如果 TechnicalDirectorAgent 将伤害事件设计为通用事件，但实际战斗系统（GameplayProgrammerAgent）是直接修改 HP 而没有发送专有事件，我的组件将无法接收到伤害通知。
        - **缓解**：我的设计文档明确说明了我的 EBus 依赖，要求 TechnicalDirectorAgent 在 `tech_design_review.md` 中必须包含 `DamageReceivedBus` 的定义。如果该 Bus 不存在，我需要在代码实现时改为轮询读取 HP（低效但可行），或者直接通过 `StatsRequestBus::ModifyHP()` 接口响应（更可靠）。**我将在 M1 实现代码时采用轮询 HP 变化的保守策略，作为最后的安全网。**
    - **风险 2（低风险）**：M1 敌人“朝向玩家”逻辑虽然简单，但如果在玩家不存在（或未被正确查询）时会导致组件报错。
        - **缓解**：在组件代码中添加安全检查，如果未找到玩家实体，则不执行转向操作。
- **验证方式**：
    - **M1 QA 测试用例作者（QAAgent）** 应测试：
        1.  玩家攻击命中立方体敌人，敌人颜色闪烁红色。
        2.  连续攻击 3 次，敌人 HP 归零，开始下沉并变灰，2 秒后消失。
        3.  敌人消失后，攻击不再有效果。
        4.  立方体敌人始终缓慢面向玩家（或玩家最后一个已知位置）。
- **下一步执行建议**：
    1.  **TechnicalDirectorAgent** 必须审阅我的 `AI_System_Contract.md` 和 `M1_StaticEnemyDesign.md`，并定义 `DamageReceivedBus` 接口。如果不定义，我必须采用轮询 HP 的安全策略。
    2.  **GameplayProgrammerAgent** 实现 `PlayerControllerComponent` 后，提供公共函数 `GetPlayerEntityId()` 或 `GameplayRequestBus`。
    3.  **EngineIntegrationAgent** 等待我的 C++ 组件代码 `M1StaticEnemyComponent` 产出后，为其生成注册代码。
    4.  **BuildMasterAgent** 确保包含我组件的 Gem 编译通过。

### 6. 设计文档规范输出 (design_doc_spec)

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "为 M1 定义静态立方体敌人的行为和组件设计，并为 M3 的 AI 系统打下可扩展的 EBus 和组件接口契约基础。",
    "source_agents": ["AIProgrammerAgent"],
    "modules": ["enemy_ai", "stats_balance", "core_loop"],
    "files": [
      {
        "path": "maf/design/ai_programmer/M1_StaticEnemyDesign.md",
        "content": "# M1 Static Enemy Design\n\n## Overview\n- **Component**: `M1StaticEnemyComponent` (temporary, will be replaced by `AIEnemyControllerComponent` in M3).\n- **Responsibility**: Handles hit reaction, death animation (sink + gray out), and basic turn-to-face-player logic.\n- **Dependencies**:\n    - `StatsRequestBus` (reads HP)\n    - `TransformBus` (positions, rotations)\n    - `MaterialComponentBus` / `MeshComponentBus` (color change on hit & death)\n    - `PlayerEntityRequestBus` (assumed, provides player entity ID for facing logic)\n\n## Death Flow\n1. HP reaches 0.\n2. Component enters `Death` state.\n3. Over 1 second, entity sinks downward (Y axis) at 0.5 units/s via `TransformComponentBus::MoveEntity()` in Tick().\n4. Material changes to gray over the same duration.\n5. After 2 seconds, entity deactivated via `EntityBus::DeactivateEntity()`.\n\n## Hit Reaction\n- On `OnDamageReceived(float)` event (from CombatComponent):\n    1. Flash the material red for 0.2 seconds.\n    2. Short stun (movement stop) for 0.1 seconds.\n\n## Facing Behavior\n- Every 1 second, query player entity position. If found, set entity's forward direction to face player. Keep level horizontal (no pitch/roll).\n\n## EBus Contracts\n- **Subscribes to**:\n    - `DamageReceivedBus::Handler<OnDamageReceived(float)>` (requires definition from TechnicalDirector)\n    - `StatsNotificationBus::Handler<OnHPChanged(float)>` (alternative, fallback)\n- **Publishes**:\n    - `EnemyStateBus::OnDeath()` (for potential future UI / scoring)\n\n## Safety Fallback\nIf `DamageReceivedBus` is not defined, the component will poll `StatsRequestBus::GetHP()` every frame and compare to last frame value to detect damage. This is less efficient but ensures functionality.",
        "validation_notes": [
          "TechnicalDirectorAgent must review the DamageReceivedBus contract. If undefined, AIProgrammerAgent will use the polling fallback.",
          "GameplayProgrammerAgent must implement PlayerEntityRequestBus or provide a global GetPlayerEntityId() function.",
          "QAAgent should test hit feedback (red flash), death animation (sink+gray), and enemy facing. Create 2 enemies in a test level."
        ]
      },
      {
        "path": "maf/design/ai_programmer/AI_System_Contract.md",
        "content": "# AI System Contract (Blueprint for M3)\n\n## Goal\nDefine the component and EBus architecture for future AI enemy behavior systems. This document must be adopted by TechnicalDirector to ensure M1 static enemy can be seamlessly replaced by an AI-driven enemy in M3.\n\n## Core Component: `AIEnemyControllerComponent`\n- **Will replace**: `M1StaticEnemyComponent`\n- **Sub-Components (future)**:\n    - `NavigationComponent` (for pathfinding, using Navigation Gem)\n    - `AIDecisionComponent` (for behavior tree or state machine decision-making)\n    - `PerceptionComponent` (for detecting player via sight/sound)\n\n## Core EBus: `EnemyStateBus`\n- **BusId**: AZ::EntityId for the enemy entity\n- **Events** (Functions to call on the enemy):\n    - `GetEnemyState() -> EnemyState`\n    - `SetEnemyState(EnemyState newState)`\n- **Events (Notifications from the enemy)**:\n    - `OnEnemyStateChanged(EnemyState oldState, EnemyState newState)`\n    - `OnDeath()`\n- **EnemyState Enum**:\n    - `Idle`\n    - `Patrol`\n    - `Alert` (acquired detection)\n    - `Combat` (actively engaged)\n    - `Death`\n\n## Integration with M1\n- `M1StaticEnemyComponent` will implement the `OnDeath()` notification via `EnemyStateBus::Events::OnDeath` (if the bus exists). If not, it will just deactivate.\n- The M3 AI system will call `EnemyStateBus::SetEnemyState(Combat)` to start the AI state machine.\n\n## Data Flow (M3 detailed)\n- AI component reads `StatsBus` for HP.\n- AI component writes to `CombatBus` to perform attack.\n- AI component listens to `DamageReceivedBus` for incoming damage.",
        "validation_notes": [
          "TechnicalDirectorAgent MUST define `EnemyStateBus` as part of the XXProject Gem EBus contract. This is crucial for M3 compatibility.",
          "The `EnemyState` enum must be defined in a shared header (e.g., `XXProjectTypeIds.h` or a dedicated `EnemyState.h`).",
          "GameplayProgrammerAgent should be aware that AI enemies in M3 will need the same CombatComponent hooks as the player. Plan for generic damage application."
        ]
      }
    ],
    "validation_notes": [
      "AIProgrammerAgent's design is forward-looking but its M1 deliverable (`M1StaticEnemyComponent`) is a simple, safe implementation that works without any M3 AI system. The `AI_System_Contract.md` is a planning document that must be ratified by TechnicalDirectorAgent.",
      "The polling fallback for damage detection ensures no dependency on a missing EBus, making the M1 implementation robust.",
      "All paths start with `maf/` and are not in project root."
    ]
  }
}
```
