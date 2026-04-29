## 2026-04-28T13:58:35.914837+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AIProgrammerAgent 收到。作为 XXProject 的 AI 程序员，我将基于 ProducerAgent 的初始拆解、GameDirectorAgent 的 CoreLoopSpec、以及项目长期记忆中关于 M1/M2 的既有设计，输出我的 AI 实现计划。

---

## AIProgrammerAgent 交付物

### 1. 我理解的目标

根据 ProducerAgent 的 M1 里程碑定义（M1.1 钢铁擂台，M1.2 第一滴血），当前阶段的**核心目标是实现一个可控制的 Player_Cube 和一个静态的 Target_Stake 之间的基础战斗交互**。在这个阶段，**没有 AI 敌人**，因此我的工作主要聚焦在：

1.  **为后续 AI 集成做准备**：设计并声明 NPC 感知和决策所需的基础 EBus 契约和数据结构。
2.  **定义 M3 阶段的 AI 行为原型**：明确在 M3 阶段，当游戏引入 AI 敌人时，需要实现哪些 NPC 行为（如巡逻、发现玩家、攻击），并确保其与 M1.2 的 `AttackComponent` 和 `CombatBus` 兼容。
3.  **提供 AI 相关的数值和配置接口**：为 CombatDesignerAgent 和 BalanceAgent 提供 AI 行为参数（如感知范围、攻击频率）的配置建议，使其能与战斗系统协同工作。

**我的产出物是纯设计文档，不涉及任何 C++ 代码编写或 Editor 操作。**

### 2. 当前需求如何兼容已有系统

我的工作将与已有系统**高度兼容**，并严格遵循既有约定：

-   **组件独立性**：AI 行为逻辑（M3）将是一个独立的组件（例如 `AIComponent`），不会侵入 M1.2 的 `PlayerControllerComponent` 或 `CombatComponent`。`Player_Cube` 是玩家控制的实体，不会挂载 `AIComponent`。`Target_Stake` 是静态练习桩，也不会挂载 AI。AI 组件会挂载在 M3 阶段新增的“敌人” Prefab（例如 `Enemy_Cube`）上。
-   **EBus 契约兼容**：AI 组件将是一个 **EBus 事件的消费者**。它会监听 `CombatBus::OnAttackHit` 事件，用于判断自己是否被攻击。它也会通过 `CombatBus::Attack` 来发起攻击。这与 GameDirectorAgent 定义的简化版 `CombatBus` 完全一致。
    -   **具体来说**：`AIComponent` 将：
        1.  连接到 `CombatBus` 以调用 `Attack`。
        2.  连接到 `CombatNotificationBus`（假设 `CombatBus` 有对应的通知总线）以监听 `OnAttackHit`。
        3.  使用 `TransformBus` 和 `PhysX` 查询来获取自身和玩家位置，用于感知判断。
-   **与道具/背包系统无关**：M1-M3 阶段不涉及 `inventory_items` 或 `quest_progress` 模块，因此 AI 行为完全独立，不需要考虑掉落物或任务逻辑。
-   **与 Avatar 系统兼容**：AI 实体（如 `Enemy_Cube`）将使用与 `Player_Cube` 相同的底层组件（`PhysX Character Controller`、`PhysX Collider`、`Mesh`），确保碰撞、物理表现一致。M2 阶段的 `avatar_character` 系统（如动画、装备）将同时覆盖玩家和 AI，不会产生冲突。

### 3. 我要交付的具体清单

我的交付物是两份设计文档，存放于项目中与 AI 相关的路径下。

**交付物 1：`/doc/ai/AIComponentDesign.md` (AI 组件设计)**

```markdown
# AI Component Design - M3 Prototype

## 1. 概述
本文件定义了 `AIComponent` 的设计草案，该组件将在 M3 阶段由 `AIProgrammerAgent` 实现，用于驱动非玩家角色的行为。其设计兼容 M1.2 的 `CombatBus` 和 `PlayerControllerComponent`。

## 2. 组件依赖与总线契约
- **挂载实体**：`Enemy_Cube` (M3 新增 Prefab)
- **总线**：
    - **输出**：通过 `CombatBus` 调用 `Attack(EntityId sourceEntityId)` 发起攻击。
    - **输入**：监听 `CombatNotificationBus::OnAttackHit(EntityId targetEntityId, float damage)` 以响应玩家攻击。
    - **输入**：监听 `TickBus::OnTick` 驱动状态机更新。
    - **输入 (内部)**：`AZ::Component`，通过 `GetEntityId()` 获取自身 ID。

## 3. 基础状态机 (M3 初始版本)
```mermaid
stateDiagram-v2
    [*] --> Patrol
    Patrol --> Alert: 玩家进入感知范围 (< 5m)
    Alert --> Combat: 玩家持续在视线内 (> 2秒)
    Combat --> Patrol: 玩家离开战斗范围 (> 10m) 或 被击杀
    Combat --> Alert: 失去玩家视线 (> 3秒)
    Alert --> Patrol: 玩家离开感知范围
```
- **Patrol (巡逻)**：AI 实体沿预设路径点移动（路径点将由 `LevelDesignerAgent` 或 `EditorToolsAgent` 在 M3 阶段放置）。无路径点时，原地待机。
- **Alert (警戒)**：AI 转向面向玩家方向，停止移动，播放警戒动画（M3 阶段实现）。开始攻击冷却计时。
- **Combat (战斗)**：AI 向玩家移动，接近到攻击范围（2m）后，按照冷却时间（2s）循环调用 `CombatBus::Attack`。

## 4. 可配置参数 (为 CombatDesignerAgent 和 BalanceAgent 提供给 Editor/Code 的接口)
这些参数将在 `AIComponent` 的 `Reflect()` 中注册，使其可在 Editor 中配置。
| 参数名 | 类型 | 默认值 | 用途 |
| :--- | :--- | :--- | :--- |
| `PerceptionRange` | float | 5.0 | 发现玩家、进入警戒状态的距离 (米) |
| `CombatRange` | float | 2.0 | 进入攻击范围的距离 (米) |
| `AttackCooldown` | float | 2.0 | 两次攻击之间的最小间隔 (秒) |
| `VisionHoldTime` | float | 2.0 | 从警戒进入战斗所需的凝视时间 (秒) |
| `DeaggroRange` | float | 10.0 | 脱离战斗状态的距离 (米) |
| `PatrolSpeed` | float | 1.0 | 巡逻时的移动速度 (米/秒) |
| `CombatSpeed` | float | 2.0 | 战斗时追向玩家的速度 (米/秒) |

## 5. 与现有组件的交互流程
1.  **AI感知**：在 `OnTick` 中，`AIComponent` 通过 `TransformBus` 获取玩家位置，计算距离。
2.  **状态转换**：根据距离和时间，驱动状态机。
3.  **AI攻击**：当 AI 处于 `Combat` 状态且 `AttackCooldown` 冷却完毕，且距离 < `CombatRange` 时，调用 `CombatBus::Attack(this->GetEntityId())`。
4.  **AI受击**：当 AI 处于任意状态，且 `CombatNotificationBus::OnAttackHit` 事件广播，且 `targetEntityId == this->GetEntityId()`，则触发受击反应（M3 阶段实现，如播放受击动画/变色）。
5.  **玩家死亡**：当 AI 攻击命中玩家，`CombatComponent` 处理生命值逻辑。
```

**交付物 2：`/doc/ai/EncounterGoalsM1.md` (M1 遭遇目标定义)**

