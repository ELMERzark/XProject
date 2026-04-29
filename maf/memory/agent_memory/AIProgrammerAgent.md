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
