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
## 2026-04-28T10:52:38.660490+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### control-routing

好的，作为 **TechnicalDirectorAgent**，我已收到 ProducerAgent 的拆解和上下文。我的职责是确保技术实现路径稳健、可控，并有效管理性能风险。

---

## TechnicalDirectorAgent 交付物

### 1. 我理解的目标

- **最终体验**: 构建一个可运行的 O3DE 项目，实现一个 Cube 主角在 20x20m 的封闭训练场中移动、旋转视角，并通过扇形攻击检测摧毁静止的 Cube 目标。
- **我的核心职责**:
    - **确定技术栈**: 确认 O3DE 版本、激活的 Gem、C++ 组件架构。
    - **性能风险管控**: 识别并规划缓解攻击检测 (`CapsuleCast`/`OverlapSphere`)、摄像机/Spring Arm 更新等性能热点的策略。
    - **批准关键决策**: 对玩家碰撞体（Character Controller vs Rigid Body）、攻击检测的具体实现方式等做出最终技术决定。
    - **确保兼容性**: 所有技术设计必须与项目长期记忆中的性能预算、系统总线已有契约兼容，且不触发未定义的行为。

### 2. 当前需求如何兼容已有系统

新需求与既有项目记忆和 GameDirectorAgent 的设计完全兼容，无需引入新的系统或重构现有总线。

- **道具/背包系统**: **本项目无此需求**。技术设计中应避免引入任何与 `InventoryComponent` 或 `ItemID` 相关的 EBus 或数据结构。所有 Agent 在技术实现中不应假设玩家拥有道具。
- **交互系统**: **本项目无此需求**（如开门、拾取）。相关的 `XXInteractionBus` 总线在本项目中不应被实例化或监听。任何不必要的交互组件都应从预制体中移除，以减少性能开销。
- **数据层**: 仅使用 `HealthComponent` 来管理目标的简单血量（整数，3点）。`DataManager` 或 `Save/Load` 系统在本项目中不是必需的，不应被引入。`HealthComponent` 的 EBus 契约必须遵循已有规划：
    - `HealthBus::OnHit(int newHealth, EntityId attackerId)` - 当被攻击时触发。
    - `HealthBus::OnHealthZero(EntityId entityId)` - 当血量为 0 时触发。
- **EBus 契约**: 核心系统总线必须与 GameDirector 和 SystemDesigner 的规划一致：
    - `CombatBus::OnAttackHit(EntityId targetId, float distance, Vector3 hitNormal)` - 攻击命中时触发。
    - `FeedbackBus::OnTargetHit(EntityId targetId)` - 用于驱动视觉/声音反馈（颜色变化、弹跳、震动）。
    - `PlayerControllerBus::Move(Vector3 direction, float speed)` - 驱动玩家移动。
- **性能预算**: 严格遵守项目长期记忆中的预算（M1: GPU < 5ms, DC < 100; M2: CPU < 6ms, DC < 200; M3: CPU < 12ms, DC < 400）。任何可能超出预算的设计（如每帧执行多次 `CapsuleCast`）都必须拥有明确的优化回退方案。

### 3. 我要交付的具体清单

作为 TechnicalDirectorAgent，我将产出三个核心技术文档和一个项目规划文档。

#### 交付物 1: `/tech/TechnicalDesign.md` (技术设计文档)

**内容要点**：

1.  **O3DE 版本与 Gem 依赖**:
    - **版本**: O3DE 23.10.0 (LTS) 或 24.10+ (取决于 EngineIntegrationAgent 的最终选择)。我将假设使用稳定版本。
    - **核心 Gem**: `PhysX`, `LmbrCentral`, `AzFramework`, `AzCore`, `Atom_RPI`, `Atom_Feature_Common`, `Atom_Bootstrap`.
    - **项目配置**: 启用 `--profile` 构建配置用于性能测试。