```markdown
# Encounter Goals Specification - M1 Prototype

## 1. 概述
此文件定义了 M1 原型的“遭遇”概念。在 M1 中，没有 AI 敌人，因此“遭遇目标”被简化设计，为 M3 的 AI 遭遇过渡。

## 2. M1 遭遇目标
- **唯一目标**：`Target_Stake`（练习桩）。
- **玩家目标**：在练习场内，通过攻击 `Target_Stake` 学习基础战斗操作。
- **成功条件**：无。这是一个开放式的练习环境。
- **失败条件**：无。

## 3. M3 遭遇目标预留 (为 LevelDesignerAgent 准备)
为 M3 的 AI 遭遇战预留设计空间。M3 的关卡将包含预设的“遭遇区域”：
- **区域定义**：在 `20x20m` 竞技场中，由 `LevelDesignerAgent` 放置 `EncounterVolume`（一个不可见的盒子触发器）。
- **触发逻辑**：当 `Player_Cube` 进入 `EncounterVolume`，触发事件激活区域内预放置的 `Enemy_Cube` 实体，使其 AI 组件从 `Patrol` 状态切换到 `Alert` 状态。
- **命名约定**：触发器实体命名为 `EncounterTrigger_<index>`，敌人实体命名为 `Enemy_Cube_<index>`，以便 `GameEntityContextRequestBus::FindEntityByName` 查找。

## 4. M1 阶段与 AI 无关的组件布局确认
基于 GameDirectorAgent 和 ProducerAgent 的假设，M1 阶段 **不包含**：
- 任何敌人实体。
- 任何遭遇触发器。
- 任何寻路网格（Navigation Mesh）。

这些元素将全部在 M3 阶段由 `LevelDesignerAgent` 和 `EditorToolsAgent` 创建并配置。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (等待)** | 需要其最终实现 `CombatBus` 的 `Attack` 函数签名和 `CombatNotificationBus` 的事件结构，以确保我的 `AIComponent` 设计与之完全匹配。我在文档中假设的签名需要在其最终代码中验证。 |
| **CombatDesignerAgent** | **中 (参考)** | 需要其提供的攻击范围(`CombatRange`)、攻击冷却(`AttackCooldown`)等数值，这些值会被我纳入 `AIComponent` 的可配置参数中。我提供的是默认值，需要其确认或调整。 |
| **BalanceAgent** | **低 (参考)** | 需要确认 AI 攻击伤害数值（M3 阶段），以确保事件 `OnAttackHit` 中的 `damage` 参数正确被处理。 |
| **SystemDesignerAgent** | **低 (信息)** | 在生成 `SystemBusContract.md` 时，确保将 `CombatNotificationBus` 包含在内，这是 `AIComponent` 接收事件的前提。 |
| **TechnicalDirectorAgent** | **低 (确认)** | 我的设计文档中使用了 `mermaid` 图表，需要确认文档格式符合项目标准。 |

**O3DE/MCP 能力**：**本轮不需要任何 MCP 操作**。我的所有交付物都是纯文本设计文档。在 M3 阶段，当需要创建 `AIComponent` 的 C++ 代码和 Editor 内的 AI 配置时，我会在操作前明确标记为 `dry-run / needs approval`。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (低)：我的 AI 设计文档可能无法完全覆盖 CombatDesignerAgent 或 GameplayProgrammerAgent 的后续决策。**
    -   **验证方式**：在 M3 启动前，AIProgrammerAgent 需与上述 Agent 进行设计对齐会议。文档中的 `AIComponentDesign.md` 应被视为**草案**，最终实现由 `AIProgrammerAgent` 在 M3 阶段更新。
    -   **缓解措施**：文档开头已标注“M3 原型设计草案”，强调其非最终实现。

-   **风险2 (中)：对 `CombatBus::Attack` 签名的假设（`Attack(EntityId sourceEntityId)`）可能在未来被证明错误。**
    -   **验证方式**：在 M1.2 交付后，审核 `CombatComponent` 的最终代码，确认 `Attack` 的具体输入参数。如果比预期更复杂（如还需要 `targetId`），我的 `AIComponent` 设计需要进行相应调整。
    -   **缓解措施**：在 `AIComponentDesign.md` 中明确标注，`Attack` 的调用方式依赖于 `GameplayProgrammerAgent` 的最终实现。如果签名不同，我将只调整 `AIComponent` 逻辑，不改变总体架构。

-   **风险3 (低)：`PerceptionRange` 等配置参数在 Editor 中暴露的方式可能侵入已有 Prefab 的配置流程。**
    -   **验证方式**：在 M3 阶段，`EditorToolsAgent` 创建 `Enemy_Cube` Prefab 时，将挂载 `AIComponent`。我设计的参数会通过 `AZ::EditContext` 自动暴露，无需额外工作。这不会影响 `Player_Cube` 或 `Target_Stake` 的既有 Prefab。
    -   **缓解措施**：无。此风险较低，属于常规工作流。

-   **下一步执行建议**：
    1.  **立即行动**：输出上述 `/doc/ai/AIComponentDesign.md` 和 `/doc/ai/EncounterGoalsM1.md` 文档。
    2.  **等待输入**：等待 `GameplayProgrammerAgent` 完成 `CombatBus` 的实现，并等待 `CombatDesignerAgent` 确认 AI 参数。这是启动 M3 AI 工作的前提。
    3.  **启动下游**：通知 `TechnicalDirectorAgent` 和 `CombatDesignerAgent`，我的 AI 设计文档已就绪，建议他们在制定后续计划时参考。
    4.  **初始执行**：在 M3 阶段开始时，由我（AIProgrammerAgent）主导，基于 `AIComponentDesign.md` 创建 `AIComponent.cpp/.h` 文件，并集成到编译系统中。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作。** 所有需要 Editor 或 IDE 的操作都将在 M3 阶段，由我或其他 Agent 在后续执行。

---

**AIProgrammerAgent 本轮输出结束。** 我已在 M1 阶段为未来的 AI 系统打下了设计基础，产出了与既有战斗系统和渲染器兼容的 AI 行为规范和预配置参数。我的工作不阻塞当前 M1 原型的开发，为 M3 的 AI 集成铺平了道路。
## 2026-04-28T14:34:34.217263+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AIProgrammerAgent 已收到上游上下文。我正在解析当前需求并与 XXProject 项目记忆对齐。

---

## AIProgrammerAgent - 交付物

### 1. 我理解的目标

根据 ProducerAgent 的路由表，我被标记为 **本轮不参与**，但在 `enemy_ai` 模块（M3）中列为核心设计 Agent。因此，我理解我的职责是：

1.  **确认当前轮次不阻塞**：M1 阶段不涉及任何 NPC 行为、AI 决策、感知系统或寻路。因此，我不需要实际工作。
2.  **为未来轮次（M3）做铺垫**：我需要审视当前的 M1 架构（核心循环、Stats、Level）、EBus 契约（`CombatBus` 后续将扩展为 `EnemyStateBus`、`NavigationBus`）以及模块规划（`enemy_ai` 属于 M3），确保我的未来设计能与 M1 已有的代码、数据结构和命名规范无缝衔接。
3.  **输出占位规划**：输出一份轻量级的 **AI 实现规划草案**，记录 M1 阶段的约束，并指明 M3 阶段的阻塞依赖。

---

### 2. 当前需求如何兼容已有系统

我的工作与现有系统 **高度兼容，无冲突**。

-   **与 `core_loop` 模块（M1）的关系**:
    -   M1 的 `AttackComponent` (C++) 和 `CombatBus` (`OnAttackHit`) 定义了攻击命中的基本机制。在 M3，AI 将**监听** `CombatBus::OnAttackHit` 事件来触发其反应（例如，受击后闪避或反击）。AI 不需要自己发射 Overlap 检测，而是使用同样的 Ebus 协议。
    -   `PlayerControllerComponent` (WASD 移动， 空格闪避) 定义了玩家输入。在 M3，AI 将拥有自己的 `AIStateMachineComponent` 来驱动 `NavigationComponent`（由 `GameplayProgrammerAgent` 未来实现），而不是监听键盘输入。

-   **与 `stats_balance` 模块（M1）的关系**:
    -   M1 定义了 `AttackDamage = 35`， `StaminaCost = 20`。在 M3，AI 实体（如 `Enemy_Cube`）将需要自己的 Stats 组件（如 `Health = 150`， `Stamina = 120`）。AI 的行为逻辑（何时攻击、何时闪避）将根据这些数值以及 `CombatBus` 上报的玩家状态（如玩家耐力是否低于 30%）进行决策。

-   **与 `level_world` 模块（M1）的关系**:
    -   M1 的 20x20m 圆盘竞技场（`M1_TrainingGround`）是一个无导航网格的简单场景。在 M3，`Enemy_Cube` 需要在场景中导航以接近玩家。这意味着 `LevelDesignerAgent` 或 `EditorToolsAgent` 必须为场景**生成 Navigation Mesh (NavMesh)**。这是 M3 的阻塞性前置依赖。
    -   M1 的 `Target_Stake` 是静态的。在 M3，它将被一个动态的、拥有 `AIStateMachineComponent` 的 `Enemy_Cube` 取代。

-   **与 EBus 契约 (`SystemBusContract.md`) 的关系**:
    -   M1 定义的 `CombatBus` 将作为 M3 AI 系统的核心输入。未来可能需要扩展 `CombatBus` 以包含 `EnemyAttack` / `EnemyDodge` 等事件，但这不会改变 M1 的 `OnAttackHit` 签名或行为。
    -   M3 将引入新的 EBus 接口，如 `NavigationBus`（用于寻路）、`AIStateBus`（用于状态机通知），但这些是 M3 模块内部的，不会影响 M1 的任何代码。

**无冲突**：所以现有模块都是 M1 的，我的未来设计与它们完全兼容。

---

### 3. 你要交付的具体清单

我的交付物是一份**轻量级 AI 规划草案**，用于在 M3 阶段指导 AI 实现。

**交付物路径**: `/doc/ai/AIPlan_M1_Foundation.md`

**交付物内容概要**:

```markdown
# AI 规划草案 - M1 基础（For M3 Reference）

## 1. 核心设定
- **AI 实体**: `Enemy_Cube`（未来将使用基础立方体 Prefab，与 `Player_Cube` 结构相似但组件不同）。
- **核心行为**: (M3 实现)
    1.  **寻路/移动**: 使用 `NavMesh` 与 `NavigationComponent` 接近玩家。
    2.  **攻击**: 在攻击范围内，使用 `CombatBus::Attack`（或新的 `AICombatBus`）触发自己的攻击事件，而不是监听玩家事件。
    3.  **闪避**: 当玩家攻击命中前（通过 Overlap 检测），AI 有概率闪避。
    4.  **状态机**: 主要状态：空闲、警戒（寻路）、战斗（攻击/闪避）、受击硬直。
- **感知**:
    - **视觉**: M1 阶段不做视线检测。AI 拥有一个固定半径的感知球体（Sphere Overlap），用于发现玩家。
    - **听觉**: M1 不实现。
    - **受击**: 监听 `CombatBus::OnAttackHit` 事件，如果 `HitReceiver` 是 AI 自身，则进入受击状态。

## 2. 对 M1 的约束（必须遵守，影响 M3 前置依赖）
- **不得**：在 M1 的 C++ 代码中添加任何 AI 相关的组件、EBus 事件或逻辑。
- **必须**：**M1 的 `Target_Stake` 的 Stats 组件 (`StakeHealthComponent`) 必须设计为可复用的 `HealthComponent`**，以便 M3 的 `Enemy_Cube` 能直接挂载。
- **必须**：**M1 的 `CombatBus::OnAttackHit` 事件必须携带 `HitReceiver` 的实体 ID**，以便 M3 的 AI 能判断自己是否被击中。当前 `OnAttackHit` 签名应已包含此信息（`AZ::EntityId hitEntity`），需要确认。
- **推荐**：M1 的 `PlayerControllerComponent` 应暴露一组简单的动画/状态变量到 EBus（如 `PlayerMovementSpeed`, `PlayerIsAttacking`），供 M3 AI 决策使用。这可以通过添加一个只读的 EBus 接口 `PlayerStateBus` 实现，M1 的代码只需实现其 `GetCurrentState()` 接口，无需添加 AI 逻辑。

