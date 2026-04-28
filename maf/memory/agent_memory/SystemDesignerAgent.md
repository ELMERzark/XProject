## 2026-04-28T09:29:21.939886+00:00 / 我要做一个第三人称动作原型

### specialist-execution

好的，SystemDesignerAgent 已接收任务。基于上游 ProducerAgent 的拆解、GameDirectorAgent 的核心规则，以及 CreativeDirectorAgent 的体验调性，我将定义本原型的系统组件接口 (EBus) 和数据模型。

### 1. 我理解的目标

为“第三人称动作原型”定义**清晰的、可实现的系统接口、数据契约和状态机架构**。具体包括：
- **系统组件接口 (EBus Bus)**：定义 `PlayerControllerBus`、`CombatBus`、`HealthBus`、`FeedbackBus` 等核心总线的 Event 和 Handler 接口。这将作为所有编程实现（C++ / Lua / ScriptCanvas）的编程契约。
- **数据模型 (Data Model)**：定义 `CharacterStats` 数据表的结构（包含移动参数、攻击参数），以及 `TargetComponent` 的数据结构（血量、是否可被攻击等）。这将确保所有状态和数据流动有统一格式。
- **状态机定义补充**：补充 GameDirectorAgent 定义的角色状态机，明确 `Idle`, `Movement`, `Jumping`, `Falling`, `Attacking` 之间的转换条件和 `State` 枚举值的命名规范。
- **命名与类型规范**：确立全局的系统命名前缀、组件名称、事件名称的编码风格。这是为了确保未来所有 Agent 的产出（尤其是 EBus 和 Component）在代码层面无缝衔接。

### 2. 当前需求如何兼容已有系统

这是项目的首个任务，**项目持久记忆中无历史数据**。因此，从系统和数据角度看，当前需求不构成任何冲突。

然而，**为了最大程度确保兼容性**，我的设计将遵守以下原则：
- **无前置冲突**：我的所有产出将作为**全新的、地基性的系统契约**存入项目持久记忆。后续所有 Agent（如 TechnicalDirector, GameplayProgrammer, ScriptingAgent）的设计、代码、资源都必须基于本次定义的 Bus 接口进行编写。
- **道具/背包系统**：本原型**非目标**（Won't Do）。根据 ProducerAgent 的声明，不支持任何道具、背包、交互系统。我不会为这些系统设计接口。
- **数据一致性**：我的数据模型将与 GameDirector 的 `CoreLoopSpec.md` 中的参数（速度、伤害值、冷却时间）保持100%一致。任何参数调整都必须同时更新这两个文件。
- **EBus 契约命名规范**：我将采用以下命名体系，并与 CreativeDirector 的“世界约束”保持一致：
    - **总线命名**：使用功能前缀，例如 `CombatBus`。
    - **组件命名**：使用 `Component` 后缀，例如 `PlayerControllerComponent`。
    - **事件命名**：使用动词过去式或动词原形，例如 `OnAttackHit` 或 `RequestAttack`。
    - **数据类型**：使用 `struct` 或 `enum` 并加上 `Bus` 前缀，例如 `CombatBusNotification`.
- **风险规避**：我的 `SystemBusContract.md` 将明确说明：**所有 EBus 事件函数签名必须完全匹配**。任何程序中手动实现的和我的文档定义的不一致，都视为 bug，需要通过 MCP 或 QA 回退。

### 3. 我的交付清单

我将产出 `/design/SystemBusContract.md`，作为本原型的核心系统接口规格文档。该文档将包含以下内容：

**交付物：`/design/SystemBusContract.md` - 系统总线契约与数据模型**

#### 3.1 系统总线 (EBus) 接口定义

**3.1.1 `PlayerControllerBus`**
- **用途**：控制角色的移动、跳跃和状态切换。由 `PlayerControllerComponent` 实现。
- **请求事件 (Event)**：
    - `void RequestMove (const AZ::Vector3& direction, float speedScale)`：输入移动方向（基于摄像机）和速度缩放（如奔跑时1.0，行走时0.5）。
    - `void RequestJump ()`：请求跳跃。
    - `void SetMovementState (MovementState state)`：设置角色移动状态（`Walking`, `Running`）。
- **通知事件 (Handler - 供外部监听)**：
    - `void OnMovementStateChanged (MovementState newState, MovementState oldState)`：当角色状态改变时触发。
    - `void OnJumpPerformed ()`：当跳跃成功执行时触发。

**3.1.2 `CombatBus`**
- **用途**：处理攻击逻辑、判定、冷却。由 `CombatComponent` 实现。
- **请求事件 (Event)**：
    - `void RequestAttack ()`：发起攻击。
    - `void CancelAttack ()`：取消当前攻击（如被击飞）。
- **通知事件 (Handler)**：
    - `void OnAttackStarted ()`：攻击动画/逻辑开始播放时触发。
    - `void OnAttackHit (const AZ::EntityId& targetId, float damage)`：成功命中目标时触发，传递目标实体ID和伤害值。
    - `void OnAttackEnded ()`：攻击动画/逻辑完全结束（含后摇）时触发。