2.  **玩家碰撞体方案（最终决策）**:
    - **选择**: **`PhysX Character Controller`** (胶囊碰撞体)。
    - **理由**: 提供稳定的、平滑的第三人称移动和碰撞响应，避免 `Rigid Body` 在斜坡或角落产生的异常反弹。`Character Controller` 在 O3DE 中是实现此功能的推荐方式。
    - **实现**: `PlayerControllerComponent` 应继承或包含 `AZ::PhysX::CharacterComponentBus` 的处理器，通过调用 `SetVelocity()` 或 `Move()` 来控制移动。
    - **优先级**: **高**。这是所有依赖此决策的 Agent（EditorToolsAgent, EnvironmentArtAgent）的阻塞性输入。

3.  **攻击检测技术方案（最终决策及性能风险缓解）**:
    - **第一阶段 (M2 实现)**: 在 `CombatComponent` 的 `Attack()` 函数中，使用 **`OverlapSphere`** 进行初始范围检测，然后通过角度筛选（向量点积）确定是否在 60° 扇形内。
        - **理由**: `OverlapSphere` 的计算成本低于 `CapsuleCast`，且对于静止目标，其精度完全满足要求。这直接降低了项目长期记忆中识别的高性能风险（风险1）。
        - **性能开销**: 即使在 M3 阶段有 8 个目标，单次 `OverlapSphere` 的代价也极低。
    - **执行频率**: 攻击检测 **仅限攻击按键按下或攻击动画的特定帧触发**，而不是每帧。这进一步优化了性能。`CombatComponent` 将暴露一个 `RequestAttack()` 函数，而非在 `OnTick()` 中一直执行检测。
    - **可视化 (调试)**: 在 `CombatComponent` 中添加一个可配置的调试绘制功能（使用 `AzFramework::DebugDisplayRequestBus`），在 `Attack()` 调用时绘制扇形轮廓和半径范围，方便 QA 和设计验证范围。

4.  **摄像机/Spring Arm 优化**:
    - **策略**: 使用 O3DE 标准的 `SpringArmComponent`。为避免不必要的 CPU 开销（风险2），确保以下配置：
        - **启用子帧更新**: 如果摄像机延迟（Lag）导致抖动，可以考虑开启 `CameraComponent` 的 **子帧更新**（Sub-frame Update）。
        - **物理查询优化**: `SpringArmComponent` 默认会进行碰撞检测以阻止摄像机穿透。将此碰撞查询的 `CollisionGroup` 设置为仅与“WorldStatic”层碰撞，避免与玩家或目标发生不必要的检测。
        - **启用视锥体裁剪**: 确保 `CameraComponent` 启用了 `EnableFrustumCulling`，以减少渲染开销。

5.  **反馈系统实现方案**:
    - **颜色变化**: 通过 `MaterialComponent` 在运行时动态修改材质的 `BaseColor` 参数。`FeedbackComponent` 应监听 `FeedbackBus::OnTargetHit`，然后调用 `MaterialComponentRequestBus::SetPropertyValue` 修改颜色。
    - **弹跳效果**: 使用一个简单的 **`AZ::SimpleLerp`** 或嵌入式动画在 C++ 中实现。`FeedbackComponent` 在收到 `OnTargetHit` 后，启动一个协程或定时器，将目标实体沿 Y 轴在 0.2 秒内向上移动 0.1m，然后恢复原位。这比使用 AnimGraph 或物理模拟更轻量、更可控。
    - **摄像机震动**: 调用 `CameraComponentRequestBus::AddCameraShake()` 或通过 `ViewportRequestBus` 应用一个微小的随机偏移。此操作非常轻量。

#### 交付物 2: `/tech/PerformanceRiskRegister.md` (性能风险登记册)

基于项目长期记忆中的风险，结合新需求进行细化：