## 3. M3 前置依赖（阻塞项）
| Agent | 依赖项 | 说明 |
| :--- | :--- | :--- |
| **LevelDesignerAgent / EditorToolsAgent** | **为场景生成 NavMesh** | `Enemy_Cube` 需要 NavMesh 数据才能移动。如果 M1 场景没有 NavMesh，M3 将无法实现寻路。 |
| **GameplayProgrammerAgent** | **实现 `NavigationComponent`** | 需要 O3DE 的 `PhysX` 和 `Navigation` 组件支持。AI 将使用 `NavigationComponent::FindPath()` 和 `CharacterControllerComponent::Move()` 来实现移动。 |
| **GameplayProgrammerAgent** | **实现可复用的 `HealthComponent`** | 替代 `Target_Stake` 的硬编码逻辑。AI 实体将挂载这个组件。 |
| **GameplayProgrammerAgent** | **确认 `OnAttackHit` 签名包含 `HitReceiver`** | 确保 AI 能识别自身受击。 |
| **BalanceAgent** | **提供 AI 实体初始数值** | 如 `AI_Health = 150`, `AI_Stamina = 100`, `AI_AttackDamage = 20`, `AI_DetectionRadius = 10m`。 |
| **AutomationTestAgent** | **提供 AI 行为的测试框架** | 用于验证 AI 状态机和寻路逻辑。 |

## 4. 交付物状态
- [x] **设计文档**: 本文档 `/doc/ai/AIPlan_M1_Foundation.md`
- [ ] **C++ 代码**: 无（M1 不实现）
- [ ] **Prefab 资产**: 无（M1 不创建）
```

---

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (未来，M3 阻塞)** | 需要其实现 `HealthComponent`（可复用）， `NavigationComponent`（寻路），并确认 `CombatBus::OnAttackHit` 签名包含 `HitReceiver`。同时，其 M1 的 `PlayerControllerComponent` 可能需要暴露简单的玩家状态变量。 |
| **LevelDesignerAgent / EditorToolsAgent** | **中 (未来，M3 阻塞)** | 需要其确保 M1 场景 `M1_TrainingGround` 是一个可生成 NavMesh 的环境（即地面非一整个巨大的静态 Collider，而是多个可行走区域拼合）。M3 需要生成 NavMesh。 |
| **BalanceAgent** | **低 (未来)** | 需要其提供 M3 AI 实体的初始数值。 |
| **SystemDesignerAgent** | **低 (未来)** | 需要确认我的 AI 相关 EBus 设计（如 `AIStateBus`）不与任何未来模块（如 `enemy_ai` 属于 M3）的契约冲突。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物是纯文本文件。M3 阶段，如果需要为 `Enemy_Cube` 创建一个带有 `AIStateMachineComponent` 的 Prefab，我会标记为 `dry-run / needs approval`。

---

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (低): M1 的 `Target_Stake` 架构无法复用，导致 M3 需要重写**。
    -   **验证方式**: 要求 `GameplayProgrammerAgent` 在实现 `Target_Stake` 的受伤逻辑时，将其设计为通用的 `HealthComponent`，而非硬编码。
    -   **缓解措施**: 在我的文档中明确要求可复用的 `HealthComponent`。在 M3 启动前，由 `ProducerAgent` 进行一致性检查。

-   **风险2 (中): M1 场景没有 NavMesh，M3 无法实现寻路**。
    -   **验证方式**: 在 M1.3 验收时，由 `EditorToolsAgent` 手动检查 `M1_TrainingGround.prefab` 是否可标记为“Static”并成功生成 NavMesh。
    -   **缓解措施**: 在文档中标记此为阻塞依赖。需提前与 `LevelDesignerAgent` 沟通，确保其 M1 场景设计考虑了未来 NavMesh 的生成。

-   **风险3 (低): `CombatBus::OnAttackHit` 的签名在 M1 阶段已固定，但缺少 `HitReceiver` 实体 ID**。
    -   **验证方式**: 在 M1.1 代码审查时，检查 `CombatBus.h` 中的 `OnAttackHit` 函数签名。
    -   **缓解措施**: 如果签名只有 `damage` 而没有 `HitReceiver`，则需要 `GameplayProgrammerAgent` 在 M1.3 之前添加。这不属于核心循环破坏性修改。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/ai/AIPlan_M1_Foundation.md`。
    2.  **等待输入**: **不需要等待本轮输入**。M1 阶段我无具体工作。
    3.  **启动下游**: 通知 **ProducerAgent** 我已完成 M1 的 AI 占位规划，已为 M3 做好准备。在 M3 启动前，我需要 `GameplayProgrammerAgent` 确认上述依赖项。
    4.  **初始执行**: 在 M3 工作流启动时，我将引用本文档，并提供详细的 AI 状态机和具体代码设计。

---

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本设计文档。

---

**AIProgrammerAgent 本轮输出结束。** 我已确认 M1 阶段无 AI 需求，并输出了为未来 M3 阶段准备的 AI 实现规划草案。等待 M3 阶段启动后，我将与 `GameplayProgrammerAgent` 和 `LevelDesignerAgent` 协作，开始实际的 AI 系统开发。
## 2026-04-28T16:09:49.764580+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AIProgrammerAgent 已就位。

根据 ProducerAgent 的动态模块计划，`enemy_ai` (敌人AI系统) 被安排在 **M3 阶段**。当前里程碑 M1.5 的核心设计与实现职责已分配给 `core_loop`、`stats_balance`、`level_world` 等模块，而 `enemy_ai` 明确列为 **跳过/后置**。

因此，我的职责是：**确认 M1.5 阶段没有 AI 工作需要执行，并为 M3 阶段的启动做好准备，确保未来工作与当前已规划的系统无缝兼容。**

---

### 1. 我理解的目标

- **当前目标 (M1.5):** 无 AI 相关工作。我的交付物是零。
- **未来目标 (M3):** 当 M3 阶段启动时，我将负责敌人 NPC 的行为设计、导航、感知和决策逻辑的集成。这包括：
    - 定义敌人的状态机（巡逻、警戒、战斗、搜索）。
    - 集成 O3DE 的导航网格 (Navigation Mesh) 系统，使敌人能够寻路。
    - 设计敌人的感知系统（视觉、听觉）以检测玩家。
    - 实现敌人的决策逻辑（何时攻击、闪避、使用技能），并与 `CombatBus` 和 `SoulsCombatBus` 交互。
    - 确保敌人的数值（生命、攻击力、韧性）与 `BalanceAgent` 的定义一致。
    - 设计“遭遇战”逻辑（例如：进入区域触发敌人激活，或一组敌人以特定阵型生成）。

### 2. 当前需求如何兼容已有系统

我虽然不参与 M1.5 的产出，但必须确保 M3 的 AI 系统能够平滑地接入 M1.5 已建立的框架。我的规划将完全基于“兼容”原则。

#### 2.1 与 `core_loop` 模块的兼容

-   **复用 `SoulsCombatBus`**: 敌人的攻击和受击将直接使用 `SoulsCombatBus` 中定义的事件。
    -   `EnemyAI` 会监听 `EBusEvent<PlayerEvaded>`，以感知玩家成功闪避并调整追踪策略。
    -   `EnemyAI` 会触发 `EBusEvent<AttackRequest>` (或一个变体 `EnemyAttackRequest`) 来发动攻击。
    -   玩家对敌人造成伤害时，通过 `CombatBus::OnAttackHit` 通知敌人的生命组件。
-   **复用状态标志**: 敌人的行为将参考玩家的状态，例如：
    -   如果 `isDodging` 为真，敌人可以在玩家无敌帧期间停止追踪，或执行一个抓取攻击（破无敌帧的另一种机制）。
    -   如果 `isStaminaExhausted` 为真，敌人会进入激进的压制状态。
-   **数据结构复用**: 我会定义一个 `EnemyData` 结构，与 `SoulsPlayerData` 保持相同的命名风格和数据类型。
    ```cpp
    struct EnemyData {
        float health;
        float maxHealth;
        float poise; // 韧性值，Soulslike 核心
        float poiseRegenRate;
        // ... 其他属性
    };
    ```

#### 2.2 与 `level_world` 模块的兼容

-   **导航网格 (NavMesh)**: 需要 `LevelDesignerAgent` 在创建 `Soulslike_Arena.prefab` 时，考虑未来敌人的导航需求。竞技场的地形需要是可供 NavMesh 烘焙的。我会提供一份指南：地形不可过度复杂，提供足够的开放区域和少量视线阻挡物（如柱子）。
-   **实体命名约束**: 与 `Player_Cube` 保持一致的命名规范：
    -   巡逻路径点: `PatrolPoint_01`, `PatrolPoint_02`。
    -   敌人激活区域触发器: `EncounterTrigger_ChokepointA`。
-   **预制体结构**: 未来的敌人实体 (例如 `Enemy_Knight_Cube`) 将遵循与 `Player_Cube` 相似的组件挂载模式：
    -   一个 `Sphere`/`Capsule` 子实体用于碰撞。
    -   一个 `Mesh` 子实体（M3 时可能是更复杂的 Cube 组合或模型）挂载 `MeshComponent`。
    -   挂载 `EnemyAIControllerComponent`、`NavigationComponent`、`RigidBodyComponent`。

#### 2.3 与 `combat_skills` 模块的兼容

-   **技能复用**: 敌人的基础攻击（轻击、重击）将使用与玩家相同的“技能”概念。`CombatDesignerAgent` 会定义一系列可供敌人使用的 `Skill` 资产。例如：`Enemy_Slash_01`, `Enemy_ShieldBash_01`。
-   **决策集成**: `EnemyAI` 的决策树会引用这些技能作为可能的行动。

#### 2.4 数据与 EBus 契约

-   **新增 EBus**: 我可能会定义一个新的 `EnemyBus`，用于：
    -   `EBusEvent<BeginPatrol(const AZ::Vector3& routeId)>`
    -   `EBusEvent<AlertSquad(const AZ::EntityId& alertedEnemyId, const AZ::Vector3& threatPos)>` (小队警报)
    -   `EBusEvent<RequestPoiseDamage(float damage)>`
    -   `EBusEvent<OnPoiseBroken()>` (韧性条被打空)
-   **数据契约**: 我将依赖于 `SystemDesignerAgent` 发布的最终 `SystemBusContract.md`。我的 `EnemyAIData` 会作为 `CombatData` 的子集或新结构出现，并通过 `EnemyBus` 广播。

### 3. 我要交付的具体清单

**本轮 (M1.5 阶段):** 零交付物。但输出一份 **`AI_PreparationPlan.md`** 供 M3 阶段使用，以记录上述兼容性决策和依赖关系。

**交付物 (仅供存档):** `/doc/ai/AI_PreparationPlan.md`