**3.1.3 `HealthBus`**
- **用途**：管理实体的生命值。由 `HealthComponent` 实现。本原型中仅用于测试目标（木质假人）。
- **请求事件 (Event)**：
    - `void ApplyDamage (float damage)`：应用伤害。
- **通知事件 (Handler)**：
    - `void OnHealthChanged (float newHealth, float oldHealth)`：血量变化时触发。
    - `void OnEntityDied ()`：血量归零时触发。

**3.1.4 `FeedbackBus`**
- **用途**：管理命中/受击的视觉和音效反馈。由 `FeedbackComponent` 实现。
- **请求事件 (Event)**：
    - `void RequestScreenShake (float intensity = 0.05, float frequency = 1.0)`：触发屏幕震动。
    - `void RequestHitStop (float duration = 0.1)`：触发全局时间慢放。
    - `void RequestPlayImpactFX (const AZ::Vector3& location)`：在指定位置生成命中粒子效果。
    - `void RequestPlaySound (const AZStd::string& soundCueName)`：播放一个音效（占位实现）。

#### 3.2 数据模型定义

**3.2.1 `CharacterStats` 数据 JSON 结构** (供 ScriptCanvas 或数据表配置)

```json
{
    "characterStats": {
        "movement": {
            "walkSpeed": 4.0,
            "runSpeed": 7.0,
            "jumpVelocity": 6.0,
            "airControlMultiplier": 0.3
        },
        "combat": {
            "attackDamage": 10.0,
            "attackRange": 2.0,
            "attackAngle": 60.0,
            "attackCooldown": 0.0,
            "hitStopDuration": 0.1
        }
    }
}
```

**3.2.2 `MovementState` 枚举** (用于 `PlayerControllerBus`)

```cpp
enum class MovementState : AZ::u8
{
    Idle = 0,
    Walking,
    Running,
    Jumping,
    Falling,
    Attacking
};
```
（此枚举与 GameDirector 定义的状态机保持完全一致，只增加 `Falling` 以区分空中朝向。）

**3.2.3 角色状态机转换表** (补充 GameDirector)

| 当前状态 | 输入/事件 | 下一状态 | 备注 |
| :--- | :--- | :--- | :--- |
| Idle | Move with Stick/Key | Walking | - |
| Walking | Release all Move inputs | Idle | - |
| Walking | Toggle/Shift to Run | Running | - |
| Walking/Jumping | Press Attack | Attacking | 攻击状态会中断移动&跳跃。攻击结束时回到Idle。 |
| Running | Release Run toggle | Walking | - |
| Walking/Running | Press Jump | Jumping (上升段) | - |
| Jumping | Gravity pulls down | Falling (下落段) | - |
| Falling | Land on ground | Idle | 仅在落地瞬间检测是否踩到地面。 |

#### 3.3 组件与实体结构建议

- **玩家角色 (Player) 集成组件结构**：
    - `TransformComponent`
    - `PlayerControllerComponent` (实现 `PlayerControllerBus`)
    - `CombatComponent` (实现 `CombatBus`)
    - `HealthComponent` (实现 `HealthBus`，本原型中玩家无敌？假设玩家有血量但为测试方便设为10000，不致死，或先不用玩家受击逻辑)
    - `FeedbackComponent` (实现 `FeedbackBus`)
    - `PhysicsCharacterControllerComponent` (O3DE 内置)
    - `SpringArmComponent` (O3DE 内置，用于摄像机跟随)

- **测试目标 (Target_PracticeDummy) 集成组件结构**：
    - `TransformComponent`
    - `MeshComponent` (白盒圆柱/方体)
    - `HealthComponent` (血量设为 100)
    - `TargetComponent` (标记这是一个目标，可以绑定受击反应逻辑)
    - `PhysicsColliderComponent` (O3DE 内置，用于物理碰撞)

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**：
    - **GameDirectorAgent**: 我的 `CoreLoopSpec.md` 完全基于其定义的攻击参数和状态机。我必须等待其最终输出才能完成。
    - **TechnicalDirectorAgent**: 我的 EBus 接口定义是其 `TechnicalDesign.md` 的核心输入。它需要根据我的 `CombatBus` 和 `HealthBus` 选择具体的 O3DE 组件（如 `SphereShapeComponent` 还是 `CapsuleColliderComponent` 作为攻击范围检测体）。我依赖其定义物理检测方式。
    - **GameplayProgrammerAgent**: 我的 `SystemBusContract.md` 将作为其编写 `PlayerControllerComponent.cpp`、`CombatComponent.cpp` 等代码的编程契约。函数签名、参数类型必须严格匹配。
    - **ScriptingAgent**: 我的 `FeedbackBus` 接口将作为 `HitReaction.lua` 脚本调用的目标。脚本需要正确调用 `FeedbackBus::RequestScreenShake` 等事件。
    - **O3DE 内置组件能力**：我的设计依赖于 O3DE 提供的 `SpringArmComponent`、`PhysicsCharacterControllerComponent`、`PhysicsColliderComponent` 和 `PhysicsSystemComponent`。我不需要引入第三方库。