| 风险ID | 风险描述 | 触发条件 | 影响 | 等级 | 缓解措施 | 负责人 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| PR-01 | **攻击检测性能** | M2 阶段，如果 `OverlapSphere`（或初始方案的 `CapsuleCast`）每帧执行，CPU 帧时间可能超标。 | 攻击时帧率骤降，影响战斗体验。 | **高** | 1. **攻击检测不每帧运行**，仅在 `RequestAttack()` 时触发。 2. 使用 `OverlapSphere` 替代 `CapsuleCast`。 3. 优化 `CollisionGroup`，仅检测 `Target` 层。 | GameplayProgrammerAgent |
| PR-02 | **摄像机 Spring Arm 开销** | M1 基线显示，Spring Arm 的物理查询（防穿透）可能消耗 CPU 时间。 | CPU 帧时间基线偏高，压缩 M2/M3 的优化空间。 | **中** | 1. 将 Spring Arm 碰撞组限制为 `WorldStatic`。 2. 如果基线超标，启用 **子帧更新**。 3. 启用视锥体裁剪。 | GameplayProgrammerAgent / EditorToolsAgent |
| PR-03 | **资产加载/卸载卡顿** | M3 阶段加载粒子或音效（如果有）时，可能导致瞬间帧率下降。 | 进入新区域或攻击目标时出现卡顿。 | **低** | 1. 在关卡初始化时（玩家控制前）**异步预加载**所有特效和音效资产。 2. 使用 `Asset::BlockUntilReady` 确保加载完成。 3. 如果无法预加载，则使用对象池回收粒子效果。 | ScriptingAgent / EnvironmentArtAgent |
| PR-04 | **模型/材质Shader编译** | 首次运行或材质修改后，Shader 编译导致严重卡顿。 | 启动后或修改材质后帧率极低。 | **高** | 1. **禁用** 开发模式下的热重载。 2. 使用 **预先编译的 Shader 缓存**（`.shadercache`），确保在 Profile 模式下无运行时编译。 3. 在 CI 中强制生成 Shader 缓存。 | EngineIntegrationAgent / DevOpsAgent |

#### 交付物 3: `/tech/ComponentArchitecture.md` (组件架构图)

**C++ 组件设计**：

- `PlayerControllerComponent`:
    - 依赖: `CharacterControllerBus`, `CameraRequestBus`, `InputRequestBus`.
    - 功能: 处理 WASD 输入，通过 `CharacterControllerBus::Move()` 驱动胶囊控制器。处理鼠标输入，通过 `CameraRequestBus` 旋转摄像机。
    - 属性: `MoveSpeed` (float, 可配置), `MouseSensitivity` (float, 可配置).

- `CombatComponent`:
    - 依赖: `PhysX::OverlapSphereRequestBus`, `TransformBus`, `HealthBus` (用于询问目标血量? 不, 攻击后由 `HealthBus` 驱动).
    - 功能: 监听 `InputRequestBus` (攻击键), 执行 `OverlapSphere` 检测并筛选角度, 命中后触发 `CombatBus::OnAttackHit`.
    - 属性: `AttackRange`, `AttackAngle`, `CooldownTime`.

- `HealthComponent`:
    - 依赖: `CombatBus`, `FeedbackBus`.
    - 功能: 监听 `CombatBus::OnAttackHit` (或直接由 `CombatComponent` 调用 `TakeDamage` 函数), 减少血量, 触发 `FeedbackBus::OnTargetHit`. 当血量为 0 时, 触发 `HealthBus::OnHealthZero` 并销毁/隐藏实体。
    - 属性: `MaxHealth` (int, 可配置).

- `FeedbackComponent` (可选, 可内联到 `HealthComponent` 或由 Lua 实现):
    - 依赖: `MaterialComponentRequestBus`, `TransformBus`, `CameraRequestBus`.
    - 功能: 监听 `FeedbackBus::OnTargetHit`, 执行颜色变化、弹跳、摄像机震动。

**Lua/Script Canvas 角色**:
- 客户端脚本（Lua）将用于监听 `HealthBus::OnHealthZero` 事件，并触发“目标 Cube 炸裂成 8 个小 Cube”的视觉特效。这可以避免在 C++ 中硬编码复杂的粒子逻辑，方便迭代。
- **TelemetryBridge.lua** 将按照 TelemetryAgent 的规划进行实现。