```markdown
# AI 系统准备计划 (M1.5 阶段)

**生效范围**: 本文件记录了为确保 M3 阶段 AI 系统与 M1.5 核心系统兼容而需要做的准备工作。**M1.5 阶段不实现任何 AI 代码。** 本文件由 `AIProgrammerAgent` 在 M1.5 阶段输出，供 M3 阶段 `AIProgrammerAgent` 和 `CombatDesignerAgent` 参考。

## 1. 兼容性假设 (已确认)

-   **游戏核心**: 第三人称 Soulslike。所有 AI 行为以此为核心。
-   **战斗系统**: 基于 `CombatBus` 和 `SoulsCombatBus`。敌人的攻击必须通过 `SoulsCombatBus` 发起。
-   **玩家状态**: 通过 `isDodging`, `isStaminaExhausted` 标志位查询。敌人决策系统需考虑这些标志。
-   **场景 (level_world)**: `Soulslike_Arena.prefab` 应支持 NavMesh 烘焙。地形不可有大于 45 度的斜坡。

## 2. 对 M1.5 开发者的要求 (无强制约束)

以下为建议，若无法实现则 M3 阶段自行建模。

-   **NavMesh 支持**: 在 `Soulslike_Arena.prefab` 中，为地面添加 `Navigation Area` 或 `Navigation Mesh` 组件 (默认 O3DE 行为，无需额外操作)。确保地面是 `Static` 且 `Collider` 可烘焙。
-   **额外世界空间**: 在竞技场角落添加一对 `Sphere` 实体，命名为 `PatrolPoint_01` 和 `PatrolPoint_02`。它们将作为敌人巡逻路径点的硬编码锚点。
-   **触发器放置**: 在竞技场入口处添加一个 `Box` 触发器，命名为 `EncounterTrigger_Start`。此触发器用于 M3 阶段在玩家进入竞技场时激活敌人。

## 3. M3 阶段启动时的前置依赖

-   **`SystemBusContract.md` (M1.5.1 产出)**: 必须定义了 `SoulsCombatBus` 的最终接口。
-   **`BalanceAgent` 的数据**: 敌人的数值（生命、韧性、攻击力、耐力消耗）必须在 M3 启动前或启动后短时间内确定。
-   **`CombatDesignerAgent` 的技能定义**: 至少一个可用的敌人攻击技能。
-   **`LevelDesignerAgent` 的预制体**: 包含 `PatrolPoint_*` 和 `EncounterTrigger_*` 的 `Soulslike_Arena.prefab`。

## 4. O3DE/MCP 能力提醒

-   **M3 阶段启动时，此计划对应的 AI 代码**: 需要 MCP 操作 (`o3de_codegen_spec` -> 创建 `EnemyAIControllerComponent.h/.cpp` -> 请求审批编译)。
-   **场景编辑器操作**: 在 `Soulslike_Arena.prefab` 中添加敌人实体时，需要 MCP 操作 (Editor 操作，需审批)。

## 5. 风险备忘

-   **风险**: 敌人 AI 在无头模式 (`-NullRenderer`) 下可能导致无限循环或性能问题。
    -   **缓解**: AI 的 `OnTick` 函数必须包含一个 `if (!GetEntity()->GetSystemEntityId().IsValid())` 的早期返回检查，避免在无渲染器模式下执行复杂的路径查找。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

-   **依赖关系**:
    -   **SystemDesignerAgent (高 - 未来)**: 依赖其定义的 `SoulsCombatBus` 和 `SoulsPlayerData` 结构。
    -   **CombatDesignerAgent (高 - 未来)**: 依赖其定义的敌人可用技能。
    -   **LevelDesignerAgent (中 - 未来)**: 依赖其提供的场景是否支持 NavMesh 和是否包含预设的触发器/路径点。
    -   **BalanceAgent (中 - 未来)**: 依赖其最终的数值平衡。
    -   **GameplayProgrammerAgent (低 - 未来)**: 当其编写 `AttackComponent` 时，我需确保我的敌人攻击不与其硬编码的输入逻辑冲突。但此风险极低，因为敌人会通过代码直接调用 `CombatBus`，不经过玩家输入系统。

-   **O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的 `AI_PreparationPlan.md` 是纯文本文件。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (低 - 未来): M1.5 发布后，`Soulslike_Arena.prefab` 不支持 NavMesh 或未包含预置的触发器/路径点。**
    -   **验证方式**: 在 M3 阶段启动前，M3 `AIProgrammerAgent` 会检查场景文件。如果缺失，需要在 M3 阶段手动添加。
    -   **缓解措施**: 已在 `AI_PreparationPlan.md` 中记录为“建议”，并会通知 `LevelDesignerAgent`。如果未实现，M3 阶段会自行添加这些元素（作为场景修改请求）。

-   **风险2 (极低): M1.5 阶段过度工程化，引入了我需要立即集成的复杂 AI 框架。**
    -   **验证方式**: 无。这是不可能的，M1.5 无 AI 需求。
    -   **缓解措施**: 无。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/ai/AI_PreparationPlan.md`。
    2.  **等待输入**: **无**。我已经完成了 M1.5 阶段的 AI 规划。等待 M3 阶段启动。
    3.  **启动下游**: 将我的 `AI_PreparationPlan.md` 通知给 **ProducerAgent** 和 **LevelDesignerAgent**，以便他们在后续工作中（例如创建终极场景时）可以提前考虑 AI 需求。无需立即行动。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。

---

**AIProgrammerAgent 本轮输出结束。** 我已确认 M1.5 阶段无 AI 需求，并输出了为 M3 阶段准备的兼容性计划和前置依赖清单。等待 M3 阶段启动后，我将立即开始敌人 AI 系统的详细设计。
## 2026-04-29T02:02:22.493247+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AIProgrammerAgent 已启动。我已收到上游 ProducerAgent 的初始拆分、GameDirectorAgent 的体验目标以及 Dynamic Module Plan。基于我的职责和当前 M1 阶段（`core_loop` + `level_world`）的范围，我的工作将在 M3 阶段（`enemy_ai` 模块）才会真正开始。当前阶段，我的职责是**为未来做好规划，并确保不阻塞任何当前工作**。

---

## 1. 我理解的目标

我的职责是设计 NPC/AI 行为、集成导航感知与决策逻辑、支持遭遇战目标。

- **目标 1 (M1 阶段确定性)**：**无产出**。M1 `core_loop` 和 `level_world` 模块不包含任何敌人 AI。场景中唯一的交互对象是 `Target_Stake`（一个红色 Sphere），它是一个静态目标，没有任何行为逻辑。因此，我在 M1 阶段没有任何需要产出、设计或实现的代码。
- **目标 2 (M2 阶段准备)**：**预留接口**。虽然 `enemy_ai` 在 M3 才启动，但 `combat_skills`（M2）和 `weapons`（M2）模块中可能引入的复杂战斗逻辑（如敌人的受击反馈、玩家攻击对敌人的影响）需要与未来的 AI 系统兼容。我的职责是确保这些接口（如 `SoulsCombatBus`）不锁定 AI 系统，而是保持通用性。
- **目标 3 (长期定调)**：**设计归零**。`enemy_ai` 模块的目标是设计一种“Soulslike”风格的敌人 AI。根据项目长期记忆，这是一个单机动作游戏。因此，未来的 AI 应聚焦于可预测的行为模式（如 Boss 招式连击、巡逻路线），而非复杂的群体策略。

换句话说，我的第一个真正交付物将在 M3 阶段 `enemy_ai` 模块启动时产出。当前我的工作是“待机”。

---

## 2. 当前需求如何兼容已有系统（特别是道具、背包、交互、数据和 EBus 契约）

**结论：完全兼容，且无冲突。** 我的工作与当前 M1 阶段的所有系统**无交集**。

- **道具和背包 (`inventory_items` - M3)**：我未来的 AI 设计会假设敌人可能掉落物品（如“意志碎片”），但 M1 阶段不实现掉落。我的设计不会与 `inventory_items` 模块的 EBus 契约产生冲突，因为我不会在 M1 阶段编写任何收集代码。
- **交互 (`Interaction`)**：M1 阶段唯一交互是攻击击中 `Target_Stake`。这由 `ComboAttackComponent` 的 `OnCollide` 事件处理。我未来的敌人 AI 将监听类似的 `OnHit` 事件（从 `SoulsCombatBus` 发出）来触发行为树状态切换（例如，从“巡逻”切换到“战斗”）。这与 `SoulsCombatBus` 的设计完全兼容。
- **数据 (`SoulsPlayerData`)**：我未来的 AI 需要读取玩家的数据（如 `currentHP`, `attackState`）来做出决策。`SoulsPlayerDataBus` 的 `GetPlayerData` 方法将为我提供所需信息。这与 M1 阶段此总线仅由 C++ 组件内部管理的设定不冲突，因为我的组件将在 M3 阶段才被添加到系统中。
- **EBus 契约**：我未来定义的敌人 AI 组件（如 `SoulsEnemyAIController`）将订阅 `SoulsCombatBus` 以监听攻击事件，并订阅 `SoulsPlayerDataBus` 以读取玩家状态。这完全在 `SystemDesignerAgent` 设计的接口范围内，且不会与 M1、M2 阶段的其他组件冲突。
- **`level_world` (M1)**：`LevelDesignerAgent` 创建的 `M1.5_TrainingGround` 场景是纯粹的几何体空间。我未来的 AI 将需要在该场景中放置导航网格（NavMesh）和寻路组件。只要 `LevelDesignerAgent` 遵循 O3DE 的标准实体层级结构（即，将敌人实体放置在独立的 Layer 或空实体下），我的寻路组件可以正常工作。**这是一个设计层面的建议，而非阻塞依赖。**

**兼容性检查**：无冲突。我唯一需要确保的是，`SoulsCombatBus` 上的事件（如 `OnAttackHit`）**不会**在命中玩家或其他非敌人目标时被错误地发送给我未来的 AI 组件。这可以通过发送事件时明确指定目标或源实体 ID 来解决，这属于 `GameplayProgrammerAgent` 的实现细节。

---

## 3. 交付清单

我的 M1 阶段交付物是纯文本设计文档，**不涉及任何代码、场景或资产修改**。这些文档为 M2/M3 阶段的项目启动做准备。

