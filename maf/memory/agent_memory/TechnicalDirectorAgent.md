## 2026-04-28T09:29:21.938685+00:00 / 我要做一个第三人称动作原型

### control-routing

好的，TechnicalDirectorAgent 已接收任务。基于 ProducerAgent 的整体拆解、GameDirectorAgent 的核心玩法规则以及 CreativeDirectorAgent 的体验调性定义，我将制定本原型的**技术选型、组件方案、数据契约和风险控制策略**。

---

### 1. 我理解的目标

为“第三人称动作原型”提供明确的、低风险的、与上游设计完全兼容的 **O3DE 实现路径**。具体包括：
- **技术选型**：针对移动、视角、碰撞、动画、反馈等核心系统，选择具体的 O3DE 组件、Gem 或 API。
- **数据契约**：定义角色属性、攻击参数、目标属性等核心数据的结构（ScriptCanvas 变量表或 C++ 结构体），确保前后端数据一致。
- **组件架构**：确定主要组件的划分（如 `PlayerControllerComponent`, `CombatComponent`, `TargetComponent`），并定义它们之间的依赖关系。
- **风险控制**：识别实现过程中的高风险点，并给出应对方案。

### 2. 当前需求如何兼容已有系统（道具、背包、交互、数据和 EBus 契约）

这是项目的首个任务，**项目持久记忆中无任何历史数据**。因此，从技术角度看，当前需求不构成任何冲突。

我的核心职责是**为未来所有系统预埋兼容性**，确保后续加入的道具、背包、交互系统能够无缝接入。

- **与已有数据的兼容性**：
    - **核心数据表**：我将定义一张 `CharacterStats.scriptcanvas` 变量表（或等价的 `CharacterStatsComponent`），用于存储角色的移动速度和跳跃初速度。这张表将被设计为高度可扩展，后续添加“道具”系统时，只需在此表中增加字段（如 `MoveSpeedMultiplier`）即可。
    - **命名空间与类型**：所有新定义的 EBus 事件和组件，都将使用清晰的命名空间（如 `PlayerController`, `Combat`, `Health`, `Interaction`），避免与未来其他系统冲突。
- **与 EBus 契约的兼容性**：
    - 我将确保 `CombatBus` 和 `HealthBus` 的定义遵循标准设计模式，并为后续系统预留事件（如 `OnCollectItem`, `OnInteract`）。
    - 所有与交互相关的 EBus（如该原型不涉及的 `InteractionBus`）将被声明为“预留接口”，但暂不实现。
- **与道具/背包/交互系统的兼容性**：
    - **道具系统**：未来若要增加道具，可以通过 `HealthBus::OnModifyAttribute` 事件来修改角色属性。我将在 `TechnicalDesign.md` 中建议“属性修改事件”的标准接口。
    - **交互系统**：本原型没有交互逻辑，但我会在 `TargetComponent` 中预留一个 `OnInteracted` 事件，供未来的交互系统使用。
- **与 CreativeDirectorAgent / GameDirectorAgent 的兼容性**：
    - 我将严格遵循 GameDirectorAgent 定义的攻击范围（扇形、2米半径、60度）和伤害数值（10点）。
    - 我将实现 CreativeDirectorAgent 要求的“屏幕震动”和“击中停顿（Hit Stop）”，并确保这些反馈的强度（震动幅度0.05，停顿0.1秒）与 GameDirector 的攻击逻辑（0.3秒冷却）在时序上不冲突。

### 3. 我的交付清单

我将在 `/design/` 目录下产出两份关键文档，指导所有后续的编码和配置工作。

**交付物 1：`/design/TechnicalDesign.md` - 技术设计文档**

该文档将明确以下内容：

1.  **整体架构图**：
    - 描述主要组件（`PlayerControllerComponent`, `CombatComponent`, `TargetComponent`, `CameraManager` 等）之间的依赖关系和数据流向。
    - 例如：`Input` -> `PlayerControllerComponent` -> `CharacterPhysicsBus` (移动) & `CombatComponent` (攻击) -> `CombatBus` -> `HealthComponent` (受击) -> `FeedbackBus` (反馈)。