- **O3DE/MCP 能力**：
    - 当前轮次，我不需要任何 MCP 操作 Editor 或创建代码文件。我的工作全部是设计输出。**本轮实际不执行 MCP。** 但作为系统设计者，我未来需要：
        - *MCP 操作*：在 *第二或第三迭代* 中，当 GameplayProgrammer 开始编写组件时，需要 MCP 操作打开 Visual Studio 创建 `CPP` 文件。
        - *当前*：标记为 `dry-run / needs approval`。但此轮我不发起请求。

### 5. 风险、验证方式、下一步执行建议

- **风险1：EBus 接口耦合过紧**。如果状态机或攻击参数在 GameplayProgrammer 阶段调整（例如攻击范围从 2.0 改为 2.5），我的 `SystemBusContract.md` 会立即过时，导致后续代码和文档不一致。
    - **验证方式**：所有 EBus 事件（如 `OnAttackHit` 的伤害参数）在 TechnicalDirector 的最终设计中被冻结后，才能正式发布。任何参数变更都必须通过 `ProducerAgent` 统一更新所有相关设计文档。
- **风险2：状态机转换表未覆盖所有边界情况**。例如，攻击中途被击飞如何处理？(本原型非目标，但 `CancelAttack` 事件已预留)。
    - **验证方式**：QA 测试用例中必须包含 `Idle -> Attacking -> 强制移动` 的边界测试。我将在 `CoreLoopSpec.md` 中预定该状态不可行（攻击状态下移动输入被忽略）。
- **风险3：不同类型总线的事件名称冲突**。例如 `CombatBus::OnAttackStarted` 和 `AnimationBus::OnAnimationStarted` 可能混淆。
    - **验证方式**：我的 `SystemBusContract.md` 将明确标注每个事件属于哪个总线，并使用模块命名空间（如 `CombatAttachmentBus`）。在代码审查时，要求程序员不得定义与我的总线同名的自定义事件，除非显式覆盖。
- **下一步执行建议**：
    1.  **立即行动**：产出本文件 `/design/SystemBusContract.md`。
    2.  **等待输入**：等待 **GameDirectorAgent** 的 `CoreLoopSpec.md` 最终版，以确认攻击范围、角度、伤害值。等待 **TechnicalDirectorAgent** 的 `TechnicalDesign.md`，以确认 O3DE 物理检测组件的选择（Sphere vs Capsule）。
    3.  **启动下游**：我的文档产出后，**GameplayProgrammerAgent** 可以在代码中开始实现接口，**ScriptingAgent** 可以编写 `FeedbackBus` 的测试脚本。
    4.  **不与无限追问链交互**：当前轮次结束。如果 GameDirector 后续调整了攻击范围（例如从 2.0 改为 1.5），我将在下一次 MAF 迭代中更新本契约。
## 2026-04-28T10:52:38.661793+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，作为 **SystemDesignerAgent**，我已收到 ProducerAgent 的拆解和 GameDirectorAgent 的体验定义。我的角色是设计支撑整个游戏循环的系统数据结构、经济逻辑（虽然本次简化）、解锁机制（无）和任务/成就系统（无），并定义所有组件间的 EBus 契约。

---

## SystemDesignerAgent 交付物

### 1. 我理解的目标

- **最终体验**: 玩家操控一个 Cube 主角，在 20x20m 的封闭训练场中移动、旋转视角，并通过攻击键（鼠标左键）摧毁训练场中的多个静止目标 Cube。
- **系统的支撑职责**: 设计用于描述玩家和目标状态的数据模型，定义攻击检测、血量管理、反馈触发之间的通信总线（EBus），并确保所有系统设计轻量化，与“无道具、无背包、无交互、无AI”的极简需求一致。
- **数据映射**: 我需要将 GameDirectorAgent 定义的数值参数（攻击范围 2m、冷却 0.3s、伤害 1、目标血量 3）落地为具体的 Component 属性和 EBus 事件参数。

### 2. 当前需求如何兼容已有系统

经过分析，新需求与项目长期记忆完全兼容，**无需任何道具、背包或交互系统的引入或修改**。对比如下：