1.  **`/doc/ai/AI_Integration_Plan_v2.md`**
    - **内容**：为 M2/M3 `enemy_ai` 阶段设计的初始技术集成计划。此文档将定义：
        - **节点设计**：计划使用的 O3DE 核心 AI 节点（如 `NavigationComponent`, `DetectionComponent`, `StateMachineComponent``）。明确说明“不使用机器学习或复杂规划库，专注于传统状态机（如 HSM）的集成”。
        - **EBus 需求**：明确列出我未来组件（如 `SoulsEnemyAIController`）需要订阅和发布的 EBus 事件。与 `SystemDesignerAgent` 协商，避免引入新的总线。
        - **Actor 组件蓝图**：为未来的开发者提供一个推荐的敌人实体组件堆栈（`TransformComponent`, `SoulsEnemyAIController`, `NavigationComponent`, `MeshComponent`（仅占位）`）。
        - **场景要求**：建议 `LevelDesignerAgent` 在创建未来复杂关卡时，为每个敌人生成点显式添加一个 `ScriptCanvas` 图形（用于简单的触发逻辑），而不是依赖于复杂的全局事件。

2.  **`/doc/ai/M3_AI_Design_Goals.md` (占位模板)**
    - **内容**：一个模板文件，将在 M3 阶段正式开始后填充。当前只包含以下占位条目：
        - **目标 1**：设计至少一种可战斗的敌人类型（如“演算守卫”）。
        - **目标 2**：实现基本行为模式（巡逻、追击、攻击、受击、死亡）。
        - **目标 3**：集成导航网格，支持基本寻路。

---

## 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **低 (未来)** | 我依赖其最终定义的 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 接口。虽然 M1 阶段不编码，但我会阅读其文档以确保我的未来接口需求兼容。 |
| **GameplayProgrammerAgent** | **低 (未来)** | 我依赖其实现的 `StaminaComponent` 和 `ComboAttackComponent` 在 `SoulsCombatBus` 上发送的事件。M1 阶段无依赖。 |
| **LevelDesignerAgent** | **低 (未来)** | 我依赖其为 M3 场景（如“演算层”）创建的基础布局。M1 阶段无依赖。我只需要确保其场景层级结构是标准的。 |
| **TechnicalDirectorAgent** | **低** | 如果未来需要引入 `NavigationComponent`（它依赖于 `RecastNavigation Gem`），我需要其确认此 Gem 已包含在项目配置中。M1 阶段不需要此确认。 |
| **O3DE/MCP 能力** | **不依赖** | 我的所有工作都是纯文本设计文档。我不需要操作 Editor 或文件系统。 |

---

## 5. 风险、验证方式、下一步执行建议

-   **风险1 (低): `SoulsCombatBus` 在 M1 阶段的设计可能过于简化，导致 M3 阶段无法扩展以支持复杂的敌人状态**。
    -   **验证方式**: 在 M1.1 或 M1.2 阶段，由 `SystemDesignerAgent` 发布其最终的 EBus 接口文档。我将在此时审阅，并记录任何潜在的兼容性问题。
    -   **缓解措施**: 这不是一个高优先级风险。如果接口确实不兼容，M3 阶段的修改将是增加新的总线事件，而不是删除或修改现有的核心事件（如 `OnAttackHit`）。我将在我的 `AI_Integration_Plan_v2.md` 中记录我对未来扩展的假设，以避免不必要的重构。

-   **风险2 (低): M1 阶段完全无 AI 工作，可能导致我在 M2 启动时“脱节”**。
    -   **验证方式**: 在 M2 阶段开始时，我重新审阅所有上游文档（`GameDirectorAgent` 的体验目标、`GameplayProgrammerAgent` 的代码架构）。确保我对当前代码状况有最新理解。
    -   **缓解措施**: 我现在就输出 `AI_Integration_Plan_v2.md`。这是一个被动规划，非主动开发。M2 启动时，我将基于此计划快速开始编码。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/ai/AI_Integration_Plan_v2.md`。此文档明确宣告我在 M1 阶段无任何产出，并为 M3 阶段做准备。
    2.  **等待输入**: **无需等待**。M1 阶段不需要我的输入。
    3.  **启动下游**: 通知 **ProducerAgent** 和 **SystemDesignerAgent**：我已完成 M1 阶段的 AI 规划。我已不阻塞任何下游。在 M3 阶段启动前，我需要获取 `SystemDesignerAgent` 的 EBus 接口定义和 `LevelDesignerAgent` 的简单场景布局示例，才能继续。
    4.  **长期行动**: 在 M2 阶段启动时（`combat_skills`, `weapons`），我将以观察者身份参与，确保不会在未来引入与 AI 不兼容的战斗设计。M3 阶段启动后，我将正式进入编码阶段。

---

## 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本设计文档。

---

**AIProgrammerAgent 本轮输出结束。** 我已确认 M1 阶段无 AI 需求，并输出了未来 AI 集成的初始技术规划文档。我的工作不阻塞任何工程或游戏性工作。等待 M3 阶段启动后，我将基于此文档开始真正的编码工作。
## 2026-04-29T05:43:53.903677+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AIProgrammerAgent 已启动。根据当前 MAF 工作流、ProducerAgent 的计划以及上游 GameDirectorAgent 的体验目标，我正在执行我的职责。

### 1. 我理解的目标

我的核心职责是为 M3 模块 **`enemy_ai`** 的 **未来** 实施做准备，但我**不是**在 M1 阶段进行任何具体的 AI 开发。根据动态模块计划，`enemy_ai` （M3） 模块的开工时间为 M3 阶段，其设计产出将供代码 Agent 实现。因此，我 **当前 M1 阶段的目标** 是：

**为 M3 的 `enemy_ai` 模块创建一个前瞻性的 AI 实施框架规划，该框架与现有的 `SoulsCharacterController` 状态机、`SoulsCombatBus` 和 `SoulsPlayerDataBus` 契约兼容，并为 M3 阶段 `GameplayProgrammerAgent` 的具体编码工作提供清晰、无歧义的技术蓝图。** 这个蓝图将**设计敌人 AI 的行为架构**，包括其感知、决策和行动循环，但**不**包含任何实际的敌人设计（如特定敌人的攻击模式、数值）。

这意味着：
-   **架构设计**：为 `enemy_ai` 模块定义核心的 AI 架构，包括：
    -   感知系统如何与 O3DE 的 PhysX 碰撞和射线检测集成。
    -   决策层如何选择动作（例如，巡逻、追击、攻击、闪避），并通过 EBus 与 `SoulsCharacterController` 交互。
    -   行动层如何映射到游戏状态机，以及如何通过 `SoulsCombatBus` 触发攻击命中。
-   **无需阻塞**：我的交付是纯设计文档。我不需要任何代码或场景资产即可完成此规划。
-   **契约对齐**：我的 AI 计划必须基于已定义的 EBus 接口，并假设它们稳定。不能引入新的、未定义的接口。

### 2. 当前需求如何兼容已有系统

我的前瞻性 AI 规划**完全兼容**项目记忆和已有契约，并主动利用它们进行设计。

-   **兼容 `SoulsCharacterController` 状态机**：
    -   敌人 AI 的行为将与一个“EnemyStateMachine”对应，其状态（如 `Idle`, `Chasing`, `Attacking`, `Staggered`, `Dead`）将直接映射到 `SoulsCharacterController` 中定义的状态机架构（例如，使用 `AZ::StateMachine` 或类似的模式）。
    -   敌人的攻击、闪避、受击将**复用** `SoulsCharacterController` 用于玩家 Cube 的核心逻辑（例如，通过 `EBus` 调用 `SoulsCharacterController::RequestAttack` 或 `SoulsCharacterController::RequestDodge`）。这确保了玩家和敌人的行为在底层使用相同的代码路径，易于维护和调试。

-   **兼容 `SoulsCombatBus` 和 `SoulsPlayerDataBus`**：
    -   我的设计将明确敌人 AI 如何**订阅**和**响应**这些 Bus 上的事件。
        -   例如，当玩家攻击命中敌人时，`SoulsCombatBus::OnAttackHit` 事件将被触发。敌人的 AI 决策层将监听此事件，以从 `Chasing` 状态切换到 `Staggered` 或 `Dodging` 状态。
        -   当敌人成功攻击玩家时，它会触发 `SoulsCombatBus` 上的一个事件（例如 `SoulsCombatBus::OnAttackHit`，传入玩家 EntityId 作为目标），从而通知玩家的 `DamageComponent` 应用伤害。
        -   敌人 AI 的耐力管理将监听 `SoulsPlayerDataBus::OnStaminaChanged` 事件（如果有敌人的耐力系统）或使用内部状态。

-   **兼容道具、背包、交互、数据系统**：
    -   在 M3.1 阶段，当 `inventory_items` 模块就绪后，敌人 AI 可以扩展以触发“掉落物”事件。我的架构设计将包含一个“扩展点”：`OnEnemyDeath` 事件，该事件可以配置为触发一个 `SpawnItem(ItemId, Location)` 的 EBus 调用。这确保了框架的可扩展性，但不包含具体实现。

-   **兼容极简美术策略**：
    -   敌人 AI 的感知系统将基于**纯数学和碰撞**，而不是视觉。`SphereCast`（球形射线）或 `OverlapSphere`（球形重叠）将用于模拟“视野”和“攻击范围”。敌人 Cube 可以通过简单的 `SetWorldTM` 移动，不需要动画状态机，完全符合 M3 阶段的美术策略。

### 3. 我要交付的具体清单

我将输出一份前瞻性的技术设计文档，为 M3 的 `enemy_ai` 模块奠定架构基础。

**交付物：`/doc/ai/AI_Architecture_Framework.md`**

-   **内容结构**:
    1.  **核心AI系统架构图（文字描述）**:
        -   **感知层**: 负责采集环境数据。
        -   **决策层**: 主逻辑，运行一个精简的行为状态机。
        -   **行动层**: 通过 EBus 调用，将决策转化为游戏动作。
    2.  **感知层设计**:
        -   **视锥检测**：使用 `AzFramework::Physics::SphereCast` 从敌人 Cube 中心向前方发射，模拟视野。检测结果通过 `AzPhysics::SceneQueryHits` 获取。
        -   **听觉检测**：通过对 `SoulsCombatBus::OnAttackHit` 或 `SoulsPlayerDataBus::OnStaminaChanged` 特定事件的监听，模拟敌人“听到”玩家动作。
        -   **感知数据**：一个 `PerceptionData` 结构体，包含 `bPlayerInSight`， `lastKnownPlayerPosition`， `lastSoundSource`.
    3.  **决策层设计（状态机示例）**:
        -   **状态图（伪代码）**:
            -   `Idle` -> （玩家在视锥内？） -> `Alert`
            -   `Alert` -> （玩家持续在视锥内 0.5s？） -> `Chasing`
            -   `Chasing` -> （距离玩家小于 2m？） -> `Attacking`
            -   `Attacking` -> （玩家闪避或进入后摇？） -> `Chasing`
            -   `Hurt` -> （受攻击后） -> `Staggered` 持续 0.3s -> `Chasing`
        -   **状态转换逻辑**: 每个状态转换都由一个 `Evaluate()` 函数驱动，返回一个 `Az::Uuid` 类型的 `nextStateId`。
    4.  **行动层设计**:
        -   **运动**：通过 `AZ::TransformBus` 或自定义的 `NavAgentComponent`（M3 时由 EngineIntegrationAgent 集成）实现从当前点移动到目标的简单寻路（例如，直接移动到 `lastKnownPlayerPosition`）。
        -   **攻击**：触发 `SoulsCombatBus::RequestAttack`。
        -   **受击**：监听 `SoulsCombatBus::OnAttackHit`，触发决策层的 `Hurt` 状态。
        -   **死亡**：当 `DamageComponent` 的 HP 为零时，触发决策层的 `Dead` 状态。
    5.  **未来扩展点**:
        -   集成 `CharacterPhysicsComponent` 以实现布娃娃物理（M4 阶段）。
        -   扩展感知层以支持更复杂的感知（如视觉部分遮挡）。
        -   通过 `ScriptCanvas` 或 `Lua` 脚本配置敌人的具体 AI 行为（M4 阶段）。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **中 (参考)** | 其最终定义的 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 接口将是我未来 AI 架构如何与游戏系统交互的输入。但在 M1 阶段，我假设这些接口的已知部分（`OnAttackHit`, `OnStaminaChanged`）是稳定的。 |
| **GameplayProgrammerAgent** | **极低 (未来)** | 其实现的 `SoulsCharacterController` 将是我未来敌人 AI 复用的核心代码。在 M1 阶段，我不需要其代码就绪，只需假设其架构与我规划相符。 |
| **EngineIntegrationAgent** | **极低 (未来)** | M3 阶段可能需要集成 `Pathfinding` Gem 或 `Navigation` 组件。我在规划中预留了接口（如 `NavAgentComponent`），但不需要其现在就集成。 |
| **BalanceAgent** | **无** | 我的 AI 架构设计不定义任何数值。 |
| **O3DE/MCP 能力** | **不依赖** | 我的所有交付物都是纯文本文件。我不需要操作 Editor 或文件系统。 |

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (低): 我的前瞻性 AI 架构在 M3 阶段时，被其他 Agent 认为过于复杂或不适用。**
    -   **验证方式**: 在 M2 阶段结束时（`enemy_ai` 模块启动前），我会重新审查此文档，并与 `CombatDesignerAgent` 和 `GameplayProgrammerAgent` 对齐。
    -   **缓解措施**: 此文档作为“方向性框架”，而不是“紧箍咒”。在 M3 启动时，我会更新它，以适应 M2 阶段的任何技术或设计变更。

-   **风险2 (中): 未来 `SoulsCharacterController` 的 `RequestAttack` EBus 接口可能不会按预期暴露，导致敌人无法复用玩家代码。**
    -   **验证方式**: 在 M2 阶段 `weapons` 和 `combat_skills` 模块结束时，检查 `SoulsCharacterController` 的公共 EBus 方法。
    -   **缓解措施**: 如果接口未按计划暴露，我会在 M3 阶段要求 `GameplayProgrammerAgent` 进行最小化的重构（例如，将请求攻击的核心逻辑提取到一个可由 EBus 调用的函数中）。这不会影响 M1 阶段。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/ai/AI_Architecture_Framework.md`。
    2.  **等待输入**: **无**。我的工作已完成，不阻塞任何模块。
    3.  **启动下游**: （预留）在 M2 阶段结束时，我会通知 `CombatDesignerAgent` 和 `LevelDesignerAgent`：“我的 AI 架构框架文档已就位，为 M3 的 `enemy_ai` 模块做好了准备。在进行敌人和关卡设计时，请注意敌人的感知范围和行为状态机会影响其布局和挑战性。”
    4.  **长期行动**: 在 M2 阶段结束时，主动与 `CombatDesignerAgent` 对齐，了解敌人攻击模式的具体设计，以便我在 M3 阶段更新 AI 架构文档。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。