2.  **具体技术选型**：
    - **角色控制器**：使用 O3DE 的 `PhysX Character Controller` Gem。角色 Actor 将使用 `PhysXCharacterControllerComponent` 进行胶囊体碰撞和移动。**不**使用 Gamemootion 的复杂动画控制器。
    - **第三人称摄像机**：使用 `SpringArmComponent` + `CameraComponent`。`SpringArmComponent` 的 `Target` 设置为角色 Actor，臂长 5.0 米，角度为 -20度俯视。不启用 Gamemootion 的相机系统。
    - **攻击检测**：采用 **`OverlapShape` API**。在攻击触发的瞬间，使用 `Physics::OverlapShapeRequestBus` 发送一个扇形形状（由 `ShapeConfig` 定义）的查询，检测所有 Overlap 到的 `PhysXShape`。
    - **动画**：使用**简单的 `Transform LERP`** + 状态切换。角色在移动状态时进行平移和旋转插值；攻击状态时播放一个预设的骨骼变换序列（或使用 `SimpleAnimationComponent` 的预定义动画帧）。
    - **反馈系统**：使用 `Cinemachine` 的 `Camera shake` 或 O3DE 的 `CameraBus` 进行震动。使用 `AudioSystemComponent` 播放音效。使用 `ParticleSystemComponent` 播放命中粒子。

3.  **组件责任划分**：
    - `PlayerControllerComponent`：处理输入（WASDD/Mouse/攻击键），驱动角色移动和攻击。
    - `CombatComponent`：管理攻击状态机（待机->攻击前摇->攻击判定->攻击后摇），在判定阶段触发 `OverlapShape` 检测。
    - `HealthComponent`：管理血量（默认为 100），提供 `OnHit(float damage)` 事件。
    - `TargetComponent`：挂在目标 Actor 上，用于标识“可被攻击实体”。包含一个 `HealthComponent` 引用。
    - `FeedbackManagerComponent`：监听 `FeedbackBus`，集中处理屏幕震动、粒子效果和音效播放。

**交付物 2：`/design/DataSchemas.assetinfo` - 数据表 Schema 定义**

该文件定义所有运行时需要用到的数据结构（以 O3DE 的 Script Canvas 变量表或 `.assetinfo` 格式定义）。

- **`CharacterStats` 结构体**：
    - `GroundSpeed: float = 4.0` (米/秒)
    - `SprintSpeed: float = 7.0` (米/秒)
    - `JumpVelocity: float = 6.0` (米/秒)
    - `AirControlFactor: float = 0.3`
    - `MaxHealth: float = 100.0`
- **`AttackConfig` 结构体**：
    - `Damage: float = 10.0`
    - `RangeRadius: float = 2.0` (米)
    - `SectorAngle: float = 60.0` (度)
    - `CooldownTime: float = 0.3` (秒)
    - `HitStopDuration: float = 0.1` (秒)

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**：
    - **GameDirectorAgent**：我的 `AttackConfig` 中 `RangeRadius`, `SectorAngle`, `Damage` 等参数直接来源于其 `CoreLoopSpec.md`。必须先看到其交付物才能定稿。
    - **CreativeDirectorAgent**：其定义的“Hit Stop”时长和“屏幕震动”强度，是我实现 `FeedbackManagerComponent` 的输入。
    - **SystemDesignerAgent**：我的 `TechnicalDesign.md` 中定义的 `CombatBus` 和 `HealthBus` 事件，是其 `SystemBusContract.md` 的最直接输入。我需要先定义好这些事件，然后交给 SystemDesigner 去编写正式的 EBus 合约。
    - **GameplayProgrammerAgent**：该 Agent 将根据我的技术选型和组件设计，编写实际的 C++ 组件代码。我的文档必须足够清晰，避免其产生歧义。
    - **DevOpsAgent**：我的技术选型（如 Gamemootion vs 原生）会影响其 CI/CD 配置，需要与其同步。

- **O3DE/MCP 能力**：
    - **高风险项（需 MCP 审批）**：我的技术选型中，**使用 `OverlapShape` API 作为攻击检测** 是一个高风险项，因为在原型阶段，没做过性能测试的 `OverlapShape` 调用可能导致瞬间帧率波动。我需要将此标记为 **dry-run / needs approval**。
    - **无需 MCP 操作**：`TechnicalDesign.md` 和 `DataSchemas.assetinfo` 均为设计文档，仅需本地编辑，不涉及 Editor 操作。