#### 交付物 4: `/tech/ImplementationSchedule.md` (实现时间表)

| 里程碑 | 技术活动 | 负责人 | 依赖 | 预计时间 |
| :--- | :--- | :--- | :--- | :--- |
| **M1** | 1. EngineIntegrationAgent 创建项目，编译 Profile 配置。 <br> 2. `PlayerControllerComponent` 实现 WASD 移动和摄像机控制。 <br> 3. 创建简单的 `HealthComponent` (仅存根)。 <br> 4. O3DE Editor 创建关卡 (地、墙、Cube 主角、目标)。 | EngineIntegrationAgent, GameplayProgrammerAgent, EditorToolsAgent | 技术设计审批 | 2 天 |
| **M2** | 1. `CombatComponent` 实现 `OverlapSphere` 攻击检测。 <br> 2. `HealthComponent` 实现完整血量逻辑。 <br> 3. `FeedbackComponent` 实现颜色变化、弹跳。 <br> 4. 摄像机震动逻辑。 <br> 5. 性能基线测试。 | GameplayProgrammerAgent, ScriptingAgent, PerformanceAgent | M1 完成, SystemBus 合同 | 3 天 |
| **M3** | 1. 部署 8 个目标。 <br> 2. 目标炸裂特效 (Lua 实现 + 粒子预加载)。 <br> 3. 性能优化 (监控 PR-01 到 PR-04)。 <br> 4. 自动化测试脚本。 <br> 5. CI 流水线配置。 | GameplayProgrammerAgent, ScriptingAgent, AutomationTestAgent, DevOpsAgent | M2 完成, 性能基线 | 4 天 |

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**:
    - **GameDirectorAgent** (高): 其 `CoreLoopSpec.md` 是所有技术设计的源头，定义了攻击范围、速度、冷却等关键数值。我依赖于其验收标准来设定性能测试用例。
    - **SystemDesignerAgent** (高): 其 `SystemBusContract.md` 定义了 `CombatBus`, `HealthBus`, `FeedbackBus` 的确切名称和参数类型。我需要这个来确保我的 C++ 组件定义与总线事件完全匹配。
    - **EngineIntegrationAgent** (高): 我需要其成功创建和编译项目，以便能在任何编辑器或运行时环境进行代码开发。我依赖其提供的 `CMakeLists.txt` 来添加我的新组件文件。
    - **GameplayProgrammerAgent** (高): 依赖其编写我设计的 `PlayerControllerComponent`, `CombatComponent`, `HealthComponent` 的 C++ 代码。
    - **EditorToolsAgent** (中): 我需要其创建的占位资产（材质、预制体）来在游戏中进行可视化调试和性能测试。
    - **PerformanceAgent** (中): 我将指导其使用 O3DE Profiler 来采集特定性能数据（如 `OverlapSphere` 的耗时），以验证我的风险缓解措施是否有效。
    - **QA Agent / AutomationTestAgent** (低): 其测试计划将验证我的性能风险缓解措施是否达到了预期效果（例如，攻击检测没有导致帧率下降）。

- **O3DE/MCP 能力**: 本轮 **不需要任何高风险 MCP 操作**。我的产出全部是技术设计文档。所有需要 Editor 或 IDE 执行的操作（如创建 C++ 文件、修改 CMake、在 Editor 中创建资产）将在后续由 GameplayProgrammerAgent 和 EditorToolsAgent 在收到我的设计后执行。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): 攻击检测性能优化措施 (PR-01) 的实际效果不达预期**。
    - **验证方式**: M2 验收时，PerformanceAgent 将使用 O3DE Profiler 的 `Physics Tick` 视图，采集 `CombatComponent::Attack()` 执行时的 **物理步耗时**。目标是在 8 目标场景下，物理步总耗时 < 1ms。如果超标，则需要在 `CombatComponent` 中启用“帧延迟执行” (Frame Delay Execute) 策略，将执行推迟一帧以分散负载。
    - **回退方案**: 如果 `OverlapSphere` 仍超标，则进一步优化：**降低检测频率**，从每次攻击检测变为每 2 帧检测一次（对于类魂游戏，玩家通常不会在 1/60 秒内连按两次攻击键）。如果在视觉上可接受，则采用。

