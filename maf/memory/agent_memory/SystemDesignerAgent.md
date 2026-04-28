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