### 5. 风险、验证方式、下一步执行建议

- **风险1：性能风险 - `OverlapShape` 调用开销**。
    - **描述**：攻击检测时，每帧都执行 `OverlapShape` 查询。如果关内目标数量较多（虽原型只有1-2个目标），但未来扩展可能面临性能瓶颈。
    - **验证方式**：在 M2 完成后，由 PerformanceAgent 在包含 10 个目标（而非 1-2 个）的压力场景下运行，监控 CPU 的物理模块占用。如果超过 2ms，则需将攻击检测改为 `CapsuleCast` 或缓存检测结果。
    - **建议**：本原型中，由于目标数极少，此风险级很低。我的设计是安全的。

- **风险2：动画风险 - 攻击动画与逻辑的同步**。
    - **描述**：由于使用简单的 Transform LERP 或 `SimpleAnimationComponent`，而不是 O3DE 的 `Anim Graph` + Blend Tree，**攻击伤害判定帧很难精确地与动画播放位置对齐**。可能出现“攻击动画播完了，伤害判定还没出”或“伤害已经判定，动画还在前摇”的错位问题。
    - **应对方案**：在 `CombatComponent` 中，使用一个 **固定延迟的定时器**。角色按下攻击键后，启动一个 0.3 秒的定时器，定时器结束时触发 `OverlapShape` 检测，无论动画播放到哪。攻击动画则通过 `SimpleAnimationComponent` 播放一个 0.5 秒的、不可打断的动画。**可以接受动画与逻辑有 ±0.2 秒的错位**，但不影响核心功能。
    - **验证方式**：QA 在测试时，通过开启 `T_showTooltip` 或日志输出，检查“按下攻击键”到“伤害成功触发”的时间差，确保其 <= 动画播放时间 + 0.3秒。

- **风险3（阻塞级）**: **Camera 与角色控制器的坐标空间冲突**。
    - **描述**：`SpringArmComponent` 的 `Follow` 目标是角色 Actor。如果角色 Actor 的根节点（如 `Character Controller`）在物理引擎中发生位置更新，但 `SpringArm` 没有正确跟随，导致相机抖动或错位。
    - **应对方案**：在 `PlayerControllerComponent` 中，每帧将角色 Actor 的 `WorldTransform` 传递给 `SpringArm` 的 `TargetTransform`。使用 O3DE 的 `TickBus::OnTick` 确保更新顺序正确（先更新物理，后更新相机）。
    - **验证方式**：在 M1 阶段，QA 通过角色原地跳跃和快速转向，观察相机是否平滑跟随，无抖动。如果出现抖动，需要调整 `SpringArm` 的 `Lag` 参数（如 `LagDistance` 设为 0.0，`LagRotation` 设为较小值）。

- **下一步执行建议**：
    1.  **立即行动**：输出 `/design/TechnicalDesign.md` 和 `/design/DataSchemas.assetinfo`。
    2.  **等待输入**：我需要 **GameDirectorAgent** 最终确认 `CoreLoopSpec.md`，以确保我的技术参数准确。
    3.  **启动下游**：我的文档产出后，**SystemDesignerAgent** 可以基于我定义的 `CombatBus`/`HealthBus` 编写正式的 EBus 合约。**GameplayProgrammerAgent** 可以开始编写 C++ 组件骨架。
    4.  **高风险项标记**：我标记 **`OverlapShape` 攻击检测** 为 **dry-run / needs approval**。我保留如果性能测试不达标，切换为 `CapsuleCast` 的替代路线。
    5.  **不需要 MCP 操作**：本轮我仅产出设计文档和 Schema，属于“仅产出设计/计划”类别。

### 6. 询问（如果需要）

根据询问深度限制（最多3个阻塞问题），我当前没有阻塞性问题。

- 我的所有假设（使用 `PhysX Character Controller`、`SpringArm`, `OverlapShape`, 简单动画）都是**保守且安全的**，因为它们都是 O3DE 核心功能，不以 Gamemootion 等高级 Gem 为依赖。
- 我的技术路线完全兼容 GameDirector 和 CreativeDirector 的设计。
- 唯一的高风险项（`OverlapShape` 性能）已标记为 dry-run，并提供了备用方案（`CapsuleCast`）。