- **风险2 (中): `PlayerControllerComponent` 的 `CharacterController` 实现不稳定**。
    - **验证方式**: 在 M1 验收时，QA 将测试滑动、旋转、碰撞墙壁等场景。如果出现“角色卡进地面”、“爬坡时颤抖”等问题，则需回退检查 `Character Controller` 的配置参数（如 `StepHeight`, `SlopeLimit`）。
    - **回退方案**: 如果 `PhysX Character Controller` 无法在 2 天内稳定工作，我将批准使用 **`Rigid Body`** + **`Box Collider`** (保留盒子形状) 作为临时替代方案。但性能风险会略有增加。

- **下一步执行建议**:
    1.  **立即行动**: 将 `/tech/TechnicalDesign.md`, `/tech/PerformanceRiskRegister.md`, `/tech/ComponentArchitecture.md`, `/tech/ImplementationSchedule.md` 这四个文档写入技术设计目录。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 产出 `SystemBusContract.md` 后，我将更新 `ComponentArchitecture.md` 中的总线定义，确保精确匹配。
    3.  **启动下游**: 我的 **Component Architecture** 一旦完成，即可驱动 **GameplayProgrammerAgent** 开始编写 C++ 代码。我的 **Performance Risk Register** 将驱动 **PerformanceAgent** 定义具体的性能测试用例。
    4.  **初始执行**: 在 M1 阶段，当 GameplayProgrammerAgent 提交 `PlayerControllerComponent` 的代码后，我将审查其是否严格遵循我的技术设计（特别是 `CharacterController` 的实现和攻击检测的非每帧执行逻辑）。如果不符合，我将否决 PR。

**本轮输出结束**。我已制定了技术路线和风险管理计划。下一步行动由 GameplayProgrammerAgent 和 SystemDesignerAgent 的产出驱动。
## 2026-04-28T11:13:24.194772+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### control-routing

好的，TechnicalDirectorAgent 已就位。我已理解上游 ProducerAgent 的输出、项目长期记忆及所有下游 Agent 的初步设计。

### 1. 目标理解

作为 XXProject 的技术总监，我的核心目标是：
- **批准技术路线**：确保所有代理选择的实现路径（C++组件、Lua脚本、材质/Prefab、CI/CD）兼容且风险可控。
- **定义技术规范**：输出 `TechnicalDesign.md`，明确构建配置（Profile vs Debug）、测试框架（`AzTestRunner`）、C++组件规范（命名约定、EBus契约）。
- **控制技术风险**：识别并缓解与Soul-like原型相关的关键风险（性能、碰撞、无头测试等）。
- **确保向下兼容**：检查新增需求（锁定视角、多目标、战斗日志）是否与现有EBus、数据流和资产定义冲突，提出兼容方案。

**本轮输出**：`/docs/TechnicalDesign.md`

---

### 2. 当前需求如何兼容已有系统

新需求“第三人称Soul-like单机动作游戏”与项目记忆**完全兼容**。已定义为“非目标”的事项（如AI、动画、UI、音效）不会引入新系统。所有新增功能（锁定视角、多目标、战斗日志）均可在现有EBus和数据模型上构建。