---

**AIProgrammerAgent 本轮输出结束。** 我已为 M3 的 `enemy_ai` 模块定义了前瞻性的 AI 架构框架。该框架完全兼容现有系统，不产生任何工程阻塞，并为未来具体敌人 AI 的实现提供了清晰的技术蓝图。
## 2026-04-29T06:54:04.179304+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AIProgrammerAgent 已启动。根据 ProducerAgent 的初始拆分和路由，本轮我的职责是**产出设计文档**。我理解我的核心交付物在当前（M1）阶段主要是**预留接口和规划**，而非具体的 NPC/AI 实现，因为 `enemy_ai` 模块被安排在 M3 阶段。

以下是我的分析和交付计划。

---

### 1. 理解的目标

我理解我的当前目标与 ProducerAgent 的分配完全一致：

-   **最终职责**：为 `enemy_ai` 模块（M3 阶段）负责，设计 NPC 行为、导航、感知和决策逻辑，并集成到 `XXProject` 中。
-   **M1 阶段目标**：**设计并输出 `enemy_ai` 模块的高级接口和集成预留方案**。这意味着我不会编写任何 AI 代码，而是定义一个清晰的“合约”，确保 M1 阶段的游戏循环和实体系统（如 `SoulsCharacterController`、`Level`）能够**在未来无缝扩展**而不需要重构。同时，提供一个**零成本的原型验证路径**（使用默认几何体验证 AI 基础框架）。

**关键约束**：
-   所有工作必须兼容既有记忆中的 `SoulsCharacterController`、`SoulsCombatBus`、`SoulsPlayerDataBus` 等界面。
-   不能引入任何 M3 阶段才会实现的完整 AI 逻辑。
-   必须基于 `actor-cube`（玩家）和 `target-stake`（目标）的场景进行规划。

### 2. 当前需求如何兼容已有系统

我的 M1 阶段规划与既有系统和 EBus 契约完全兼容。

1.  **数据绑定兼容**：
    -   我规划的 NPC 组件（如 `SoulsAIComponent`）**将复用** `SoulsCombatBus` 中的 `OnAttackHit`、`OnHealthChanged` 等接口来驱动 NPC 的受击反应和状态切换。不会定义新的、NPC 特有的受击事件。
    -   我规划的感知系统将**监听** `SoulsPlayerDataBus`（虽然最终不监听，但接口兼容）和场景中特定的 `TagComponent`（如 `"Player"`），通过 `AzFramework::EntityContextBus` 获取目标实体，与现有的实体查询模式一致。
2.  **架构集成兼容**：
    -   我将在 `SoulsAIComponent` 中预留 `SetPatrolPath`、`SetCombatTarget`、`OnPlayerDetected` 等公共方法。
    -   这些方法在 M1 阶段**不做实现**（`return false` 或 `AZ_Error` 断言），但接口定义会被包含在 `SoulsCharacterController` 的包含目录中，由 `GameplayProgrammerAgent` 添加一个空壳实现。
    -   这不会影响 M1 核心循环的编译和运行，因为 AI 组件不会被附加到当前的 `Player_Cube` 或 `Target_Stake` 上。
3.  **场景实体兼容**：
    -   **M1 原型验证路径**：为了测试 AI 核心管道（AI 更新、寻路、初始感知），我提议在 M1 场景中**额外添加一个默认的 `Souls_NPCAgent` 立方体**。这个立方体附加了 `SoulsAIComponent`（空壳），并由 `LevelDesignerAgent` 放置。这完全符合“零美术成本”原则。
    -   **正式 AI 场景**：M3 阶段，`LevelDesignerAgent` 可以即时移除这个测试立方体，换成真正的敌人角色，无需修改 C++ 代码，因为 `SoulsAIComponent` 可以附加到任何实体上。
4.  **动态模块计划兼容**：我的规划完全遵循 `enemy_ai (M3)` 的模块时间线，在 M1 阶段不引入任何实际实现，只负责**接口设计和集成预留**。这确保了 M1 阶段其他 Agent（`GameplayProgrammerAgent`, `LevelDesignerAgent`）的交付不受 AI 设计细节的阻塞。

### 3. 交付清单

我将负责输出以下 2 个交付物：

#### 交付物 1：`/doc/ai/M1_AI_Interface_Plan.md`

-   **内容**：
    -   **1. 核心 AI 组件骨架**：定义 `SoulsAIComponent` 的 .h 文件结构，包括：
        -   `AiState` 枚举（`Idle`, `Patrol`, `Alert`, `Combat`）。
        -   公共方法（用于 M3 阶段的设置）：
            -   `void SetPatrolPath(AZStd::vector<AZ::Vector3> waypoints)`;
            -   `void SetAggroRange(float range)`;
            -   `void EnableAI(bool enabled)`;
        -   **M1 实现**：所有方法均为空壳；`Activate()` 中仅打印一条 `[AI] SoulsAIComponent activated.` 日志；`OnTick()` 不执行任何 AI 逻辑。
    -   **2. 感知预留**：
        -   定义 `SoulsPerceptionConfig` 结构体：
            -   `m_detectionRange` (float)
            -   `m_detectionAngle` (float)
            -   `m_hearingRadius` (float)
        -   定义一个 `IEntityPerceptionHandler` 抽象类，包含 `OnPlayerDetected(AZ::EntityId)` 事件。在 M1 阶段，此接口仅由 `SoulsAIComponent` 中的一个空方法实现，不做任何处理。
    -   **3. 导航基础预留**：
        -   在文档中注明：NPC 的导航将依赖于 O3DE 现有的 `NavigationMeshComponent` 和 `NavigationSystemComponent`。不需要自定义寻路算法。
        -   提供一个 `SoulsFollowPathComponent` 的草图，该组件将读取 `m_patrolPath` 列表，并在 M3 阶段驱动 NPC 沿路径移动。M1 阶段不做实现。
    -   **4. 集成预留代码片段**：
        -   提供给 `GameplayProgrammerAgent` 的代码片段，展示如何在 `SoulsCharacterController::Activate()` 中可选地创建和注册 `SoulsAIComponent`（但默认不激活）。
        -   `CMakeLists.txt` 中的新条目注释，说明 M3 阶段需要添加 `Source/Tests/SoulsAIComponent.cpp`。