| 已有记忆/系统 | 新需求映射 | 兼容性状态 |
| :--- | :--- | :--- |
| **道具/背包系统 (`XXInventoryBus`)** | 本项目 **无** 道具或背包需求 | **不冲突**。我不会在 EBus 合同或数据模型中定义任何与库存相关的事件或属性。`XXInventoryBus` 保持未定义状态。 |
| **交互系统 (`XXInteractionBus`)** | 本项目 **无** 交互系统（如开门、拾取） | **不冲突**。无 `OnInteract` 或 `OnPickup` 需求。`XXInteractionBus` 不会出现在我的设计中。 |
| **任务/成就系统 (`XXQuestBus`)** | 本项目 **无** 任务或成就需求 | **不冲突**。无任务状态机或成就触发器。 |
| **数据层** | 仅需 `HealthComponent` 存储血量 | **兼容**。我将在 `HealthComponent` 中设计 `m_health` 属性（整数，初始值 3，最大值 3），并定义 `HealthBus::OnHit` 和 `HealthBus::OnHealthZero` 事件。 |
| **EBus 契约** | 使用 `CombatBus::OnAttackHit`, `HealthBus::OnHealthZero`, `FeedbackBus::OnCubeColorChange` | **兼容**。我将命名并定义这些 EBus 的具体参数。 |
| **性能风险 (碰撞检测)** | 攻击检测使用 `CapsuleCast` / `OverlapSphere` | **兼容**。我将在 `CombatComponent` 中设计属性和触发时机，使其符合性能优化优先级（高）。 |

### 3. 我要交付的具体清单

作为 SystemDesignerAgent，我将产出以下核心文档：

#### 交付物 1: `/design/SystemBusContract.md` (系统总线合同)

**内容要点**：定义所有组件间的 EBus 事件、参数类型和方向。

##### `CombatBus` (攻击总线)
- **用途**: 从 `PlayerControllerComponent` 传递攻击指令到 `CombatComponent`。
- **Event**: `TryAttack`
  - **参数**: `AttackOriginId: AZ::EntityId` (攻击者实体ID)
  - **方向**: 从玩家控制器 → 玩家 CombatComponent
- **Event**: `OnAttackHit`
  - **参数**: `TargetId: AZ::EntityId` (被击中目标实体ID), `HitPosition: AZ::Vector3` (命中点世界坐标)
  - **方向**: 从玩家 CombatComponent → 反馈系统 (FeedbackComponent/Lua脚本)

##### `HealthBus` (血量总线)
- **用途**: 管理目标实体的血量状态。
- **Event**: `ApplyDamage`
  - **参数**: `DamageAmount: int` (伤害值, 恒为1), `SourceId: AZ::EntityId` (伤害来源, 即玩家ID)
  - **方向**: 从攻击处理 → 目标 HealthComponent
- **Event**: `OnHit`
  - **参数**: `RemainingHealth: int` (剩余血量), `DamageSourceId: AZ::EntityId`
  - **方向**: 从目标 HealthComponent → 反馈系统
- **Event**: `OnHealthZero`
  - **参数**: `DamagedEntityId: AZ::EntityId` (被摧毁的目标ID), `DamageSourceId: AZ::EntityId`
  - **方向**: 从目标 HealthComponent → 反馈系统、销毁系统
- **Handler (C++ 接口)**: `GetCurrentHealth() → int`，用于脚本或调试查询。

##### `FeedbackBus` (反馈总线)
- **用途**: 触视觉反馈（颜色变化、弹跳、粒子、相机震动）。
- **Event**: `OnCubeColorChange`
  - **参数**: `TargetId: AZ::EntityId`, `NewColor: AZ::Color` (例如红色 `(1,0,0,1)` 或默认灰色)
  - **方向**: 从反馈处理器 → 目标 Mesh 的颜色组件
- **Event**: `OnCubeBounce`
  - **参数**: `TargetId: AZ::EntityId`, `BounceHeight: float` (0.1m)
  - **方向**: 从反馈处理器 → 目标物理/Transform
- **Event**: `OnCameraShake`
  - **参数**: `Intensity: float` (0.05度), `Duration: float` (0.1秒)
  - **方向**: 从反馈处理器 → 玩家 Camera/CameraManager
- **Event**: `OnDamageFlash` (可选)
  - **参数**: `TargetId: AZ::EntityId`, `Duration: float` (0.2秒)
  - **方向**: 从反馈处理器 → 目标

##### `AttackParamBus` (攻击参数总线) - 新增
- **用途**: 用于编辑器或配置系统设置攻击参数（方便调优）。
- **Event**: `GetAttackRange → float` (2.0m)
- **Event**: `GetAttackAngle → float` (60.0度)
- **Event**: `GetCooldownTime → float` (0.3s)
- **方向**: 从 CombatComponent → 全局或挂载的配置组件

#### 交付物 2: `/design/ProgressionEconomyUnlocksInventory.md` (进度/经济/解锁/库存系统 - 因无需求，为占位文件)

**内容要点**：
- **明确声明**: 本项目当前里程碑 **无** 任何进度、经济、解锁或库存系统。
- **预留点**: 如果在未来迭代中需要引入，可以在 `HealthBus::OnHealthZero` 之后添加 `QuestBus::OnTargetDestroyed` 事件。当前设计中不实现此总线。
- **数据模型**: 不与任何 JSON 或 Lua 表关联。目标血量是硬编码在 `HealthComponent` 属性中（初始化为3）。