| 新需求 | 兼容方案 |
| :--- | :--- |
| **第三人称视角** | 使用 O3DE 的 `CameraComponent` + `SpringArmComponent`。`PlayerControllerComponent` 将不直接控制视角旋转，而是创建 `CameraComponent` 作为子实体，`SpringArmComponent` 会跟随角色位移并提供平滑跟随。**这避免了重构M1移动系统**。 |
| **锁定视角系统** | 基于 `CombatBus` 和 `HealthBus`。新增 `LockOnComponent`（或通过Lua实现），它使用 `Physics::RayCast` 或 `OverlapEntities` 寻找最近的 `Target` 标签实体。锁定后，`SpringArmComponent` 或 `CameraComponent` 的 `LookAt` 目标切换为锁定目标。**这无需新增EBus，只需复用现有转换和物理API**。 |
| **多目标战斗** | 在 `Target` Prefab 层级结构中兼容。`CombatBus::Attack` 将检查目标 `HealthComponent` 有效性。多个目标意味着 `Target_1`, `Target_2`... 每个都独立拥有 `HealthComponent`。`LockOnComponent` 在数组中切换当前目标。**无需改动核心数据模型**。 |
| **战斗日志** | 在 `CombatBus::OnAttackHit` 和 `HealthBus::OnHealthZero` 事件中插入日志埋点。使用 `AZ::Debug::Trace` 或直接写入文件。**不修改现有事件参数，只增加监听器**。 |
| **攻击反馈（变色、震退）** | `CharacterArtAgent` 已定义通过 `Material` 和 `Transform` 操作。`GameplayProgrammerAgent` 应在 `CombatComponent` 中发送 `CombatBus::OnAttackHit` 事件。由 `ScriptingAgent` 或 `GameplayProgrammerAgent` 实现的Lua脚本监听此事件，修改目标材质颜色和位置。**不修改C++事件签名，只增加Lua消费端**。 |
| **目标摧毁（爆炸为8个小Cube）** | `HealthComponent` 当前定义 `OnHealthZero` 事件。`CharacterArtAgent` 已定义粒子效果。在M2阶段，Lua脚本监听此事件，执行`Spawner`操作（生成8个预制体）。**核心战斗逻辑不变**。 |

**结论**：无需新的EBus。所有新增功能通过**组合现有事件**和**添加C++/Lua组件**实现。命名约定（如 `Target_*`）由 `EnvironmentArtAgent` 保证，与 `LockOnComponent` 的搜索逻辑一致。

---

### 3. 交付物清单

我将输出 `/docs/TechnicalDesign.md`。

**文件路径**: `/docs/TechnicalDesign.md`

**内容大纲**:

```
# Technical Design Document - XXProject (Soul-like Prototype)

## 1. 构建配置
- **构建类型**: Profile, Debug.
- **推荐Profile**：所有CI和运行时测试使用Profile构建（开启优化，不开启Debug断言）。
- **Debug用途**：仅用于本地开发调试。
- **CMake Generator**: Visual Studio 17 2022 (v143), 确保所有开发者一致。
- **可选工具**: ccache/sccache（如果编译时间>15分钟则必须启用）。

## 2. 测试框架
- **单元/集成测试**: AzTestRunner.
    - 测试目标：`XXProject.Tests` (STATIC library).
    - `target_link_libraries`: 测试目标 `target_link_libraries(XXProject.Tests PRIVATE XXProject.Static AzTest::AzTest)`
    - 测试命令：`./build/bin/profile/XXProject.Tests` (或 `AzTestRunner.exe`)
- **自动化测试**: 基于 O3DE Editor 的 `RunAutomationTests` 命令。
    - 前提：Editor 启动，项目加载成功。
    - **保守假设**：CI中通过 `-NullRenderer` 启动 Editor，加载脚本并执行。如果此方式不可靠，回退方案为构建独立的 `XXProject.AutomationLauncher`（`azslc` 和 `aztest` 集成）。
    - 测试脚本类型：Script Canvas（由 AutomationTestAgent 创建）。
- **性能测试**: 使用 O3DE Profiler (`AZ_PROFILE_SCOPE`)。
    - `GameplayProgrammerAgent` 必须在 PhysX 查询和攻击处理代码中添加 `AZ_PROFILE_SCOPE` 宏。
    - 工具：`O3DE Profiler` (Editor内) 或 `RenderDoc` (用于GPU).

## 3. C++ 组件规范
- **命名空间**: `XXProject`
- **核心组件**:
    - `PlayerControllerComponent`: 处理 WASD 移动，暴露 `PlayerControllerBus`。
    - `CombatComponent`: 处理攻击（冷却、碰撞检测），暴露 `CombatBus`。
    - `HealthComponent`: 管理生命值，暴露 `HealthBus`。
    - `LockOnComponent`: (M2新增) 锁定目标，暴露 `LockOnBus` (可选)。
- **EBus 契约**:
    - `PlayerControllerBus`:
        - `Move(InputVector: Vector2)` — 移动输入。
        - `OnPlayerMoved(Position: Vector3, Rotation: Quaternion)` — 广播移动事件。
    - `CombatBus`:
        - `Attack(TargetEntityId: EntityId)` — 尝试攻击。
        - `OnAttackHit(TargetEntityId: EntityId, Damage: float)` — 攻击命中事件。
        - `OnAttackCooledDown()` — 冷却结束事件。
    - `HealthBus`:
        - `TakeDamage(Damage: float)` — 受到伤害。
        - `OnHealthChanged(OldHealth: float, NewHealth: float)` — 生命值变化事件。
        - `OnHealthZero(EntityId)` — 生命归零事件。
- **数据流**:
    1. 输入 -> `PlayerControllerComponent` -> `Move()` -> `PhysX Character Controller` -> 位置更新。
    2. 攻击 -> `CombatComponent::Attack()` -> `RayCast`/`Overlap` -> 检测目标 -> `HealthBus::TakeDamage()` -> `HealthComponent` -> `OnHealthChanged` & `OnAttackHit` -> Lua脚本处理反馈。
    3. 锁定 -> `LockOnComponent` -> `Physics::RayCast` -> 寻找 `Tag = "Target"` -> 设置 `Camera::LookAt` 目标。

## 4. 风险缓解措施（优先级）
1.  **无头模式崩溃 (PCI: High)**: 
    - 缓解: `ci_config.yaml` 中将自动化测试步骤放在构建之后立即执行。CI环境中预先验证 `-NullRenderer` 是否支持。否则采用 `-rm NullRenderer` 或构建独立测试Launcher。
2.  **CMake配置不兼容 (PCI: High)**:
    - 缓解: 所有 `find_package` 和 `target_link_libraries` 必须包含 `PUBLIC/PRIVATE` 关键字。`BuildMasterAgent` 在 `CMakeLists.txt` 中采用显式 `PUBLIC` 标记。
3.  **碰撞体与Mesh不匹配 (PCI: Medium)**:
    - 缓解: `CharacterArtAgent` 指定 `PhysX Character Controller` 的半径和高度。`GameplayProgrammerAgent` 在代码中确保碰撞体尺寸与视觉 Mesh 匹配。QA 通过手动检查穿透来验证。
4.  **材质/反馈性能开销 (PCI: Medium)**:
    - 缓解: `CharacterArtAgent` 要求不使用材质实例化。`GameplayProgrammerAgent` 通过 C++ EBus 事件直接修改 `MaterialComponent` 的 `BaseColor` 属性，或由 `ScriptingAgent` 在Lua中调用 `MeshComponentRequestBus::GetIndices` 和 `MaterialRequestBus::SetProperty` 以避免创建新材质实例。
5.  **锁定视角错误 (PCI: Medium)**:
    - 缓解: `LockOnComponent` 在初始化时预查询所有 `Target` 标记实体列表，避免每帧 `RayCast`。视角转换使用 `Lerp` 插值，由 `CameraComponent` 的 `SpringArm` 模块实现。

## 5. 技术路线
- **M1**: 纯C++实现 `PlayerControllerComponent` (移动), `CombatComponent` (攻击碰撞检测)。材质/prefab通过 EditorToolsAgent 手动创建。无Lua脚本。
- **M2**: 基于C++ EBus 事件的 Lua 脚本（由 ScriptingAgent 创建）。`LockOnComponent` (C++ 或 Lua) 实现锁定逻辑。`Target` Prefab 添加 `HealthComponent`。攻击反馈（变色、震退）通过Lua实现。
- **M3**: 多目标支持。`LockOnComponent` 增强为支持实体数组切换。战斗日志埋点插入。性能基线验证。
```