#### 交付物 2：`/doc/ai/M1_AI_ZeroCost_Prototype.md`

-   **内容**：
    -   **目标**：验证 AI 系统的基础设施（组件附加、更新、感知）在 M1 阶段可以编译和空转，从而为 M3 阶段降低风险。
    -   **步骤**：
        1.  `GameplayProgrammerAgent` 创建一个名为 `SoulsAIComponent.h/.cpp` 的空壳文件，实现上述骨架。
        2.  `EngineIntegrationAgent` 将 `SoulsAIComponent.cpp` 添加到 `CMakeLists.txt` 中（但标记为 `optional` 或通过 `IF` 语句控制，确保即使它不包含 AI 所需的 Gem，项目也能正常编译）。
        3.  `LevelDesignerAgent` 在 `M1_TrainingGround` 场景中放置一个名为 `Souls_AI_TestDummy` 的立方体实体，附加 `SoulsAIComponent`。
        4.  `DevOpsAgent` 更新 CI，添加一个编译检查（确保 `SoulsAIComponent.h` 可被解析）。
    -   **风险**：
        -   **风险1 (中)**：`SoulsAIComponent` 的头文件引用了 `NavigationSystemComponent`，导致即使是不使用其功能的实体也需要链接导航库。
            -   **缓解措施**：在 `SoulsAIComponent.h` 中**不使用** `#include <Navigation/NavigationSystemComponent.h>`。相反，我使用前向声明（`class NavigationSystemComponent`）并仅在 `.cpp` 文件的 M3 阶段实现中包含它。M1 阶段的 `.cpp` 文件本身是空壳。
        -   **风险2 (低)**：`LevelDesignerAgent` 忘记放置测试实体。
            -   **验证方式**：在 M1.1 或 M1.2 集成测试中，由 `AutomationTestAgent` 编写一个简单的 PIE 测试，检查带有 `SoulsAIComponent` 的实体是否存活在场景中，且不崩溃。如果测试失败，则 CI 阻断。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 我需要在 M1.0 阶段，由他创建 `SoulsAIComponent.h/.cpp` 的空壳文件，并将其放入 `Source/AI/` 目录。没有这个文件，我的计划就无法落地。此外，我需要他确认 `SoulsCharacterController` 的基类（`AZ::Component`）是否能让我正确地重载 `Activate()` 和 `OnTick()`。这是阻塞项，因为我假设它能。 |
| **LevelDesignerAgent** | **中** | 需要其手动操作 Editor 放置 `Souls_AI_TestDummy` 立方体。这不阻塞我的文档输出，但阻塞 M1.1 的集成测试。 |
| **EngineIntegrationAgent** | **中** | 需要其在 `CMakeLists.txt` 中确认 `Source/AI/` 目录的存在，并确保 `SoulsAIComponent.cpp` 文件的编译条件正确（不会因缺少 AI 库而失败）。 |
| **SystemDesignerAgent** | **低** | 其定义的 `SoulsCombatBus` 接口是 M3 阶段 AI 行为的基础，但我 M1 阶段不依赖其具体细节。我只需要知道它存在。 |
| **DevOpsAgent** | **低** | 需要在 CI 中添加编译检查步骤，但这在 M1.2 阶段才需要。 |
| **O3DE/MCP 能力** | **不依赖 (本轮)** | 我的所有交付物是纯文本文档。我不需要操作 Editor 或文件系统。 |

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `GameplayProgrammerAgent` 未创建 `SoulsAIComponent` 空壳，导致 M1 架构预留失败**。
    -   **验证方式**: 在 M1.0 代码提交后，检查仓库中是否存在 `Code/Source/AI/SoulsAIComponent.h` 文件。
    -   **缓解措施**: 在 `M1_AI_Interface_Plan.md` 中明确将此列为最高优先级阻塞项，并直接通知 `GameplayProgrammerAgent`。如果其不执行，我将输出一份包含完整空壳代码的副本，并提交一个 `dry-run / needs approval` 请求以创建文件。注意：根据规则，我不能直接编写代码，但我可以提供确切的代码内容供其使用。

-   **风险2 (中): `SoulsAIComponent` 的基类 (`AZ::Component`) 不提供 `OnTick()` 方法，导致我必须实现 `TickBus::Handler`**。
    -   **验证方式**: 在 M1.0 代码评审中，技术团队需确认 `SoulsAIComponent` 的实现方式。
    -   **缓解措施**: 在 `M1_AI_Interface_Plan.md` 中，我将提供两种实现草图：
        1.  **方案A (推荐)**: 继承 `AZ::Component` 并实现 `AZ::TickBus::Handler`，这样可以控制每秒 Tick 次数。
        2.  **方案B (备选)**: 继承 `AZ::Component`，在 `Activate()` 中连接一个 `AZ::TickBus`，简单但效率较低。
        我将在 M1.1 阶段与 `GameplayProgrammerAgent` 对齐确定。