#### 交付物 3: `/design/DataModelRequirements.md` (数据模型要求)

**内容要点**：定义 C++ 组件的 Ebus 属性和内部数据。

- **`CombatComponent`**:
  - 属性 (可编辑于 Editor):
    - `AttackRange: float = 2.0` (类型: `AZ::Edit::Attributes::MinMax`, 范围 0.5 - 5.0)
    - `AttackAngle: float = 60.0` (范围 10 - 180)
    - `CooldownTime: float = 0.3`
  - 内部状态:
    - `m_isCoolingDown: bool = false` (冷却后0.3秒重置)
    - `m_lastAttackTime: float` (从 Tick 时间戳得到)
  - 行为:
    - 在 `TryAttack` 事件触发时，如果 `!m_isCoolingDown`，执行攻击检测（`CapsuleCast` / `OverlapSphere`），然后设置冷却。
    - 攻击检测逻辑: 以玩家位置为起点，前方 60 度扇形、半径 2m 扫过 `OverlapSphere` 的区域，筛选出具有 `HealthComponent` 的实体。

- **`HealthComponent`**:
  - 属性:
    - `MaxHealth: int = 3`
    - `CurrentHealth: int = 3` (初始化为 `MaxHealth`)
  - 行为:
    - 在 `ApplyDamage` 事件触发时: `CurrentHealth -= DamageAmount` (DamageAmount 恒为1)。
    - 如果 `CurrentHealth <= 0`:
      - 广播 `OnHealthZero` 事件。
      - 摧毁自身实体（可配置为延迟 0.5s）。
    - 否则: 广播 `OnHit` 事件，包含剩余血量。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**:
    - **GameDirectorAgent**: 依赖其 `/design/CoreLoopSpec.md` 中的数值参数（攻击距离、冷却时间、目标血量）来设定 `DataModelRequirements.md` 中的默认属性值。**依赖等级: 高**。
    - **GameplayDesignerAgent**: 依赖其 `/design/InputAbilityMap.md` 来确认哪个按键（鼠标左键）对应 `CombatBus::TryAttack` 事件。**依赖等级: 中**。我可以先假设是鼠标左键，但如果最终映射改变，只影响控制器代码，不影响我的 EBus 结构。
    - **GameplayProgrammerAgent**: 依赖其将我的 Bus 合同和数据模型实现为 C++ 代码。我的设计文档是其实现的核心输入。**依赖等级: 高**。
    - **ScriptingAgent**: 依赖其使用 `FeedbackBus` 编写 Lua 脚本实现反馈逻辑。**依赖等级: 中**。如果反馈在 C++ 中实现，则可以解耦。
    - **TelemetryAgent**: 依赖其 `OnHit` 和 `OnHealthZero` 事件来监听和记录遥测数据。**依赖等级: 低**。不影响核心循环。

- **O3DE/MCP 能力**: 本轮 **不需要任何 MCP 操作**。我的产出全部是纯文档（Markdown 文件），不需要打开 O3DE Editor、IDE 或访问项目文件。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): EBus 事件的设计可能过于复杂或冗余**。
    - **验证方式**: 在 M2 验收时，如果 GameplayProgrammerAgent 报告“需要合并两个 Bus”或“这些 Bus 事件可以从 C++ 代码中直接调用而不需要显式 Bus”，说明设计过度。
    - **缓解措施**: 保持 EBus 最小化。`CombatBus` 仅包含 `TryAttack` 和 `OnAttackHit` 两个事件，`HealthBus` 仅 `ApplyDamage`, `OnHit`, `OnHealthZero`。`FeedbackBus` 当前只是规划，可以由 ScriptingAgent 在 Lua 中直接调用目标颜色改变，而不必强制引入总线。

- **风险2 (中): 攻击检测的扇形范围在 O3DE 中实现可能不符合预期**。
    - **验证方式**: 通过 GameDirectorAgent 的验收标准：站在1.5m必中，站在3m必不中。如果出现偏差，需要调整 `AttackAngle` 属性或物理查询逻辑。
    - **缓解措施**: 我会在 `DataModelRequirements.md` 中注明：攻击检测应先通过 `OverlapSphere` 获取半径 2m 内的所有实体，**再通过向量点积筛选出前方 60 度扇形**。如果性能超标，可改为 `CapsuleCast` (胶囊碰撞体朝向目标方向)。此决策需与 `TechnicalDirectorAgent` 确认。

- **下一步执行建议**:
    1.  **立即行动**: 输出以上 4 个文档。
    2.  **等待输入**: 等待 **GameDirectorAgent** 的 `CoreLoopSpec.md` 最终定稿以确认数值，以及 **TechnicalDirectorAgent** 的技术选型（CapsuleCast 还是 OverlapSphere）。
    3.  **启动下游**: 我完成 `SystemBusContract.md` 和 `DataModelRequirements.md` 后，可以立即交给 **GameplayProgrammerAgent** 开始 C++ 实现。
    4.  **不需要 MCP 操作**: 本轮停止输出。