---

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**:
    - **GameplayProgrammerAgent (高)**: 我的 `TechnicalDesign.md` 中的组件规范（EBus命名、参数）需要与其最终代码实现一致。我必须依赖其定义 `CombatBus::Attack` 等确切签名。如果开发过程中有变动，我将更新技术文档。
    - **BuildMasterAgent (高)**: 其提供的 `CMakeLists.txt` 必须包含 `XXProject.Static` 库，并正确链接 `AzTest::AzTest`。我的 `AzTestRunner` 配置依赖于此。
    - **DevOpsAgent (中)**: 我的无头测试方案（`-NullRenderer` vs 独立测试Launcher）需要 DevOpsAgent 在CI中验证。如果无头模式失败，我将更新 `TechnicalDesign.md` 的回退方案。
    - **EditorToolsAgent / EnvironmentArtAgent (低)**: 其使用的实体命名约定（`Target_1`, `PlayerCube`）只要符合我的 `LockOnComponent` 的 `Tag` 搜索条件即可（搜索 `Tag=="Target"`，无需实体名字精确匹配）。

- **O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物是纯文本Markdown文件，无需访问Editor、IDE或CI系统。

---

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): 无头模式 CI 启动器崩溃**。这是已知的最严重风险。
    - **验证方式**: 在M1构建通过后，DevOpsAgent 必须立即在CI环境中手动执行 `./build/bin/profile/XXProject.Launcher -NullRenderer`。如果崩溃，立即停止CI，并采用**回退方案**：构建独立的自动化测试Launcher（`XXProject.AutomationTests`）。
    - **下一步**: 将此项验证列为CI阶段的第一步。如果失败，`TechnicalDesign.md` 中的“无头模式”章节将被标记为 **采用回退方案**。

- **风险2 (中): 锁定视角的 `RayCast` 在无头模式下因无渲染依赖而失败**。
    - **验证方式**: 在M2阶段，`LockOnComponent` 应使用 `Physics::OverlapEntities` 而非 `RayCast`（因为Overlap不依赖渲染）。我应在 `TechnicalDesign.md` 中添加此约束。验证时，在无头模式下通过日志确认 `LockOnComponent` 能找到 `Target` 实体。
    - **下一步**: 在M2设计评审中，要求 GameplayProgrammerAgent 确认 `LockOnComponent` 的实现，并强制使用 `Physics` 的物理查询接口。

- **风险3 (低): 战斗日志格式不一致**。
    - **验证方式**: 所有 `OnAttackHit` 和 `OnHealthZero` 的监听器使用统一的日志格式（时间戳、实体ID、伤害值）。我将在 `TechnicalDesign.md` 中强制定义日志格式，并由 QAAgent 和 TelemetryAgent 验证。
    - **下一步**: 在M2中期，与 TelemetryAgent 对齐日志字段定义。

- **下一步执行建议**:
    1.  **立即行动**: 输出 `/docs/TechnicalDesign.md`。
    2.  **等待输入**: 等待 `GameplayProgrammerAgent` 确认 C++ 组件的确切 EBus 签名。我可以先输出占位符，待确认后更新。
    3.  **启动下游**: 将技术规范广播给所有相关Agent，特别是 `GameplayProgrammerAgent`, `AutomationTestAgent`, `DevOpsAgent`，确保大家对构建、测试、组件规范达成共识。
    4.  **初始执行**: 在M1构建生成后，验证 `AzTestRunner` 能否正常发现并运行测试。

---

**TechnicalDirectorAgent 本轮输出结束。** 我已产出技术设计文档。等待上游 Agent 的代码实现，届时我将审查其是否符合此规范，并在必要时更新。