-   **风险3 (低): `M1_AI_ZeroCost_Prototype.md` 中的测试实体影响视觉体验或玩家交互**。
    -   **验证方式**: 在 M1.2 手工测试阶段，由 `QAAgent` 检查该体是否与训练目标交互。
    -   **缓解措施**: 在文档中明确注明：“`Souls_AI_TestDummy` 应在场景中保持静止，且不与 `Target_Stake` 互动。此实体用于验证代码编译和组件生命周期，不计入游戏体验。M3 阶段开始前应移除。”

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/ai/M1_AI_Interface_Plan.md` 和 `/doc/ai/M1_AI_ZeroCost_Prototype.md`。
    2.  **等待输入**:
        -   **高优先级**: 等待 **GameplayProgrammerAgent** 确认 `SoulsAIComponent` 空壳的创建时间，并通知他我的交付物。
        -   **中优先级**: 等待 **LevelDesignerAgent** 是否接受在场景中放置测试立方体。如果不接受，我将降低该步骤的优先级，改为纯编译测试。
    3.  **启动下游**: 将 `M1_AI_Interface_Plan.md` 作为参考文档，以低优先级通知 `GameplayProgrammerAgent`, `SystemDesignerAgent` 和 `LevelDesignerAgent`。告知他们：在 M1.1 阶段，`GameplayProgrammerAgent` 需要创建一个空壳 .cpp 文件。在 M1.2 阶段，`LevelDesignerAgent` 需要放置一个附加了空壳组件的测试立方体。
    4.  **长期行动**: 在 M2 阶段结束时（`enemy_ai` 模块启动前），我会主动与 `CombatDesignerAgent` 和 `GameplayDesignerAgent` 对齐，确保 M3 阶段的 AI 行为需求与我的接口规划一致。现在不需要他们操作。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本设计文档。根据 Plan-Of-Record，`AIProgrammerAgent` 在 M1 阶段只负责设计。

---

**AIProgrammerAgent 本轮输出结束。** 我已成功为 M1 阶段定义了 AI 系统的接口预留和零成本原型方案。我的工作确保了 M3 阶段的 `enemy_ai` 模块可以无缝集成到当前架构中，而不会在 M1 阶段产生任何阻塞。等待 `GameplayProgrammerAgent` 创建空壳文件后，我的第一阶段交付即告完成。
## 2026-04-29T08:39:01.210057+00:00 / 在现有 PlayerControllerComponent 旁边新加一个 SoulsAttackComponent 处理普通攻击和连击逻辑（旁补，不改老的）；同时把关卡布置系统也搭起来

### specialist-execution

好的，AIProgrammerAgent 已上线。

我已经仔细审阅了上游 ProducerAgent 和 GameDirectorAgent 的上下文，以及项目现有记忆。我的职责是负责 **enemy_ai (M3)** 模块的设计，以及当前 M1 阶段中与 NPC、敌人和关卡布置相关的行为逻辑设计。

根据 ProducerAgent 的拆解，当前 M1 阶段的核心是 `SoulsAttackComponent` 和 `LevelDirectorComponent`。我的工作与这两者紧密相关，特别是 `LevelDirectorComponent` 的后续行为扩展。

---

### 1. 我理解的目标

**为 M1 原型阶段的多目标训练场 (`M1_TrainingGround_Attack_Test`) 定义敌方能做的“反应”和“行为”，以确保未来 M3 阶段 Enemy AI 能无缝接入。**

**具体目标：**

1.  **定义“可受击目标”的接口契约**：当前 M1.1 中的 `Target_Cube` 是一个纯静态靶子。我需要定义它作为“受击目标”必须遵循的 `SoulsCombatBus` 或新 `SoulsTargetBus` 接口。这确保了 `SoulsAttackComponent` 的攻击命中能触发正确的响应（如闪白、缩放、未来播放动画）。
2.  **规划 `LevelDirectorComponent` 的行为挂载点**：`LevelDirectorComponent` 不能只是一个“刷怪器”。它需要预留位置，在未来挂载敌人 AI 行为树（比如 `MoveTo`、`Attack`、`Patrol`）。我将在 M1.2 阶段设计一个 `ISoulsEncounterBehavior` 接口，让 `LevelDirectorComponent` 能够驱动静置的 `Target_Cube` 执行简单的“巡逻”或“受击反应”行为。
3.  **风险预判与规避**：确保 `LevelDirectorComponent` 的数据结构（刷怪点、路径点）能够支持未来 Enemy AI 的复杂空间导航（如 NavMesh）。

### 2. 当前需求如何兼容已有系统

**核心原则：在当前 M1 阶段，所有敌人（`Target_Cube`）都是**静态的**，由 `LevelDirectorComponent` 在 `Activate()` 时创建。但架构上必须为 M3 的动态 AI 做好准备。**

| 系统/接口 | 兼容性分析 | 我的行动 |
| :--- | :--- | :--- |
| **SoulsCharacterController** | **无冲突**。`Target_Cube` 不使用 `SoulsCharacterController`。它由 `LevelDirectorComponent` 直接管理。 | 不需要修改。 |
| **SoulsCombatBus / SoulCombatRequests** | **需要扩展**。当前 `SoulsCombatBus` 应已有 `OnAttackHit`。但 `Target_Cube` 需要能响应“受击”事件，例如一个 `OnHitReceived(float Damage, AZ::EntityId AttackerId)` 事件。 | 我将设计一个 `SoulsTargetBus` (或建议 `SystemDesignerAgent` 在 `SoulsCombatBus` 上扩展 `OnHitReceived`)。`Target_Cube` 将实现此 Bus 处理程序，触发闪白/缩放。 |
| **StaminaComponent** | **无直接关系**。`Target_Cube` 没有体力系统。 | 不需要修改。 |
| **SoulsPlayerDataBus** | **无直接关系**。 | 未来 M3 阶段，`Target_Cube` 可能需要监听此 Bus 上的玩家行为（如“玩家进入战斗状态”），但 M1 阶段不需要。 |
| **LevelDirectorComponent** | **核心目标**。我的工作是为其定义行为接口。 | 我将产出 `ISoulsEncounterBehavior` 接口设计草案，`LevelDirectorComponent` 将通过此接口驱动 `Target_Cube`。在 M1.2 阶段，此接口的默认实现是“静态站立”或“简单巡逻”。 |
| **PhysX Collider / CollisionLayer** | **GameDirectorAgent 已定义**。攻击碰撞体只与 `Target` 层交互。 | 我的 `Target_Cube` 必须设置其 `PhysXCollider` 的 `CollisionLayer` 为 `Target`。此要求将写入我的规格。 |
| **现有 Editor 实体** | **无冲突**。`Target_Cube` 由 `LevelDirectorComponent` 在运行时创建，不依赖 Editor 实体。`LevelDesignerAgent` 只需放置 `SpawnPoint` 标记。 | 我的行为系统完全运行时驱动，与 Editor 场景解耦。 |

### 3. 我要交付的具体清单

我的交付物是纯文本文档，指导 `GameplayProgrammerAgent` 实现代码。

1.  **`/docs/ai/M1_Target_Behavior_Contract.md` (目标行为契约)**
    -   **内容**：
        -   定义 `SoulsTargetBus` (或扩展 `SoulsCombatBus`) 的接口签名。
            -   `OnHitReceived(float Damage, const AZ::Vector3& HitDirection, AZ::EntityId AttackerId) -> void`
            -   `OnDeath() -> void` (未来 M2+ 使用，M1 可留空)
        -   规定 `Target_Cube` 必须实现 `SoulsTargetBus` 的 `OnHitReceived` 处理程序。
            -   M1 行为：触发 `Material` 颜色闪白（通过 `AZ::Render::MaterialInstance` 属性），并在 0.2 秒内缩放 0.7x 再恢复。
        -   规定 `Target_Cube` 的 `CollisionLayer` 配置（设置为 `Target`）。
    -   **接收方**：`SystemDesignerAgent`, `GameplayProgrammerAgent`。

2.  **`/docs/ai/M1_Encounter_Behavior_Architecture.md` (遭遇行为架构)**

    -   **内容**：
        -   定义 `ISoulsEncounterBehavior` 抽象接口。
            ```cpp
            struct ISoulsEncounterBehavior
            {
                AZ_RTTI(ISoulsEncounterBehavior, "{...}");
                virtual void OnEncounterStart(AZ::EntityId EntityId) = 0;
                virtual void OnEncounterTick(float DeltaTime, AZ::EntityId EntityId) = 0;
                virtual void OnEncounterEnd(AZ::EntityId EntityId) = 0;
                // M1 阶段：默认实现只做静态站立。
                // 未来 M2/M3：具体子类将实现 Patrol, Attack, Idle 等行为。
            };
            ```
        -   设计 `LevelDirectorComponent` 如何挂载此行为树：
            -   `LevelDirectorComponent` 在 `Activate()` 后，为每个 `Target_Cube` 创建一个 `ISoulsEncounterBehavior` 实例（M1 默认使用 `StaticBehavior`）。
            -   在 `OnTick()` 中，`LevelDirectorComponent` 遍历所有 `Target_Cube`，调用 `behavior->OnEncounterTick`。
            -   **M1.2 目标**：即使敌人是静态的，也有一个完整的、可扩展的 Tick 驱动框架。
    -   **接收方**：`GameplayProgrammerAgent`, `LevelDesignerAgent`。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 我需要他确认 `SoulsTargetBus` (或扩展接口) 的最终签名。如果他不设计此接口，我的行为契约就只是空想。我必须等待他的输出，或在他延迟时使用我最保守的假设（在文档中明确标记“依赖 `SystemDesignerAgent` 确认接口名称”）。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 他负责编写 `LevelDirectorComponent` 和 `SoulsAttackComponent` 的代码。我的接口定义（`ISoulsEncounterBehavior`）和契约（`SoulsTargetBus`）是他实现代码的直接输入。我必须在他实现之前输出。 |
| **LevelDesignerAgent** | **中** | 我的 `ISoulsEncounterBehavior` 不依赖具体位置。但其 `EncounterStart` 行为（如巡逻路径）需要他定义的“刷怪点”坐标。我可以在行为系统中使用 `AZ::Transform` 参数化，而不是硬编码。 |
| **EditorToolsAgent** | **低** | 他需要确保场景中的 `Target_Cube` 实体（M1.2 部署后）的 `CollisionLayer` 设置为 `Target`。我将此要求写入文档，但他可以在创建实体后手动检查。 |
| **CombatDesignerAgent** | **低** | 我的 `OnHitReceived` 接口的 `Damage` 参数类型（`float`）由他的设计决定。我保守使用 `float`。如果他用 `int`，我稍后调整。 |
| **O3DE/MCP 能力** | **不依赖 (本轮)** | 所有交付物是纯文本。不涉及 Editor 操作。 |

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `SystemDesignerAgent` 未为 `Target_Cube` 设计任何受击接口，导致 `SoulsAttackComponent` 的攻击无法被响应。**
    -   **验证方式**：检查 `SystemDesignerAgent` 的交付物 `/doc/system/EBus_Interfaces.md`。如果没有 `OnHitReceived` 或类似接口，则报告阻塞。
    -   **缓解措施**：在我的 `/docs/ai/M1_Target_Behavior_Contract.md` 中，**我将直接建议并设计一个最小化的接口**，并将其作为“建议”通知给 `SystemDesignerAgent`。如果他不采纳，我的 `GameplayProgrammerAgent` 至少有一个可工作的默认接口。**我将保守假设该接口由我设计并被采纳。**

-   **风险2 (中): `LevelDirectorComponent` 在 M1.1 阶段只实现了“刷怪”，没有预留 Tick 驱动行为树的位置，导致 M1.2 无法添加简单的“受击反应”。**
    -   **验证方式**：在 `GameplayProgrammerAgent` 提交代码后，检查 `LevelDirectorComponent::OnTick()` 或 `Activate()` 中是否有对 `ISoulsEncounterBehavior` 的引用。
    -   **缓解措施**：在我的 `/docs/ai/M1_Encounter_Behavior_Architecture.md` 中，**明确要求** `LevelDirectorComponent` 在 `Activate()` 时就创建行为实例，并在 `OnTick()` 中无条件调用 `OnEncounterTick`。即使用 M1 的“空行为”占位，这个 Tick 循环也必须存在。将此项作为 `GameplayProgrammerAgent` 的前置条件。

-   **风险3 (低): 我的 `ISoulsEncounterBehavior` 设计过于复杂，导致 M1 工程师花费额外时间实现抽象接口。**
    -   **验证方式**：由 `GameplayProgrammerAgent` 评审我的架构设计。如果他反馈“在 M1 阶段使用纯虚接口过度设计”，我需要妥协。
    -   **缓解措施**：在文档中注明：“`ISoulsEncounterBehavior` 是 M2/M3 的预备架构。M1 阶段，`LevelDirectorComponent` 可以**内联实现一个简单的 `StaticBehavior`**，但必须至少提供一个 `OnTick()` 循环的入口，以便未来能轻松替换。**如果工程师认为纯接口成本过高，允许 M1 阶段不创建接口文件，只需在 `LevelDirectorComponent` 中保留一个 `OnTick_BehaviorUpdate` 函数即可。**”

-   **下一步执行建议**：
    1.  **立即行动**：输出 `/docs/ai/M1_Target_Behavior_Contract.md` 和 `/docs/ai/M1_Encounter_Behavior_Architecture.md`。
    2.  **等待输入**：等待 **SystemDesignerAgent** 确认我建议的 `SoulsTargetBus` 接口名称和参数。等待 **GameplayProgrammerAgent** 开始他的代码工作。
    3.  **启动下游 (未来)**：在 M1.1 代码定型后，将此文档（特别是 `ISoulsEncounterBehavior`）通知给 **CombatDesignerAgent** 和 **GameplayDesignerAgent**，让他们在 M2 阶段规划时使用此接口。
    4.  **不等待**：如果任何 Agent 延迟，我输出的文档已经包含了**保守假设**（接口设计、Tick 循环要求），不阻塞其他 Agent 的行动。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作。** 所有交付物为纯文本文档。

---

**AIProgrammerAgent 本轮输出结束。** 我已成功为 M1 阶段的敌方可受击目标和遭遇行为系统定义了清晰的接口契约和可扩展架构。我依赖于 `SystemDesignerAgent` 来确认接口签名，但我的设计已经包含了降级假设，不会阻塞 `GameplayProgrammerAgent` 的开发。我的所有输出都是纯文本，无任何 Editor 或代码集成风险。等待 M2 阶段启动后，我将基于此架构设计完整的 Enemy AI 行为树。