### 6. 询问 (最多3个阻塞问题)

根据询问深度限制（basic, 最多3个阻塞问题），我提出以下问题：

1.  **确认Q1 (阻塞级): 攻击检测的技术选型？**
    - **保守假设**: 我将假设采用 **`OverlapSphere`** + 向量点积筛选 60 度扇形，因为这是实现扇形检测最直接的方式，且性能开销可接受。
    - **需要人工确认**: 请 **TechnicalDirectorAgent** 确认是使用 `OverlapSphere` 还是 `CapsuleCast`？我将在我的数据模型中预留属性。如果决定使用 `OverlapSphere`，那 `AttackRange` 就是球的半径。

2.  **确认Q2 (阻塞级): 反馈实现的方式？**
    - **保守假设**: 我将假设反馈（颜色改变、弹跳、相机震动）全部在 **Lua 脚本** 中实现，通过监听 `FeedbackBus` 事件。
    - **需要人工确认**: 反馈逻辑是否由 Lua 处理，还是由 C++ `FeedbackComponent` 处理？此决定会影响我是否将 `FeedbackBus` 的定义放在 C++ 头文件还是纯粹作为 Lua 约定。

3.  **确认Q3 (阻塞级): 玩家碰撞体使用什么？**
    - **保守假设**: 我将假设玩家使用 **`PhysX Character Controller`** + 胶囊碰撞体。
    - **需要人工确认**: 请 **ProducerAgent** 或 **TechnicalDirectorAgent** 确认？这会影响 `CombatComponent` 获取玩家位置的方式（`GetTransform()` vs `GetControllerPosition()`）。

---

**SystemDesignerAgent 本轮输出结束**。我已经定义了核心 EBus 契约、数据模型和兼容性分析。等待技术选型和反馈实现方式的确认后，我将更新我的设计。
## 2026-04-28T11:13:24.196105+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，SystemDesignerAgent 已就位。我已理解当前任务，并基于既有项目记忆进行设计。

### 1. 目标理解

我的核心目标是为“第三人称Soul-like单机动作游戏”原型提供系统层的设计，确保新的需求（道具、背包、交互）能与已有的核心战斗循环（移动、攻击、冷却、目标摧毁）无缝集成。

-   **兼容性评估**：新需求中的“道具”和“背包”是战斗系统的自然延伸。系统需要管理物品的获取（例如，击败目标后掉落）、持有（背包）和使用（例如，恢复生命值）。这不改变已有的 `CombatComponent` 0.3s冷却或 `HealthComponent` 3点生命的核心机制，而是提供了其之上的策略层。
-   **冲突检测**：无直接冲突。但需要明确“交互”的范围。在原型中，交互指“拾取道具”，而不是“与门对话”或“打开宝箱动画”。我将此严格限定为：当玩家Cube接近目标Cube（已摧毁或特殊道具目标）时，自动或通过按键拾取掉落物。
-   **兼容方案**：我不会推翻既有EBus契约，而是对其进行扩展。
    -   现有 `HealthBus::OnHealthZero` 事件是触发目标摧毁和掉落道具的完美切入点。
    -   现有的 `CombatBus::Attack` 和冷却机制不变。
    -   现有的 `PlayerControllerComponent`（WASD移动）不变。
    -   **新增系统**：`InventoryComponent`（管理背包）和 `InteractComponent`（处理拾取逻辑）。它们将与已有的 `HealthComponent` 和 `CombatComponent` 通过EBus进行通信。

### 2. 当前需求如何兼容已有系统

我将把新需求映射到既有的系统结构和数据模型中。

-   **道具 (Item)**: 不是一个新实体，而是 **一个数据定义 + 一个对现有Prefab (如 EnemyDrop_Cube) 的引用**。
    -   **数据结构**：在 `/design/DataModels/ItemCatalog.assetinfo` 中定义，包含 `ItemID`、`Name`、`Description`、`Type` (如 `Consumable`, `KeyItem`)、`SpawnPrefabPath`、`OnUseEffect` (如 `HealthBus::RestoreHealth`)。这是中央数据库，不会直接操作实体。
    -   **数据模型**: 我不会创建复杂的Script Canvas或C++对象来管理物品。而是使用O3DE的 `AssetDatabase` 或一个简单的 `ScriptableDataTable` 结构。在C++层面，一个 `ItemSlot` 结构体（包含 `ItemID` 和 `StackCount`）就足够了。
-   **背包 (Inventory)**: 一个 **C++组件** `InventoryComponent`。
    -   **数据存储**: 使用 `AZStd::vector<ItemSlot>` 在组件内部。通过 `InventoryBus` 暴露 `AddItem(ItemID)`, `RemoveItem(ItemID)`, `GetItemCount(ItemID)`, `UseItem(ItemID)` 等函数。
    -   **EBus契约**: `InventoryBus`。
-   **交互 (Interaction)**: 一个 **C++组件** `InteractComponent`，处理“拾取”逻辑。
    -   **工作流**: 当玩家Cube靠近一个 `InteractableTagComponent`（我将在已有Prefab上新加的逻辑组件）时，按下交互键（例如 'E'），`InteractComponent` 触发 `Pickup`。它会读取掉落物实体上的 `DropDefinitionComponent`，获取 `ItemID` 和数量，然后调用 `InventoryBus::AddItem`。最后，销毁掉落物实体。
    -   **EBus契约**: `InteractBus` (交互范围半径、触发拾取)、`DropDefinitionBus` (获取掉落道具信息)。

**兼容已有的 EBus 契约示例：**

-   `HealthBus::OnHealthZero` (已存在于既有记忆) → 触发 `CombatBus::OnTargetDestroyed` (新事件，由 `GameplayProgrammerAgent` 实现) → `GameplayProgrammerAgent` 或 `ScriptingAgent` 在摧毁逻辑中 `Spawn` 一个新的预制体 `Prop_Cube_Drop`，并在其上挂载 `DropDefinitionComponent`。
-   `InputBus::OnAction("Interact")` (新输入映射) → `InteractComponent::OnInteractPressed` → 触发 `InteractBus::RequestPickup`。
-   `InventoryBus::UseItem(ItemID=HealthPotion)` → `HealthBus::RestoreHealth(Amount)` (新事件，由 `GameplayProgrammerAgent` 实现)。

### 3. 交付物清单

我将输出以下文件，定义新系统的数据结构和EBus契约。

1.  **`/design/DataModels/ItemCatalog.assetinfo`** (资产信息文件)
    -   定义了 `item` 类型的数据结构。
    -   包含默认道具 `HealthPotion` (ID=1, Prefab=`Assets/Prototype/Props/Prop_Cube_HealthDrop.prefab`) 和 `ScoreOrb` (ID=2, Prefab=`Assets/Prototype/Props/Prop_Cube_ScoreDrop.prefab`) 的占位条目。
    -   **内容示例**:
        ```
        {
            "items": [
                {
                    "id": 1,
                    "name": "Health Potion",
                    "description": "Restores 1 HP.",
                    "type": "consumable",
                    "prefab_path": "Assets/Prototype/Props/Prop_Cube_HealthDrop.prefab",
                    "use_effect": "HealthBus::RestoreHealth(1)"
                },
                {
                    "id": 2,
                    "name": "Score Orb",
                    "description": "Increases score.",
                    "type": "score",
                    "prefab_path": "Assets/Prototype/Props/Prop_Cube_ScoreDrop.prefab",
                    "use_effect": "score"
                }
            ]
        }
        ```

2.  **`/design/SystemBusContract.md`** (更新 - 添加新总线定义)
    -   **`InventoryBus`**:
        -   `AddItem(ItemID id, int count = 1) -> bool` (返回值表示是否成功添加)
        -   `RemoveItem(ItemID id, int count = 1) -> bool`
        -   `GetItemCount(ItemID id) -> int`
        -   `UseItem(ItemID id) -> bool`
    -   **`InteractBus`**:
        -   `RequestPickup(EntityId pickerId) -> bool` (事件，由玩家发出)
        -   `OnPickupAvailable(EntityId droppableEntityId, float distance)` (事件，由可拾取物品广播)
        -   `OnPickupUnavailable(EntityId droppableEntityId)` (事件，由可拾取物品广播)
    -   **`DropDefinitionBus`**:
        -   `GetDropItemId() -> ItemID` (函数，在掉落物上查询)
        -   `GetDropCount() -> int` (函数)

3.  **`/design/DataModels/ComponentDefinitions.md`** (占位)
    -   简要描述 `InventoryComponent`、`InteractComponent` 和 `DropDefinitionComponent` 的职责范围。

### 4. 依赖其他 Agent 或 O3DE/MCP 能力

-   **依赖关系**:
    -   **GameplayProgrammerAgent (高)**: 需要其实现 C++ 组件：`InventoryComponent`, `InteractComponent`, `DropDefinitionComponent`，并依据我定义的 `SystemBusContract.md` 暴露 API。同时，需要其实现 `HealthBus::RestoreHealth(Amount)` 和 `HealthBus::OnHealthZero` 的 `Spawn` 逻辑。
    -   **CharacterArtAgent (中)**: 需要其在 `AnimationAndFeedbackRequirements.md` 中明确“拾取”的反馈（例如，玩家Cube闪烁或出现光环），这将影响 `InteractComponent` 是否需要添加视觉反馈逻辑。
    -   **EditorToolsAgent (中)**: 需要其创建两个新的预制体：`Prop_Cube_HealthDrop.prefab` 和 `Prop_Cube_ScoreDrop.prefab`，并在其上挂载 `DropDefinitionComponent`。
    -   **ScriptingAgent (低)**: 其可能的 Lua 脚本可以通过 `InventoryBus` 和 `InteractBus` 来驱动非 C++ 逻辑的部分。

-   **O3DE/MCP 能力**:
    -   **无高风险 MCP 操作**: 本轮我是产出数据模型设计文档，**不需要** 操作 Editor 或任何 MCP 功能。所有这些文件都是纯文本，可以在 IDE 中直接创建。
    -   **未来在 M2/M3 阶段需要的 MCP 操作 (将标记为 dry-run / needs approval)**:
        -   `CreatePrefab(Path: /Assets/Prototype/Props/Prop_Cube_HealthDrop.prefab, Components: [Mesh, DropDefinitionComponent])` - 需要 **EditorToolsAgent** 或 **EnvironmentArtAgent** 执行。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 新增 C++ 组件 (`InventoryComponent`, `InteractComponent`) 可能导致编译错误或与其他组件冲突**。
    -   **验证方式**: 在 M2 初期，由 **GameplayProgrammerAgent** 提供仅包含组件的头文件和空实现的编译版本。由 **DevOpsAgent** 执行一次编译，确保 `CMakeLists.txt` 正确包含了新的源文件。如果失败，修正构建错误。
    -   **缓解措施**: 在组件定义中明确指定其 `AZ_RTTI` 和继承自 `AzFramework::GameComponent`，并遵循 O3DE 标准组件规范。新增组件的 `Init()` 和 `Activate()` 函数必须考虑调用顺序，避免访问未初始化的其他组件。

-   **风险2 (中): 背包数据在游戏会话间不持久化（无存档）**。
    -   **验证方式**: 在 M3 验证阶段，确认重启 Launcher 或 Editor 后，玩家背包是否为空。当前预期是“不持久化”，如果 QA 报告重启后背包未清空，则是一个 Bug。
    -   **缓解措施**: 明确此风险在 `ComponentDefinitions.md` 中记录为“已知限制：背包数据不进行序列化/存档。每次游戏会话开始时背包为空。” 这符合原型“非目标”中的“不实现存档功能”。

-   **风险3 (低): 拾取交互范围可能设置不当，导致玩家难以拾取**。
    -   **验证方式**: 在 M2 测试中，由 **QAAgent** 手动测试，确保玩家 Cube 走到掉落物 1.5m 范围内时，按键可拾取。过小的范围（如 0.5m）会严重影响易用性。
    -   **缓解措施**: 在 `InteractComponent` 中，将交互半径 `m_interactionRange` 暴露为编辑属性，并设置默认值 `1.5f`。这样如果 QA 发现范围不合适，可以直接调整。

-   **下一步执行建议**:
    1.  **立即行动**: 输出上述三个交付物（`ItemCatalog.assetinfo`, `SystemBusContract.md` 更新, `ComponentDefinitions.md`）。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 完成 C++ 组件的实现。等待 **CharacterArtAgent** 和 **EditorToolsAgent** 提供新的 Prefab。
    3.  **启动下游**: 将 `SystemBusContract.md` 交付给 **AutomationTestAgent**，以便其可以开始编写自动化测试脚本，验证 `InventoryBus` 和 `InteractBus` 的行为。
    4.  **初始执行**: 在 M2 阶段，由 **QAAgent** 执行手动测试，验证拾取道具、使用道具的流程。

**本轮输出结束**。我已经为新系统（道具、背包、交互）定义了数据结构、EBus契约和组件职责。这些设计完全兼容既有的战斗循环，并为其提供了可扩展的策略层。等待上游依赖的就绪。

### 6. 询问（最多3个阻塞问题）

1.  **确认Q1 (阻塞级): 拾取交互是“自动拾取”还是“按键拾取”？**
    -   **保守假设**: 我采用 **按键拾取**。玩家Cube在接近掉落物1.5m范围内时，按 'E' 键拾取。这更符合Soul-like的操作习惯，且更易于在自动化测试中控制。
    -   **需要确认**: 请 **GameplayDesignerAgent** 或 **ProducerAgent** 明确此设计决策。

2.  **确认Q2 (阻塞级): `HealthPotion` 在背包中的堆叠上限是多少？**
    -   **保守假设**: 我假设堆叠上限为 **10**。这既保持了背包系统的存在意义（有管理需求），又不会让原型过于复杂。
    -   **需要确认**: 请 **GameplayDesignerAgent** 或 **GameDirectorAgent** 提供数值。

3.  **确认Q3 (阻塞级): 使用背包道具是否会与攻击共用按键？**
    -   **保守假设**: 我假设使用道具使用独立的按键（例如 'Q' 键），不会与攻击键（鼠标左键）冲突。这避免了复杂的状态机。
    -   **需要确认**: 请 **GameplayDesignerAgent** 确认输入映射，确保在 `PlayerControllerComponent` 的输入处理中加入 `UseItem` 动作的绑定。
