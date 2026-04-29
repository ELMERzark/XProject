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
## 2026-04-28T13:58:35.911354+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### control-routing

好的，TechnicalDirectorAgent 收到。作为 XXProject 的技术总监，我将基于 ProducerAgent、GameDirectorAgent 和其他上游 Agent 的产出，以及项目长期记忆，对 M1 原型的技术路线进行审查、风险控制和方案选择，并输出对后续 Agent 的约束和要求。

---

## TechnicalDirectorAgent 交付物

### 1. 我理解的目标

我理解 M1 的目标是：**在 O3DE 引擎中，使用纯占位资源（Cube、纯色材质），构建一个可玩的 20x20m 封闭竞技场原型，实现 WASD 移动 + 基础近战攻击（Box Overlap 检测）+ 攻击反馈（目标变色 + 玩家硬直）。所有功能必须基于 O3DE 的标准组件和极简 C++ 组件实现，且编译通过后才能在 Editor 中使用。**

核心挑战在于：**如何在严格控制技术风险（避免 Editor 崩溃、组件注册失败、物理冲突）的前提下，快速打通从 “设计 -> 代码 -> 编译 -> 编辑 -> 运行” 的完整链路。**

关键的技术决策点包括：
- 攻击检测的实现方式：Overlap 检测 vs. CapsuleCast。
- 攻击硬直和冷却的实现方式：Tick 计时 vs. AZ::Event。
- 目标变色的实现方式：C++ 直接操作 Material 属性 vs. Event 通知 Lua 脚本。
- 攻击硬直时对移动的阻断：PlayerControllerComponent 内部状态机 vs. 外部 Event 通知。
- CI/CD 构建配置（Profile vs. Debug）和对今后扩展的辐射影响。

### 2. 当前需求如何兼容已有系统

我的审查结论是：**当前需求与已有系统高度兼容，无架构冲突。** 关键兼容性点分析如下：

- **道具、背包、交互系统 (M3/M4)**：M1 完全不涉及，无冲突。我的技术路线不会预埋任何与这些系统相关的代码或数据，以避免未来的重构成本。
- **数据模块**：M1 没有复杂的数据持久化需求。攻击硬直、冷却、目标重生等状态均为运行时瞬态，直接使用成员变量存储即可，无需引入数据表格或 Asset 文件。这与 “stats_balance (M1)” 模块当前简化设计（无数值表格）一致。
- **EBus 契约**：我批准 `GameDirectorAgent` 定义的简化版 M1 EBus 契约：
    - `CombatBus::Attack(EntityId sourceEntityId)` — 无返回值，纯事件触发。这将通过 `AZ::Event` 实现，避免阻塞调用。
    - `CombatBus::OnAttackHit(EntityId targetEntityId, float damage)` — 纯事件广播。
    - `CombatBus::OnAttackComplete(EntityId sourceEntityId)` — 纯事件广播。
    **技术确认**：该系统使用 `AZ::Event` 而非 `EBus` 的 `EventQueue` 可以降低复杂度，`AZ::Event` 是组件间通信的现代 O3DE 方式，且支持多播。但在攻击硬直时阻断移动的需求，我建议使用 **PlayerControllerComponent 内部的简单布尔状态 (`m_isBusy`)** 而非事件总线，以避免帧时序问题。详见风险2。
- **Prefab 和组件**：我确认 `Player_Cube` Prefab 将挂载 `PhysX Character Controller` 和 `PlayerControllerComponent`。`Target_Stake` Prefab 将挂载 `PhysX Collider`（Box 静态）、`Mesh` 以及一个新的 `TargetComponent`（M1 极简版本，仅负责受击变色逻辑）。**注意**：`Target_Stake` 在 M1 不需要 `HealthComponent`，这符合项目记忆。
- **性能基线**：M1 目标（1个玩家 + 1个静止目标 + 5面墙壁 + 1个地板）的总 Collider 数为 8 个，`Draw Calls` 小于 20。这完全满足 `PerformanceAgent` 设定的基线（总 Draw Calls < 10，总Collider数 < 7 是空场景基线，有目标后仍远低于性能风险阈值）。

### 3. 我要交付的具体清单

我的交付物是一份 **“M1 技术实施方案与约束文档”**，同时包含对关键风险项的签名确认和代码编写指引。

**交付物路径**: `/doc/technical/M1_TechnicalRoute.md`

**交付物内容概要**:

```markdown
# M1 Technical Implementation Route

## 1. 技术架构决策

### 1.1 攻击检测方式：Box Overlap (已批准)
- **理由**：实现简单，代码量少，无需处理物理碰撞回调的复杂生命周期，且明确规定忽略 `Player_Cube` 自身和玩家控制的 `Character Controller`。此决策已由 GameplayProgrammerAgent 确认。
- **实现细节**：在 `PlayerControllerComponent::OnTick()` 中，于攻击触发帧（或攻击持续帧）内创建 `AZ::Physics::OverlapRequest`。球的 Shape 为 Box，尺寸 1m x 0.5m x 1m（可调），位置为角色前方 2m。过滤忽略层 `NPC`（不启用）并将玩家自身设为忽略。

### 1.2 攻击硬直与冷却机制：PlayerControllerComponent 内部 Tick 计时 (已批准)
- **理由**：避免引入额外组件或复杂的状态机。`PlayerControllerComponent` 是最佳宿主，因为它控制着角色移动输入的处理。
- **实现细节**：`PlayerControllerComponent` 内部存储两个计时器（`m_attackCooldownTimer` 和 `m_busyTimer`）。`OnTick()` 中：
    1.  检查 `m_attackCooldownTimer` 是否 ≤ 0。若为否，则忽略攻击输入（无反馈）。
    2.  若玩家按左键且冷却已结束，触发 `CombatBus::Attack` 事件，重置 `m_attackCooldownTimer = 0.5f`，设置 `m_busyTimer = 0.3f`，并标记 `m_isBusy = true`。
    3.  在 `OnTick()` 开头，如果 `m_busyTimer > 0`，直接跳过 WASD 移动输入的处理，并递减 `m_busyTimer`。
    4.  在 `OnTick()` 末尾，递减 `m_attackCooldownTimer`（即使玩家不攻击也递减）。
- **EBus 事件广播时机**：`CombatBus::OnAttackComplete` 在 `m_busyTimer` 变为 0 时广播。

### 1.3 目标受击反馈：C++ 直接操作 Material 属性 (`AZ::RPI::MaterialPropertyIndex`) (已批准)
- **理由**：M1 不涉及 Lua 脚本，C++ 直接操作最可靠、延迟最低，且代码量最少。`TargetComponent` 将直接持有对实体 Mesh 的 Material 引用，并在 `OnAttackHit` 响应时修改颜色。
- **实现细节**：`TargetComponent` 在其 `Activate()` 中，获取其绑定的 `AZ::Render::MeshComponent` 并获取其 Material。然后查找 `baseColor` 属性的 `MaterialPropertyIndex`。当 `OnAttackHit` 事件触发时，将 `baseColor` 设为红色，并设置一个计时器（0.2s），计时器到时后恢复为原始颜色。

## 2. 项目配置与 Gem 依赖

- **严格要求**：`CMakeLists.txt` 必须包含 `find_package(O3DE)` 和 `find_package(PhysX REQUIRED)`，并 `target_link_libraries(${PROJECT_NAME}.Static PUBLIC AZ::Physics AZ::PhysX::PhysX)`。
- **构建配置**：**强制使用 `Profile` 构建**。Debug 构建由于优化较少，可能导致性能数据异常，不适合用于 M1 性能验证。`DevOpsAgent` 的 CI 配置必须相应指向 Profile 构建产物。
- **编辑器组件注册**：新创建的 C++ 组件（`PlayerControllerComponent`， `TargetComponent`， `AttackComponent`（如果独立））必须在 `Editor` 启动时自动注册。这由 `AZ_COMPONENT` 宏和 `.inline` 文件保证。

## 3. 预定义的组件命名和层级约定

- **PlayerControllerComponent**：负责处理 WASD 移动、鼠标视角控制、攻击触发、硬直状态、冷却计时。
- **TargetComponent**：负责监听 `CombatBus::OnAttackHit` 事件，并操作其绑定的 Mesh 材质颜色属性。**不包含 HealthComponent**。
- **层级**：`Player_Cube` 层级设置为 `Player`；`Target_Stake` 层级设置为 `Target`。物理查询（Overlap）应只检测 `Target` 层。
- **层级分配表**：
    | 层级 | 实体 |
    | :--- | :--- |
    | `Player` | `Player_Cube` |
    | `Target` | `Target_Stake` |
    | `Environment` | `Floor`, `Wall` |

## 4. 组件协作流程 (Tick 时序)

```
Frame 0:
1. Engine Tick -> `PlayerControllerComponent::OnTick()`:
   - `m_isBusy` = false, WASD 接受输入 -> 玩家位置更新。
   - `m_attackCooldownTimer` 递减。
2. 玩家按鼠标左键: OnAction("attack") 触发。
   - 在 `OnTick()` 内：检查 `m_attackCooldownTimer <= 0`:
     - 是：触发 `m_mouseOverlap` 执行 Box Overlap。
       - 命中 `Target_Stake`：
         - 广播 `CombatBus::OnAttackHit(targetId, 1.0f)`。
         - `TargetComponent::OnAttackHit` 执行变色逻辑。
         - 设置 `m_isBusy = true`, `m_busyTimer = 0.3s`。
         - 设置 `m_attackCooldownTimer = 0.5s`。
         - 触发 `Player_Cube` Mesh 缩放动画。
       - 未命中：仅执行攻击冷却。
3. 下一个 Tick:
   - `PlayerControllerComponent` 检测 `m_isBusy == true`:
     - 忽略 WASD 输入，递减 `m_busyTimer`。
     - 当 `m_busyTimer == 0` 时，广播 `CombatBus::OnAttackComplete(selfId)`。
```

## 5. 对 EditorToolsAgent 和 EnvironmentArtAgent 的约束

- **必须等待 BuildMasterAgent 报告 `XXProject.Launcher (Profile)` 构建成功** 后，才能在 Editor 中加载或挂载 `PlayerControllerComponent` 和 `TargetComponent`。过早操作会导致组件未注册，Editor 崩溃。
- **Prefab 依赖**：`Player_Cube.prefab` 和 `Target_Stake.prefab` 在 M1 阶段只应包含我上文指定的组件。`HealthComponent` 等 C++ 组件应在 M2 阶段 `GameplayProgrammerAgent` 完成代码注册后，通过一个 Prefab 修补工作流添加，而不是在 M1 就放入。
- **材质路径**：遵循 `Assets/Materials/Prototype/` 路径。

## 6. 与其他 Agent 的接口数据定义 (Technical Data Contract)

- **输入**：`CombatBus::Attack(EntityId sourceEntityId)` — 由 `PlayerControllerComponent` 发射。
- **输出**：`CombatBus::OnAttackHit(EntityId targetEntityId, float damage)` — 由 `TargetComponent` 监听。
- **输出**：`CombatBus::OnAttackComplete(EntityId sourceEntityId)` — 由 `PlayerControllerComponent` 发射。
- **物理层**：`AZ::Physics::OverlapRequest` — 用于攻击命中判定。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 需要其按照我的技术路线文档，编写 `PlayerControllerComponent`、`TargetComponent` 的 C++ 代码，并集成物理 Overlap 检测。这是我的方案能否执行的关键。 |
| **BuildMasterAgent** | **高 (阻塞)** | 需要其确认 Profile 构建编译成功，并生成可供 Editor 加载的 DLL 或可执行文件。这是 Editor 侧工作的先决条件。 |
| **EditorToolsAgent** | **中** | 需要其在代码编译通过后，在 Editor 中创建 `Player_Cube` Prefab（挂载 `PlayerControllerComponent`）和 `Target_Stake` Prefab（挂载 `TargetComponent`）。 |
| **SystemDesignerAgent** | **中** | 需要其提供正式的 `CombatBus` 头文件（函数签名和事件类型定义）。我假设其会使用 `AZ::Event`。 |
| **DevOpsAgent** | **低** | 需要其确认 CI 配置指向 Profile 构建，并且可以在 CI 环境中运行无头测试。 |
| **AutomationTestAgent** | **低** | 需要其在测试脚本中引用我们定义的组件和 EBus 契约，我在技术路线中已预定义。 |

**O3DE/MCP 能力**：**本轮不需要 MCP 操作**。我产出的技术方案是纯文档。对组件代码的审核、对物理层的分析、对构建配置的确认，均基于理论分析和技术直觉，无需访问 O3DE 引擎或 Editor。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): Profile 构建编译失败，导致 EditToolsAgent 无法开始工作。**
    - **验证方式**: 在 GameplayProgrammerAgent 提交代码后，由 BuildMasterAgent 执行一次 `cmake --build build --config Profile`。如果失败，错误日志会被发布到构建报告中。
    - **缓解措施**: GameplayProgrammerAgent 必须确保其代码中没有使用 `AZ::Debug` 等仅在 Debug 构建中可用的宏，且所有 `target_link_libraries` 路径正确。

- **风险2 (中): 物理 Overlap 检测的 Box 位置和尺寸在运行时因为 `Player_Cube` 的坐标变换而出现偏差，导致攻击无法命中。** 这是一个常见的物理调试坑。
    - **验证方式**: 在 M1.2 组装完成后，由 QA 或 EditorToolsAgent 在 Editor 中手动测试攻击范围。如果 2m 处无法命中，则将 Overlap 位置改为角色碰撞体前方 1.5m。
    - **缓解措施**: 在 `PlayerControllerComponent` 中，将 Overlap 的偏移量、尺寸定义为 `AZ::Edit::Attributes` 可编辑属性（`m_attackOverlapPosOffset` 和 `m_attackOverlapSize`），以便在 Editor 中无需重新编译代码即可调整。这是 **代码编写的一个关键要求**。

- **风险3 (低): 目标变色在非 Profiler 构建（如 Release Editor 或 GameLauncher）中由于缺少 Profile 宏或 Render Pipeline 问题而无法正常工作。**
    - **验证方式**: 使用 Profile 构建的 GameLauncher 运行 M1 关卡，手动攻击目标，观察是否变色。
    - **缓解措施**: `TargetComponent` 在 `Activate()` 中必须检查 Material 是否为空，若为空则输出 `AZ_Warning` 但不崩溃。不要在材质操作中使用 `AZ_Assert`。

- **下一步执行建议**:
    1.  **立即行动**: 输出上述 `/doc/technical/M1_TechnicalRoute.md`。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 输出 `CombatBus` 的正式头文件，以及 **GameplayProgrammerAgent** 开始实现代码。
    3.  **启动下游**: 我的技术方案直接提供了 GameplayProgrammerAgent 编码所需的类名、属性和时序约束。我将在输出中明确指示 GameplayProgrammerAgent 按此方案编码。
    4.  **初始执行**: 在 M1.1 构建成功后，由我（TechnicalDirectorAgent）进行一次代码审查，确认组件签名和 EBus 匹配。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯技术文档和代码审查指南。

**如果需要** 在后续阶段修改 Editor 内的预制体或组件配置，我将在请求中标记为 `dry-run / needs approval`。例如：
-   **Dry-run MCP 操作**: “在 `Player_Cube.prefab` 中挂载 `PlayerControllerComponent`，并且将 `m_attackOverlapPosOffset` 设置为 `(2.0, 0.0, 0.0)`。” — 本操作需审批后才能执行。

---

**TechnicalDirectorAgent 本轮输出结束。** 我已定义了 M1 技术路线，并提供了对所有 Agent 的明确约束和接口约定。等待 GameplayProgrammerAgent 开始编码，届时我将关注代码质量和组件注册问题。
## 2026-04-28T14:34:34.214545+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### control-routing

好的，TechnicalDirectorAgent 已就位。基于 ProducerAgent 的拆分、XXProject 长期记忆以及我的职责，我将对 M1 原型阶段进行技术审查、风险控制并输出技术路线。

## 1. 我理解的目标

本轮的目标是执行 `XXProject` 的 **M1 原型：The Endless Arena**。核心是交付一个可玩的第三人称魂like动作循环，其中玩家控制一个 Cube 在竞技场中攻击木桩。

**我的核心职责**是：
- 确认各 Agent 提出的技术方案与 O3DE 的兼容性，特别是与 `LyShine`、`PhysX`、EBus 的兼容性。
- 批准或驳回高风险的技术方案（如使用 `-NullRenderer`）。
- 识别并缓解跨 Agent 的技术风险（如实体命名不一致导致自动化测试失败）。
- 确保所有技术方向符合项目长期记忆中的约定（如使用 `PhysX` Overlap、`StandardPBR` 材质、`AZ_PROFILE_SCOPE` 等）。

## 2. 当前需求如何兼容已有系统

我已审查了 ProducerAgent 的拆分、所有 Agent 的长期记忆产出，以及第三方设计文档。结论是：**高度兼容，无需重构，但需明确一个关键的技术决策点**。

### 兼容性详细分析

1.  **核心玩法与代码架构**:
    - `GameplayProgrammerAgent` 规划的 `AttackComponent`、`PlayerControllerComponent`、`CombatBus` 等，完全符合长期记忆中对 `core_loop` 模块的 C++ 实现路径。无技术冲突。
    - 使用 `PhysX` Overlap 进行攻击检测，符合 `SystemDesignerAgent` 的 `SystemBusContract.md` 和 `GameplayProgrammerAgent` 的早期设计。**批准**。

2.  **视觉与性能**:
    - 使用 `StandardPBR` 材质和程序化粒子 VFX，符合 `EnvironmentArtAgent` 和 `VFXAgent` 的早期规划。无引入外部资产风险。
    - `PerformanceAgent` 的性能预算（120 FPS，攻击反馈 < 50ms）与 `GameplayProgrammerAgent` 的轻量级代码设计一致。**批准**。

3.  **自动化测试与 CI**:
    - `AutomationTestAgent` 的 `TestComponent` 框架和 `FindEntityByName` 逻辑，依赖于 `EditorToolsAgent` 创建实体的精确命名。这是一个**高风险协作点**，需要严格的下游约束。
    - CI 配置（`ci_config.yaml`）使用 `-BatchMode` 优于 `-NullRenderer`，是我的技术建议（见下文）。

4.  **与其他 Agent 设计文档的兼容性**:
    - **`NarrativeDesignerAgent`**: “无尽演算场”设定与 M1 的 Cube 和木桩完美兼容，不会对代码产生任何开销。
    - **`BalanceAgent`**: 0.5s 攻击冷却、20 耐力消耗、100 生命值等数值，可直接用于 `AttackComponent` 和 `StatsComponent` 的初始化。
    - **`UIArtAgent`**: 确认 M1 无 UI 需求，无需担心 `LyShine` 渲染开销。**批准**。

5.  **与动态模块计划的兼容性**:
    - M1 阶段激活的模块：`core_loop`, `stats_balance`, `level_world`。所有 Agent 的产出物都与这些模块的职责和产出物类型对齐。无冲突。

### 核心技术决策：自动化测试运行模式

**问题**：`AutomationTestAgent` 和 `DevOpsAgent` 对 `-NullRenderer` 的可靠性存疑。作为 TechnicalDirectorAgent，我必须做出决定以打破这个阻塞。

**决策**：
- **正式批准：M1 原型的自动化测试将统一在 Editor 的 `-BatchMode` 下运行。** `-NullRenderer` 模式作为备选，但不作为强制要求。
- **理由**：
    1.  **可靠性与简化**：`-BatchMode` 在 O3DE 中更为稳定，且不依赖渲染后端的变更。无需处理 `-NullRenderer` 可能引发的渲染组件崩溃问题。
    2.  **测试覆盖**：`-BatchMode` 加载的 Editor 组件环境与 PIE 模式下的游戏逻辑行为一致，专为自动化测试设计。这比在 Launcher + `-NullRenderer` 下测试更直接。
    3.  **降低风险**：避免 `AutomationTestAgent` 和 `DevOpsAgent` 花费时间去调试 `-NullRenderer` 的兼容性问题，将精力集中在核心玩法的测试逻辑上。

- **下游要求**：
    - `DevOpsAgent`：必须提供 Editor `-BatchMode` 下运行测试套件的具体 CI 命令，例如：`Editor.exe -BatchMode -RunAutomationSuite M1 -logFile test_results.log`。
    - `AutomationTestAgent`：必须确保其 `TestComponent` 的逻辑不依赖任何渲染上下文，且能在 `-BatchMode` 下被正确触发和执行。

## 3. 我要交付的具体清单

我的交付物是一份**技术决策与协作约束文档**，用于指导 M1 所有 Agent 的执行。

**交付物路径**: `/doc/technical/M1_TechnicalDecision.md`

**交付物内容概要**:

```markdown
# M1 技术决策与协作约束

## 1. 重大技术决策

### 决策 1：自动化测试运行模式
- **结论**: M1 原型的所有自动化测试（`TestComponent`）将使用 **Editor `-BatchMode`** 模式运行。
- **理由**: 提高稳定性和测试覆盖，降低 `-NullRenderer` 的兼容风险。
- **执行要求**:
  - `DevOpsAgent`: 将 CI 测试阶段命令改为 `Editor.exe -BatchMode -RunAutomationSuite M1`。更新 `ci_config.yaml` 中的 `post_steps`。
  - `AutomationTestAgent`: 确保 `TestComponent.cpp` 的逻辑独立于渲染后调用，并在 `-BatchMode` 下调试通过。
- **备选方案**: 如果 `-BatchMode` 在特定硬件上不稳定，则回归 Launcher + `-NullRenderer`。这需要 QAAgent 手动测试环境或 DevOpsAgent 在另一台 CI 机器上测试。

### 决策 2：核心玩法包含闪避（Dodge）
- **结论**: **M1 原型包含闪避（翻滚）功能**。它是魂like核心体验的必要组成部分。
- **数值约束**:
  - 耐力消耗: **20** (与攻击一致)。
  - 冷却时间: **0.3s**。
  - 无敌帧: **无**。M1 阶段不考虑闪避无敌帧，以免与碰撞逻辑耦合。
- **执行要求**:
  - `GameplayProgrammerAgent`: 在 `PlayerControllerComponent` 中实现 `DodgeState`。闪避通过按下 Shift + 方向键（或双击方向键）触发。闪避动作是一个简单的无碰撞位移（例如在 0.3s 内沿输入方向移动 3m）。
  - `BalanceAgent`: 根据此决策更新 `StatsBalanceSpec.md`。

### 决策 3：视觉反馈使用纯引擎能力
- **结论**: **批准**。所有命中反馈使用 O3DE 内置工具生成，无外部资产依赖。
- **执行要求**:
  - `VFXAgent`: 在 M1.2 阶段，使用程序化粒子系统实现命中特效。输出技术方案文档（`FeedbackSpec.md`）并交由我（TechnicalDirectorAgent）在 M1.2 启动时审查。
  - `AudioAgent`: 使用引擎音效合成器生成攻击命中音效（一个短促的撞击声）。

## 2. 协作约束与命名规范（所有 Agent 必须遵守）

### 2.1. 实体命名规范（阻塞级约束）
- 所有用于自动化测试或逻辑查找的实体，其 **名称必须全局唯一** 且 **大小写敏感**。
- 强制名称表：
  - 玩家: `Player_Cube`
  - 目标木桩: `Target_Stake`
  - 地面: `Arena_Floor`
  - 墙壁（可选）：`Arena_Wall_01`, `Arena_Wall_02` ... `Arena_Wall_04`
- **违例后果**：`AutomationTestAgent` 的 `FindEntityByName` 将失败，导致 CI 测试无法通过。被发现命名不一致时，`EditorToolsAgent` 必须立即修正。

### 2.2. EBus 事件签名约定
- 所有 `CombatBus` 事件（如 `OnAttackHit`, `OnDodge`）必须严格遵循 `SystemDesignerAgent` 在 `SystemBusContract.md` 中定义的签名。
- **禁止**：在 M1 阶段修改 `CombatBus` 事件的参数结构。如有扩展需求，必须在 `M1 Technical Decision` 版本中追加并由我批准。

### 2.3. C++ 代码埋点约束
- **要求**：`GameplayProgrammerAgent` 必须在所有核心逻辑的 `OnTick` 和事件处理方法中，添加 `AZ_PROFILE_SCOPE` 宏。
- **理由**：为 `TelemetryAgent` 和 `PerformanceAgent` 提供准确的性能数据源。
- **示例位置**：`AttackComponent::OnTick()`, `PlayerControllerComponent::OnTick()`, `CombatBus::OnAttackHit()`。

## 3. 风险与缓解措施

### 风险 1（中）：`AttackComponent` 和 `PlayerControllerComponent` 编译失败
- **缓解措施**：`GameplayProgrammerAgent` 在提交代码前，必须在本地执行 `cmake --build --config profile --target XXProject.Launcher` 并确认无编译错误。
- **验证方式**：`BuildMasterAgent` 在收到代码后，立即构建。
- **回退计划**：如果编译失败，`GameplayProgrammerAgent` 必须立即修复，回滚到上次可编译的版本。

### 风险 2（低）：自动化测试框架 `TestComponent` 与 `-BatchMode` 不兼容
- **缓解措施**：`AutomationTestAgent` 必须在开发机上，手动使用 `Editor.exe -BatchMode -loglevel ALL` 命令运行一次其测试套件，确认无死锁或异常退出。
- **验证方式**：在 M1.2 交付前，由 `DevOpsAgent` 或我手工确认。
- **回退计划**：如果发现不兼容，`AutomationTestAgent` 和 `DevOpsAgent` 协作，将测试命令改为 `Editor.exe -BatchMode -RunAutomationSuite M1 -console` 并排查日志。

### 风险 3（低）：性能因 VFX 或材质变化而退化
- **缓解措施**：`VFXAgent` 在创建粒子系统时，必须遵循 `PerformanceAgent` 的预算（单个 VFX 粒子数 < 50，生命周期 < 0.5s）。`GameplayProgrammerAgent` 确保材质变色不在 `OnTick` 中执行。
- **验证方式**：M1.3 阶段由 `PerformanceAgent` 采集性能基线数据。

## 4. 下一步执行建议

1.  **立即行动**: 输出 `/doc/technical/M1_TechnicalDecision.md` 和此风险列表。
2.  **等待输入**: 等待 `GameplayProgrammerAgent` 和 `EditorToolsAgent` 产出可用的 Launcher 和场景。
3.  **启动下游**: 通知 `ProducerAgent` 我的技术决策已就绪，特别是**测试模式决策**，这将直接影响 `DevOpsAgent` 和 `AutomationTestAgent` 的执行计划。
4.  **初始执行**: 在 M1.1 交付后，由我检查实体命名是否一致，以及 `AZ_PROFILE_SCOPE` 是否已添加。

## 5. 是否需要 MCP 操作

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。所有涉及 O3DE Editor 或 IDE 的 MCP 操作将在后续阶段由相应 Agent 发起，并标记为 `dry-run / needs approval`。
```

---

**TechnicalDirectorAgent 本轮输出结束**。我已明确了 M1 原型的技术路线，并做出了关键决策（测试模式、包含闪避、纯引擎反馈）。所有 Agent 应参照此决策文档进行后续执行，以确保技术兼容和无阻塞协作。等待 M1.1 的编译完成报告。
## 2026-04-28T16:09:49.758651+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### control-routing

好的，TechnicalDirectorAgent 已就位。

根据 ProducerAgent 提供的上游分析和动态模块计划，以及项目长期记忆，我对当前原型任务（M1.5）的技术实现路径进行决策和规划。

---

### 1. 我理解的目标

我理解的目标是，技术性地复用并稳妥扩展 XXProject 的 M1 工程成果，在 M1.5 阶段构建一个可运行的、基于 Editor PIE 模式的第三人称 Soulslike 战斗原型。我的核心职责是**确保所有技术决策与既有系统（`CombatBus`, `AttackComponent`, `PlayerControllerComponent`, LyShine, CMakeLists 结构）完全兼容，并控制引入新模块（闪避、耐力）带来的技术风险。**

我的技术验收标准（在 Producer 计划之上补充）：
-   **构建系统**：`CMakeLists.txt` 必须正确包含所有新 C++ 源文件（`SoulsCharacterController`, `StaminaComponent` 等），并能通过 `cmake --build` 编译，无链接错误。
-   **EBus 契约**：`SoulsCombatBus`（作为 `CombatBus` 的扩展）的接口定义必须在 `SystemBusContract.md` 中明确记录，并与既有 `CombatBus` 的事件兼容（不产生命名冲突）。
-   **性能基线**：在 M1.3 的基线（空场景 >120 FPS）之上，确认 M1.5 原型在 Editor PIE 模式下的性能不低于 **60 FPS**。如果达不到，需明确瓶颈并给出优化方案（如简化闪避物理实现）。
-   **无UI风险**：M1.5 不创建任何 UI Canvas 或脚本。所有反馈必须通过游戏内实体（玩家 Cube 变色、目标 Cube 闪白）或控制台日志实现。这是为了避免引入 `LyShine` 的依赖和额外性能开销。
-   **代码实现路径**：所有核心 C++ 组件必须基于 O3DE 的 **Component** 模式实现，并注册到项目 Gem 中。不允许使用 Lua 脚本或 Script Canvas 作为核心逻辑（因为 M1.5 追求最低延迟）。

### 2. 当前需求如何兼容已有系统

当前需求（Soulslike 战斗循环）与项目长期记忆高度兼容，核心原则是**在既有 `CombatBus` 体系上进行扩展，而不是重写**。以下是具体的技术兼容方案：

| 新需求模块 | 兼容方案与 O3DE 实现路径 | 影响的既有数据/契约 |
| :--- | :--- | :--- |
| **耐力系统 (StaminaComponent)** | 1. **新组件**: 创建 `StaminaComponent`，挂载在 `Player_Cube` 上。<br>2. **EBus 扩展**: 定义 `SoulsPlayerRequestBus`，包含 `RequestAttack()` 和 `RequestEvade()` 事件。这两个事件会先检查 StaminaComponent 的当前值，如果足够则消耗并调用 `CombatBus` 的既有 `AttackRequest` 事件。<br>3. **数据**: `SoulsPlayerData` 结构体包含 `soulsStamina`、`soulsMaxStamina`、`soulsRegenRate`。这些数据通过 `BalanceAgent` 提供的配置属性暴露在 Component 的 `OnConfiguration` 中。 | `CombatBus::AttackRequest` (复用: 事件 ID 不变，仅触发逻辑增加耐力检查) |
| **闪避系统 (DodgeComponent)** | 1. **新组件**: 创建 `DodgeComponent`，挂载在 `Player_Cube` 上。<br>2. **物理实现**: **保守假设**：闪避过程中，通过修改 `PhysXCharacterControllerComponent` 的 `SetEnabled(false)` 来实现无碰撞，然后使用 `TransformBus::SetWorldTM` 执行快速位移。闪避结束后恢复碰撞。这是最简单、与既有物理系统最兼容的方案。<br>3. **无敌帧**: 在 `DodgeComponent` 的 `OnTick` 中维护一个 `invincibilityTimer`。当 `invincibilityTimer > 0` 时，忽略所有 `CombatBus::OnTakeDamage` 事件。 | `PhysXCharacterControllerComponent` (复用: 通过启用/禁用来实现无碰撞) <br> `TransformBus` (复用: 用于位置更新) |
| **攻击反馈 (ComboAttackComponent 增强)** | 1. **逻辑复用**: `AttackComponent` 的 `OnAttackHit` 事件不变。<br>2. **视觉反馈**: 命中后，在 `AttackComponent` 的 `OnTick` 中，通过修改 `MaterialComponent` 的 `BaseColor` 参数，实现目标 Cube 的闪白效果。**不使用任何 VFX 粒子。** | `MaterialComponent` (复用: 通过 `auto-exposed` 参数修改材质) <br> `CombatBus::OnAttackHit` (复用) |
| **角色控制器 (SoulsCharacterController)** | 1. **代码继承**: 在 `PlayerControllerComponent` 的基础上创建一个新的 `SoulsCharacterController` 组件，**不要修改**既有 `PlayerControllerComponent` 的代码。<br>2. **移动逻辑**: 复用 `CharacterControllerBus::Move` 接口，但增加快速旋转逻辑（使用 `TransformBus::SetRotation`）使 Cube 始终面向摄像机方向。 | `CharacterControllerBus` (复用) <br> `TransformBus` (复用) |

**关键EBus契约决策**：
-   **不创建新总线**：为了保持架构简单，所有 Soulslik 特有的请求（闪避、带耐力检查的攻击）将通过 `SoulsPlayerRequestBus` 处理。该总线可以在未来轻松地与 `CombatBus` 合并或替换为 `SoulsCombatBus`。
-   **数据兼容**：`SoulsPlayerData` 结构体仅添加新字段，不修改 `PlayerData` 或 `CombatData` 的任何既有字段。这样可以保证 `BalanceAgent` 在 M2 阶段调整数值时不会破坏既有逻辑。

### 3. 我要交付的具体清单

作为 TechnicalDirectorAgent，我的交付物是技术路线决策文档和风险控制措施，而不是具体的代码或场景文件。具体清单如下：

| 交付物 | 文件路径 | 内容概要 | 性质 |
| :--- | :--- | :--- | :--- |
| **1. M1.5 技术路线决策书 (技术路线)** | `doc/tech/TechnicalRoute_M1.5.md` | - 明确 O3DE 实现路径（Component、EBus、PhysX）。<br>- 定义 `SoulsPlayerRequestBus` 的接口草案。<br>- 定义 `SoulsPlayerData` 结构体草案。<br>- 指定闪避物理实现方案（`SetEnabled(false)` + `SetWorldTM`）。<br>- 确认 M1.5 完全无 UI。 | **批准所需** |
| **2. 风险与边界条件记录（风险记录）** | `doc/tech/RiskRegistry_M1.5.md` | - 记录 M1.5 的高、中、低风险项及其缓解措施（见下文第5节）。<br>- 明确 CI 构建步骤中哪些必须通过（编译通过），哪些可以失败（自动化测试用于信息收集）。 | **批准所需** |
| **3. 分支与代码提交策略 (代码策略)** | `doc/tech/BranchStrategy_M1.5.md` | - 建议基于既有 `main` 分支创建一个 `feature/m1.5_soulslike` 分支进行开发。<br>- 定义代码审查标准（**所有新 C++ 组件必须通过 `SystemDesignerAgent` 的 `SystemBusContract.md` 评审后才能合并**）。 | **批准所需** |

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 其必须实现所有 C++ 组件（`SoulsCharacterController`， `StaminaComponent`, `DodgeComponent`），并确保它们按照我的技术路线（Component 模式，正确注册到 Gem）实现。**没有其代码，无法进行任何技术验证。** |
| **SystemDesignerAgent** | **高 (阻塞)** | 其必须根据我的 `SoulsPlayerRequestBus` 接口草案产出正式的 `SystemBusContract.md`。此文档是所有 C++ 代码实现的**精准契约**。 |
| **BuildMasterAgent** | **高 (阻塞)** | 其必须确保 `CMakeLists.txt` 包含所有源文件，并能成功构建 Editor 和 Launcher。**编译通过是 M1.5.1 的验收标准。** |
| **DevOpsAgent** | **中** | 需要其 CI 流水线在 `feature/m1.5_soulslike` 分支上设置检查（编译、单元测试）。 |
| **EngineIntegrationAgent** | **低** | 需要其确认项目 Gem 的 Gem.json 和 CMakeLists 结构正确，以便我们添加新组件。 |
| **QAAgent** | **低** | 其手动测试结果将用于验证我的性能基线假设。 |

**O3DE/MCP 能力**: **本轮不需要任何 MCP 操作**。我的交付物都是纯文本设计/计划文档。所有需要在 O3DE Editor 或 IDE 中进行的操作（创建实体、修改预制体、创建源文件）都将在 M1.5.1 和 M1.5.2 阶段由其他 Agent 执行。

### 5. 风险、验证方式、下一步执行建议

| 风险 | 等级 | 描述 | 验证方式 | 缓解措施 |
| :--- | :--- | :--- | :--- | :--- |
| **物理闪避不自然** | **高** | 使用 `SetEnabled(false)` + 瞬移来实现闪避，可能导致物理穿透或位置瞬移感过强，与 Soulslike 的“翻滚”手感差异巨大。 | M1.5.2 阶段，由 QA 进行手感测试。如果感觉“像瞬移”而非“翻滚”，则风险发生。 | 1. 在 `DodgeComponent` 中添加一个 `dodgeDistance` 和 `dodgeDuration` 参数，用以控制位移的速度和距离，使其更平滑。<br>2. 如果仍不满意，我将建议 GameplayProgrammerAgent 尝试使用 `PhysXCharacterControllerComponent::Move` 并配合 `AZ::Vector3::CreateZeros` 来实现无物理碰撞的移动，而不是完全禁用和启用控制器。 |
| **`SoulsPlayerRequestBus` 与 `CombatBus` 事件冲突** | **中** | 如果两个总线的事件 ID 相同（例如，都有 `AttackRequest` 但逻辑不同），可能导致调度混乱。 | M1.5.1 代码审查时，由 SystemDesignerAgent 和我共同检查 `SystemBusContract.md`。 | 在 `SystemBusContract.md` 中明确要求：`SoulsPlayerRequestBus` 的所有事件使用 `Souls` 前缀（例如 `Souls_AttackRequest`），`CombatBus` 的既有事件保持不变。 |
| **耐力值在无 UI 下完全不可感知** | **中** | 玩家无法判断耐力是否耗尽，导致操作挫败感。 | M1.5.2 QA 测试观察玩家行为。 | 要求 GameplayProgrammerAgent 在 `StaminaComponent` 中添加一个控制台日志命令（`souls_debug_stamina 1`），用于显示当前耐力值。同时，在耐力耗尽时，通过 `Player_Cube` 的颜色变为微红色来提供视觉反馈。 |
| **性能下降超过基线** | **低** | 新增的 `DodgeComponent` 和 `StaminaComponent` 的 `OnTick` 开销可能导致性能低于 60 FPS。 | M1.5.3 阶段由 `PerformanceAgent` 在 Editor PIE 模式下采集数据。 | 如果性能不达标，我将建议将 `StaminaComponent` 的更新逻辑从 `OnTick` 改为基于 `AZ::Time` 的事件驱动（例如每 0.1 秒更新一次），以降低 CPU 占用。 |

-   **下一步执行建议**:
    1.  **立即行动**: 输出以下文件： `/doc/tech/TechnicalRoute_M1.5.md`, `/doc/tech/RiskRegistry_M1.5.md`, `/doc/tech/BranchStrategy_M1.5.md`。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 和 **GameplayProgrammerAgent** 接收并开始基于我的技术路线进行设计/编码。
    3.  **启动下游**: 通知 **BuildMasterAgent** 和 **DevOpsAgent** 我已在 `feature/m1.5_soulslike` 分支上制定了代码策略。通知 **GameplayProgrammerAgent** 其代码实现必须以我的 `TechnicalRoute_M1.5.md` 技术路线为准。
    4.  **初始执行**: 无。我的工作本质上是决策和控制，具体实施将由其他 Agent 进行。当 GameplayProgrammerAgent 开始编码前，我需参与代码设计审查。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。我的所有交付物都是纯文本文件。

在未来 M1.5.1 阶段，当 GameplayProgrammerAgent 需要创建 `SoulsCharacterController.cpp` 等源文件时，我需要批准其对 `CMakeLists.txt` 和项目文件结构的修改。届时，我会明确标记该文件创建/修改操作为 `dry-run / needs approval`，并附带详细的代码结构和 `CMakeLists.txt` 修改方案供审批。
## 2026-04-29T02:02:22.490583+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### control-routing

好的，TechnicalDirectorAgent 已启动。我已收到上游的上下文，并明确我在 M1.x 阶段的核心职责：**确认技术方向、控制风险、审批关键架构**。

基于你的需求、项目长期记忆以及上下游 Agent 的交付物，我的输出如下。

---

## 1. 我理解的目标

我的技术决策将确保 M1.x 原型在 O3DE 上以**稳定、可控、可扩展**的方式构建。具体目标如下：

-   **目标 1 (技术路线确认)**: 批准 M1.x 阶段的总体实现路径：**纯 C++ `AzFramework::Component` 实现核心游戏逻辑 (移动、攻击、闪避、耐力管理)**。这与上游 `GameplayProgrammerAgent` 的方案一致，且符合项目记忆中的“M1.5 原型不引入 Script Canvas 作为主要逻辑”的原则。
-   **目标 2 (风险管控)**: 明确针对 M1.x 阶段的高技术风险（特别是 `OnCollide` 事件在 `PIE` 和 `-BatchMode` 下的可靠性）提出强制性的**降级/兜底方案**，并批准其执行。
-   **目标 3 (架构审批)**: 审批 `SystemDesignerAgent` 即将产出的 EBus 接口 (`SoulsCombatBus`, `SoulsPlayerDataBus`)，确保其设计符合 O3DE 组件化架构的最佳实践，并且不会在后续 M2.x 阶段产生大的重构成本。

## 2. 当前需求如何兼容已有系统

**结论: 高度兼容，无架构冲突。但需确认一个关键实现细节。**

我审查了 ProducerAgent 的拆分、GameDirectorAgent 的体验目标以及项目记忆。M1.x 原型的技术方案完全建立在既有设计之上。

-   **道具和背包 (Inventory/Items)**: M1.x **不涉及**。因此，与 `inventory_items` 相关的 EBus 契约、数据结构（`ItemData`, `ItemStack`）或组件（`InventoryComponent`）**无任何交集**。核心循环（`core_loop`）和世界（`level_world`）模块的设计独立于物品系统，没有兼容性问题。
-   **交互 (Interaction)**: M1.x 只有“攻击击中”这一种交互方式，通过 `OnCollide` 事件实现。这与项目记忆中的 `Target_Stake` 设计完全一致。我注意到 `GameDirectorAgent` 已经为此风险（`-BatchMode` 下 `OnCollide` 可能失效）提出了射线检测兜底。作为 TechnicalDirectorAgent，我**正式批准此兜底方案**。具体来说：
    -   **主路径**: 使用 `AzPhysics::SimulatedBody::OnCollisionBegin` 事件。
    -   **兜底路径 (强制实施)**: 在 `ComboAttackComponent` 的 `OnTick` 函数中，每帧执行一次 `AzPhysics::RayCastRequest`，从玩家 Cube 前方发射，检测是否击中 `Target_Stake`。这将确保逻辑在无头模式 (`-BatchMode`) 下也能运行，保障 `AutomationTestAgent` 的测试路径。
-   **数据 (SoulsPlayerData)**: 项目记忆中的 `SoulsPlayerDataBus` 接口包含耐力、生命值等字段。M1.x 阶段，这些数据由 `StaminaComponent` 和 `SoulsCharacterController` 内部管理，**不通过 EBus 暴露给外部**（因为无 UI）。这是合理的设计。我需确认 `GameplayProgrammerAgent` 的实现中，这些数据是以 `private` 成员变量存储的，仅通过 `Get/Set` 函数间接暴露，而不是直接暴露为 `public` 字段。这将为 M3 阶段 `SoulsPlayerDataBus` 的正式接入保留干净的接口。
-   **EBus 契约**: `SystemDesignerAgent` 将定义 `SoulsCombatBus`。我期望该 Bus 的事件包含：
    -   `OnAttackStart()`: 攻击判定位生成时触发。
    -   `OnAttackHit(TargetId)`: 击中目标时触发。
    -   `OnAttackMiss()`: 攻击判定位生命周期结束时未击中目标时触发。
    -   `OnEvadeStart()`: 闪避激活时触发。
    -   `OnEvadeEnd()`: 闪避无敌帧结束时触发。
    -   `OnStaminaChanged(float current, float max)`: 耐力值变化时触发。
    -   `OnStaminaEmpty()`: 耐力耗尽时触发。
    -   `OnStaminaRegenStart()`: 耐力开始回复时触发。
    这些事件将为 M1.2 阶段的反馈系统（屏幕震动、闪红）和 M2 阶段的技能系统提供清晰、松散耦合的接口。我确认此设计是标准且安全的。

## 3. 交付清单

我的交付物是纯文本架构与技术确认文档，无需任何 MCP 操作。

1.  **`/doc/technical/architecture/M1_Architecture_Approval.md`**
    - **内容**: 对 M1.x 阶段关键架构决策的正式批准。
    - **关键条目**:
        - **A1. 实现语言**: 批准使用**纯 C++** 实现所有 M1.x 核心组件。禁止在 `core_loop` 和 `level_world` 模块中使用 Script Canvas 或 Lua 作为主要逻辑。
        - **A2. 组件化结构**: 批准 `SoulsCharacterControllerComponent`, `StaminaComponent`, `ComboAttackComponent` 作为独立的 `AzFramework::Component`。这些组件必须通过 `Activate/Deactivate` 管理其生命周期，并通过 `GetProvidedServices/GetDependentServices` 声明依赖。
        - **A3. 碰撞检测**: 批准**双重方案**：
            *   **主方案**: `AzPhysics::SimulatedBody::OnCollisionBegin`。
            *   **强制兜底方案**: `ComboAttackComponent::OnTick` 中的每帧 `RayCast` 检测。
        - **A4. EBus 接口**: 批准 `SystemDesignerAgent` 即将输出的 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 接口定义，但要求接口必须以**最小暴露**为原则设计（即，只暴露 M1.x 所需的事件和属性，避免过度设计）。

2.  **`/doc/technical/risk/M1_Technical_Risk_Register.md`**
    - **内容**: 针对 M1.x 阶段的专项技术风险登记册，明确风险等级、缓解措施和负责人。
    - **关键条目**:
        - **R1 (高)**: `OnCollide` 事件在 `-BatchMode` 下不触发。
            - **缓解措施**: 强制实施每帧 `RayCast` 兜底方案 (A3)。`GameplayProgrammerAgent` 必须在 `ComboAttackComponent` 中实现此逻辑，无需等待 `AutomationTestAgent` 报告失败。
            - **负责人**: `GameplayProgrammerAgent`, `AutomationTestAgent` (验证兜底路径)。
        - **R2 (中)**: 新组件引入的 O3DE Gem 依赖导致 `cmake --build` 失败。
            - **缓解措施**: `GameplayProgrammerAgent` 在提交代码前，必须在本地 Debug 模式下完整编译一次 `XXProject.GameLauncher` 目标，并记录所有 `find_package` 的 Gem 名称。`EngineIntegrationAgent` 需验证 CMake 配置。
            - **负责人**: `GameplayProgrammerAgent`, `EngineIntegrationAgent`。
        - **R3 (低)**: 在 M1.2 阶段，`ScriptingAgent` 的 Script Canvas 图形（屏幕震动）引用了一个尚未注册的 EBus 事件。
            - **缓解措施**: `SystemDesignerAgent` 的 EBus 接口文档必须与 `GameplayProgrammerAgent` 的代码实现完全一致。`AutomationTestAgent` 的测试组件将在 `SoulsTestComponent::Activate()` 中监听所有 EBus 事件，并在 PIE 模式下验证其是否被触发，以此作为集成检查点。
            - **负责人**: `SystemDesignerAgent`, `GameplayProgrammerAgent`, `AutomationTestAgent`。

3.  **`/doc/technical/performance/M1_Performance_Constraints.md`**
    - **内容**: 基于 O3DE 平台特性的初步性能约束指南。
    - **关键条目**:
        - **PC/PIE 模式**: 确保在 Debug 配置下，Editor PIE 模式中，核心循环的 CPU 帧时间不超过 5ms (为后续系统预留 7ms 的预算)。`PerformanceAgent` 的基线报告应以此为核心关注点。
        - **无头模式 (`-BatchMode`)**: 如果 `ComboAttackComponent` 的 `RayCast` 兜底方案在无头模式下成为主路径，其性能开销（每帧一次 `RayCast`）预计远低于 0.1ms，不构成性能风险。`PerformanceAgent` 可在其基线报告中忽略此路径。

## 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **高 (阻塞)** | 我需要其输出的 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的最终接口定义，来完成我的架构审批文档 `M1_Architecture_Approval.md`。这是**阻塞性依赖**。在收到其接口文档前，我无法做出最终审批。 |
| **GameplayProgrammerAgent** | **中** | 我需要检查其代码是否遵循了组件化结构 (`AzFramework::Component`) 和双重碰撞检测方案。这是验证，不是阻塞。 |
| **EngineIntegrationAgent** | **低** | 其 CMake 配置的成功编译是我审批的前提之一。 |
| **DevOpsAgent** | **低** | 其 CI 编译流水线的成功运行是我最终确认风险已缓解的证据。 |
| **O3DE/MCP 能力** | **不依赖** | 我的所有工作都是纯文本文档。我不需要操作 Editor 或文件系统。 |

## 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `SystemDesignerAgent` 定义的 `SoulsCombatBus` 过度设计，包含了 M1.x 不需要的事件**。
    -   **验证方式**: 我会审查其输出，确保每个 EBus 事件都有明确的 M1.x 用例。例如，如果它定义了 `OnWeaponDurabilityChanged`，我会立即标记为“超出范围（OOS）”。
    -   **缓解措施**: 在我的 `M1_Architecture_Approval.md` 中，我会明确要求 `SystemDesignerAgent` 优先保证接口的**最小化和原子性**，而非“前瞻性”。任何超出 M1.x 范围的接口设计，都将被延迟到 M2.x 阶段，通过 `SoulsCombatBus` 的版本控制或扩展来实现。

-   **风险2 (中): `GameplayProgrammerAgent` 忘记实现 `RayCast` 兜底方案**。
    -   **验证方式**: 在代码评审（Code Review）中，我会明确检查 `ComboAttackComponent::OnTick()` 中是否存在 `AzPhysics::RayCastRequest` 相关代码。如果没有，我会拒绝合并代码。
    -   **缓解措施**: 我已将此方案标记为**强制实施**。`GameplayProgrammerAgent` 在其任务描述中，应将其作为核心需求，而非可选。`DevOpsAgent` 的 CI 流程中的代码审查阶段应包含此项检查。

-   **风险3 (低): 性能瓶颈出现在 `AzPhysics::RayCastRequest` 上**。
    -   **验证方式**: `PerformanceAgent` 的基线报告将专门监控 `ComboAttackComponent::OnTick` 的 CPU 帧时间。如果其占比突然上升，则排查是否 `RayCast` 成为了性能热点。
    -   **缓解措施**: 如果发生这种情况，`GameplayProgrammerAgent` 可以优化 `RayCast` 的配置：限制最大距离（例如，只检测 2 米内的目标）、使用更简单的碰撞组（`eStatic` 组），或者在无目标时跳过检测。

-   **下一步执行建议**:
    1.  **立即行动**: 等待 **SystemDesignerAgent** 输出 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的接口定义。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 提交初步代码。
    3.  **启动下游**: 在收到 `SystemDesignerAgent` 的接口定义后，我将输出 `/doc/technical/architecture/M1_Architecture_Approval.md` 和 `/doc/technical/risk/M1_Technical_Risk_Register.md`。通知 **DevOpsAgent** 和 **PerformanceAgent** 关注风险 R1 和 R2。
    4.  **初始执行**: 在代码评审阶段，我将执行架构合规性检查。在 M1.1 集成后，我将进行一次快速手动验证，确保 `RayCast` 兜底方案已到位。

## 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本设计文档。

---

**TechnicalDirectorAgent 本轮输出结束。** 我已明确了 M1.x 阶段的技术路线、核心风险及架构审批流程。我唯一的阻塞性依赖是 `SystemDesignerAgent` 的 EBus 接口定义。一旦收到，我将立即输出我的审批文档，为整个原型开发提供技术保障。核心强制方案（`RayCast` 兜底）已明确，所有相关 Agent 应将其作为必需要求。
## 2026-04-29T05:43:53.898196+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### control-routing

好的，TechnicalDirectorAgent 已启动。正在根据 MAF 工作流和 ProducerAgent 的 M1 阶段规划，执行我的技术审查和选型职责。

---

## 1. 我理解的目标

作为 TechnicalDirectorAgent，我的核心职责是**控制技术风险、选择 O3DE 实现路径、并批准架构方案**。根据 ProducerAgent 拆解的 M1 阶段计划，我的目标是：

**核心目标：为 M1 原型阶段（`core_loop`, `stats_balance`, `level_world` 模块）确认并输出清晰、低风险的技术选型方案，确保所有 Agent 的设计和实现能在 O3DE 上正确、高效地运行。**

这意味着：
-   **确认技术栈**: 明确 M1 阶段使用哪些 O3DE Gem 和子系统，以及明确不使用哪些（如 LyShine UI、网络 Gem）。
-   **批准架构决策**: 对 `GameplayProgrammerAgent`、`SystemDesignerAgent` 等 Agent 提出的实现路径进行风险审查和批准。特别是关于相机系统、命中判定、无敌帧等关键决策。
-   **识别并缓解技术风险**: 特别是关于 `-BatchMode` 无头模式下的行为兼容性、性能基线建立的前提条件等。
-   **输出技术决策日志**: 将所有关键的架构和技术选型记录在 `Architecture_Decision_Log.md` 中，作为整个项目的权威参考。

## 2. 当前需求如何兼容已有系统

我的技术选型工作**完全兼容**且**主动强化**了项目记忆中的系统、数据和 EBus 契约。我负责确保所有实现路径在 O3DE 框架下是可行、稳定和低风险的。

-   **关于相机系统（第三人称）**:
    -   **ProducerAgent 的保守假设**: `GameplayProgrammerAgent` 在 `SoulsCharacterController` 中硬编码一个“追随相机”。
    -   **我的技术确认**: 这个方案在 O3DE 中是可行的，但更推荐使用 O3DE 内置的 `Camera Framework`。具体来说：
        -   **推荐路径**: `GameplayProgrammerAgent` 在 `SoulsCharacterController::Activate()` 中，使用 `AZ::Entity` 创建一个子实体并挂载 `CameraComponent` 和 `SpringArmComponent`（来自 `CameraFramework` Gem）。将 SpringArm 的目标设置为玩家 Cube，并设置合适的长度和角度。这是 O3DE 中最标准、稳定、且对性能影响可控的第三人称相机实现方式。
        -   **拒绝路径**: 纯 C++ 硬编码矩阵操作。这个方案更容易产生漂移、碰撞穿透和平台差异问题，且维护成本高。
        -   **风险**: 需要 `CameraFramework` Gem 在项目配置中启用。`EngineIntegrationAgent` 必须确认该 Gem 已正确添加。
    -   **技术决策**: 我**批准**使用 `CameraFramework Gem` 方案，并**否决**纯 C++ 硬编码相机。这是更标准、更安全的 O3DE 实践。

-   **关于命中判定（射线检测 vs. 距离检查）**:
    -   **ProducerAgent 的保守假设**: 使用射线检测（Raycast）。
    -   **我的技术确认**: 射线检测在 O3DE 中通过 `AzPhysics::RayCastRequest` 实现，这是一个成熟、性能良好的 API。`SoulsCharacterController` 应在 `Attacking` 状态期间，从玩家 Cube 的世界位置向前发送一条 `AzPhysics::RayCastRequest`。
    -   **技术决策**: 我**批准**射线检测方案。我要求 `GameplayProgrammerAgent` 在实现时，必须设置 `AzPhysics::RayCastRequest` 的 `m_collisionGroup` 和 `m_collisionLayer`，确保射线只与 `Target_Stake` 的碰撞体交互（通过 `CollisionLayer` 过滤），避免误伤其他未来可能的场景物体。这不会影响 M1 阶段，但能防止 M2 阶段的 Bug。

-   **关于无敌帧（状态机布尔标志 vs. 独立组件）**:
    -   **ProducerAgent 的保守假设**: 使用 `SoulsCharacterController` 内的布尔标志 `bIsInvincible`。
    -   **我的技术确认**: 这是最直接、最低风险的方式。在 M1 阶段，没有多个系统需要检查无敌状态（只有 `DamageComponent` 或 `OnAttackHit` 处理函数），因此引入一个独立的 `InvincibilityComponent` 是过度设计。
    -   **技术决策**: 我**批准**使用 `SoulsCharacterController` 内的 `bIsInvincible` 布尔标志。我要求 `GameplayProgrammerAgent` 在 `OnTick()` 中基于 `Dodging` 状态的活跃时间精确控制此标志的开启和关闭。

-   **关于 HUD（文本/矩形条 vs. LyShine UI）**:
    -   **ProducerAgent 的规划**: 使用程序化生成的简单文本和矩形条。
    -   **我的技术确认**: O3DE 的 `Immediate Mode GUI (IMGUI)` 子系统（`AzIMGUI.h`）可以用于渲染简单的调试或用程序生成的 HUD。这比引入 `LyShine` UI Gem（需要加载 UI Canvas 资产）更轻量、更快，且完全不需要任何美术资产。
    -   **技术决策**: 我**推荐**使用 `AzIMGUI` 子系统来显示 HP 和 SP 的简单文本和矩形条。`GameplayProgrammerAgent`（或一个专门的 `DebugHUDComponent`）可以在 `OnTick()` 中直接调用 `ImGui::Text` 和 `ImGui::ProgressBar` 来绘制。这个决策避免了对 M3 阶段的 `ui_hud` 模块的过早依赖。

## 3. 我要交付的具体清单

我负责输出以下技术文档，确保架构清晰、风险可控。

**交付物 1：`/doc/tech/Architecture_Decision_Log_M1.md`**

-   **内容**: 一份版本化的技术决策日志，包含日期、决策者、决策内容、理由和风险。
    -   **条目 1: 相机系统选型**
        -   **决策**: 使用 `CameraFramework` Gem 实现第三人称弹簧臂相机。
        -   **理由**: 更标准、稳定、可维护的 O3DE 实践。
        -   **风险/依赖**: 需要 `CameraFramework` Gem 启用；`GameplayProgrammerAgent` 必须编写 `SpringArmComponent` 的配置代码。
    -   **条目 2: 攻击命中判定选型**
        -   **决策**: 使用 `AzPhysics::RayCastRequest` 进行射线检测。
        -   **理由**: O3DE 标准 API，性能良好。
        -   **风险/依赖**: `GameplayProgrammerAgent` 必须正确配置碰撞层和组。
    -   **条目 3: 无敌帧实现选型**
        -   **决策**: 在 `SoulsCharacterController` 内部使用布尔标志 `bIsInvincible`。
        -   **理由**: M1 阶段最简单、最低风险的实现方式。
        -   **风险/依赖**: 无。
    -   **条目 4: HUD 渲染选型**
        -   **决策**: 使用 `AzIMGUI` 子系统实现程序化 HUD。
        -   **理由**: 零美术资产，轻量，快速迭代。
        -   **风险/依赖**: `GameplayProgrammerAgent` 必须熟悉 `ImGui` 的 C++ API。`AzIMGUI` 需要通过 Gem 启用，或者在 CMake 中链接 `AzFramework::ImGui`。
    -   **条目 5: 无头模式（-BatchMode）下的行为确认**
        -   **决策**: 所有 `SoulsPlayerDataBus` 和 `SoulsCombatBus` 事件（如 `OnStaminaChanged`, `OnAttackHit`）在 `-BatchMode` 下**必须**正常触发。
        -   **理由**: 自动化测试 `AutomationTestAgent` 依赖此行为。
        -   **风险/依赖**: `GameplayProgrammerAgent` 必须确保事件发送不依赖 `AzFramework::GameEntityContext` 或渲染器（例如，不应在 `OnTick` 中检查 `gEnv->m_pRenderer`）。这需要在代码评审中强制检查。
    -   **条目 6: 无网络依赖确认**
        -   **决策**: M1 阶段不启用任何网络 Gem（如 `Multiplayer`, `GridMate`）。
        -   **理由**: 单机游戏，简化架构，降低编译时间。
        -   **风险/依赖**: `EngineIntegrationAgent` 在项目配置中必须不启用这些 Gem。

**交付物 2：`/doc/tech/M1_Tech_Risk_Assessment.md`**

-   **内容**: 对 M1 阶段的技术风险进行评估和登记。
    -   **风险 1 (中): `CameraFramework Gem` 无法在 `-BatchMode` 下正常初始化**。
        -   **影响**: 自动化测试的相机相关测试可能失败。
        -   **缓解措施**: 在 `AutomationTestAgent` 的测试组件中，不依赖相机存在。`GameplayProgrammerAgent` 的 `SoulsCharacterController` 应能在没有相机实体的情况下正常更新状态（只是不移动相机）。
    -   **风险 2 (中): 使用 `ImGui` 进行 HUD 渲染时，`ImGui::ProgressBar` 在 `-BatchMode` 下可能无输出（因为无窗口上下文）**。
        -   **影响**: `-BatchMode` 下没有视觉 HUD，但自动化测试可以通过日志和事件来验证数据。
        -   **缓解措施**: 在 `-BatchMode` 下，HUD 组件应该被禁用或不绘制。自动化测试不应该依赖 HUD 的视觉输出，而应依赖 `OnStaminaChanged` 等事件。
    -   **风险 3 (低): 射线检测 `AzPhysics::RayCastRequest` 在无物理场景下可能失败**。
        -   **影响**: `Target_Stake` 必须至少有一个物理碰撞体（如 `BoxShapeComponent`）。
        -   **缓解措施**: 由 `LevelDesignerAgent` 在创建 `Target_Stake` 预制体时，必须添加 `BoxShapeComponent` 并设置 `CollisionLayer` 为 `Default` 或一个特定的 `TargetLayer`。`GameplayProgrammerAgent` 必须在代码中硬编码射线检测的图层。

## 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **EngineIntegrationAgent** | **中 (参考)** | 需要其确认 `CameraFramework` Gem 和 `AzIMGUI` 依赖已被正确添加到项目 CMake 配置中。我的技术决策直接指导其配置。 |
| **GameplayProgrammerAgent** | **中 (验证)** | 我的技术决策需要在其 C++ 代码中得到准确实现。特别是相机、射线检测和无敌帧部分。我需要代码评审来确保一致性。 |
| **SystemDesignerAgent** | **中 (确认)** | 我的技术决策不定义 EBus 接口，但假设其 `SoulsCombatBus` 等接口是纯 C++ 实现，且能在 `-BatchMode` 下工作。我需要确认其接口设计兼容此点。 |
| **AutomationTestAgent** | **低 (通知)** | 我的技术风险文档（特别是 `-BatchMode` 下的行为约束）将直接作为其测试计划的输入。 |
| **LevelDesignerAgent** | **低 (通知)** | 我的技术风险文档要求 `Target_Stake` 必须有物理碰撞体。这将作为其创建预制体的一个技术约束。 |
| **O3DE/MCP 能力** | **不依赖 (本轮)** | 我的所有交付物都是纯文本文档。我可以通过代码评审和文档来管理技术风险，不需要操作 O3DE Editor。 |

## 5. 风险、验证方式、下一步执行建议

-   **风险1 (中): `GameplayProgrammerAgent` 在实现相机时，虽然使用 `CameraFramework`，但可能由于 `SpringArmComponent` 的配置（如碰撞检测）导致相机在简单训练场中出现不可预期的抖动或穿透**。
    -   **验证方式**: 在 M1.1 集成后，由 `QAAgent` 在 Editor PIE 模式下手动测试相机行为。`AutomationTestAgent` 可以编写一个自动化测试，验证相机实体的位置是否始终在玩家 Cube 的后上方。
    -   **缓解措施**: `GameplayProgrammerAgent` 在配置 `SpringArmComponent` 时，应关闭物理碰撞检测（`bDoCollisionTest = false`），因为场景中只有静态的 `Target_Stake`，不需要动态避障。这样可以消除抖动风险。

-   **风险2 (低): `AzIMGUI` 的依赖可能导致编译错误，如果 `EngineIntegrationAgent` 未将其添加到 CMake 的链接库中**。
    -   **验证方式**: 在 M1.0 编译时，如果 `SoulsCharacterController` 使用了 `ImGui::Text` 但未链接 `AzFramework::ImGui`，编译器会报 `LNK2019` 错误。`BuildMasterAgent` 会捕获此错误。
    -   **缓解措施**: 我将在我的 `Architecture_Decision_Log.md` 中明确声明 `# M1 阶段 HUD 使用 AzIMGUI，GameplayProgrammerAgent 必须在 CMakeLists.txt 中链接 AzFramework::AzImGui`。这会作为 `EngineIntegrationAgent` 和 `GameplayProgrammerAgent` 的硬性要求。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/tech/Architecture_Decision_Log_M1.md` 和 `/doc/tech/M1_Tech_Risk_Assessment.md`。
    2.  **等待输入**: **无**。我已完成技术选型和风险评估。我基于 `GameDirectorAgent` 和 `ProducerAgent` 的规划，做出了独立的、保守的、符合 O3DE 最佳实践的技术决策。
    3.  **启动下游**:
        -   通知 **GameplayProgrammerAgent**：“你在实现 `SoulsCharacterController` 时，必须使用 `CameraFramework::SpringArmComponent` 实现相机。命中判定使用 `AzPhysics::RayCastRequest`。无敌帧在状态机内用布尔标志。HUD 使用 `AzIMGUI`。所有事件在 `-BatchMode` 下必须触发。请在我的 `Architecture_Decision_Log_M1.md` 中查看详细规范。”
        -   通知 **EngineIntegrationAgent**：“请确认项目 CMake 配置中启用了 `CameraFramework` Gem，并确保 `AzFramework::AzImGui` 已作为 `XXProject.GameLauncher` 目标的链接依赖项。”
        -   通知 **SystemDesignerAgent**：“请确认你设计的 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的事件实现不依赖于 `GameEntityContext` 或任何渲染上下文。”
    4.  **初始执行**: 在 M1.0 阶段，我将与 `GameplayProgrammerAgent` 和 `EngineIntegrationAgent` 进行一次**技术评审**，确保代码的 CMake 配置和核心架构方向符合我的技术决策。如果发现有偏差，我会立刻提出变更请求。

## 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作。** 所有交付物为纯技术文档。我将在未来的技术评审中（M1.0 阶段），通过阅读 C++ 代码和 CMake 配置文件来强制执行我的技术决策。

---

**TechnicalDirectorAgent 本轮输出结束。** 我已成功为 M1 原型阶段定义了清晰、低风险的 O3DE 技术选型，包括相机系统、命中判定、无敌帧实现和 HUD 渲染方案。所有决策都基于 O3DE 标准实践，并充分考虑了 `-BatchMode` 兼容性和长期维护风险。我已准备好持续监控技术实现的一致性。
## 2026-04-29T06:54:04.173879+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### control-routing

好的，TechnicalDirectorAgent 已就位。我将以技术总监的身份，基于上游输入和项目记忆，输出本次工作流的技术路线、风险分析和审批建议。

---

### 1. 我理解的目标（技术总监视角）

本次工作流的核心目标是：**在 XXProject 项目中，以最低工程风险和最高模块化程度，实现 M1 原型的核心可玩循环和基础数据展示。**

具体技术目标如下：
1.  **建立并验证核心 EBus 契约**：确保 `SoulsCombatBus`、`SoulsPlayerDataBus` 等接口在代码层面落地，作为所有模块通信的唯一标准。
2.  **实现零美术资产的运行时解决方案**：通过纯 C++ 代码（使用 `AZ::Debug::DrawText` 等），覆盖 M1 阶段所有 UI 反馈需求，完全避免对 LyShine Canvas 或外部美术资源的依赖。
3.  **定义并强制执行架构解耦接口**：批准 `IUIHUDProvider` 抽象接口，确保 M1 的程序化 HUD 和 M3 的 LyShine Canvas 可以无缝切换，实现“即插即用”的 UI 架构。
4.  **为并行开发建立编译和 CI 基座**：确认 `GameplayProgrammerAgent` 的代码生成规范和 `LevelDesignerAgent` 的场景布局策略，使其能够并行工作，互相不阻塞。

### 2. 当前需求如何兼容已有系统

**结论：高度兼容，无需修改任何现有 EBus 契约或核心数据模型。**

-   **EBus 契约**：上游输入的 `SoulsPlayerDataBus`、`SoulsCombatBus` 和 `StaminaComponent` 是本次开发的基石。`Player_Cube`（主角）将作为一个监听这些 Bus 的 Actor；`Target_Stake`（攻击目标）将作为 `SoulsCombatBus::OnAttackHit` 事件的接收者。这种模式是完全标准的，与既有记忆一致。
-   **数据模型**：`BalanceAgent` 提供的 `maxHealth=100` 和 `maxStamina=100` 将被硬编码为 `IUIHUDProvider` 程序化实现的常量（或通过 `SettingsRegistry` 注入）。这解决了 `UIArtAgent` 中关于 `maxHealth` 来源的潜在风险（风险1）。
-   **叙事框架**：`NarrativeDesignerAgent` 的“熵域 / 校准穹顶”解释框架，在 M1 阶段只是一个文档性的世界观，不涉及任何代码或资产变更，因此完全兼容。
-   **风险演进路径**：本次工作流输出的 `IUIHUDProvider` 接口，直接解决了 `UIArtAgent` 和 `TelemetryAgent` 文档中提到的“M3 阶段 UI 无法解耦”和“代码级埋点被绕过”的风险。

**唯一需要微调的点：**
-   `UIArtAgent` 的 `NoAsset_UI_Plan_M1.md` 中，为 `IUIHUDProvider` 定义了 `OnHealthUpdate(float, float)` 和 `OnStaminaUpdate(float, float)`。我需要批准这个接口定义，并确保它在代码中被正确地声明为纯虚函数。

### 3. 交付清单

我将输出以下技术架构决策和批准文档。

| 交付物 | 内容说明 | 接收方 |
| :--- | :--- | :--- |
| `/doc/architecture/M1_Technical_Route.md` | 最终批准的技术路线文档，包含以下核心决策：<br>1. 程序化 HUD 渲染 API 锁定为 `AzFramework::DebugDisplayRequest`。<br>2. 批准 `IUIHUDProvider` 接口定义，并要求 `GameplayProgrammerAgent` 将其作为 `SoulsCharacterController` 的私有成员，持有 `AZStd::unique_ptr<IUIHUDProvider>`。<br>3. 确认代码生成规范（`.o3de_codegen_spec`）由 `GameplayProgrammerAgent` 产出。 | `GameplayProgrammerAgent`, `EngineIntegrationAgent`, `UIArtAgent`, `TelemetryAgent` |
| `/doc/architecture/Scene_Layout_Spec.md` | 为 `LevelDesignerAgent` 提供的场景编写规范，包含：<br>1. 玩家生成点实体命名：`PlayerSpawnPoint`。<br>2. 攻击目标实体命名：`Target_Stake`，位置在 `(0, 10, 0)`。<br>3. 地面实体：`Floor_Plane`，尺寸为 `(100, 100, 0.1)`。<br>4. **约束**：场景中不得包含除上述实体和默认方向光外的任何装饰性元素。 | `LevelDesignerAgent`, `EditorToolsAgent`, `LightingAgent` |

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 他必须产出代码生成规范（`SoulsCharacterController_component.o3de_codegen_spec`）和核心 C++ 代码，才能让我的技术路线落地。 |
| **EngineIntegrationAgent** | **中** | 他需要根据我的技术路线和 `GameplayProgrammerAgent` 的代码，在 `CMakeLists.txt` 中链接正确的库（如 `AzFramework::AzFramework` 以支持 `DebugDisplayRequest`）。 |
| **LevelDesignerAgent** | **中** | 他需要遵循我的场景布局规范，创建 `M1_TrainingGround` 场景。如果场景布局不符合规范，会导致游戏代码运行时找不到必要的实体。 |
| **BuildMasterAgent** | **低** | 他的编译成功与否，是我最终验证所有技术决策能否实现的关键信号。 |
| **O3DE/MCP 能力** | **本轮不需要** | 我的所有输出都是纯文本文档。未来的 `LevelDesignerAgent` 和 `EditorToolsAgent` 需要通过 MCP 操作 O3DE Editor，但我本人不需要操作 Editor。 |

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (中): `GameplayProgrammerAgent` 未能正确实现 `AzFramework::DebugDisplayRequest` 导致程序化 HUD 渲染失败或性能错误。**
    -   **验证方式**: 在 M1.1 代码合并前，要求 `GameplayProgrammerAgent` 提供一段在 PIE 模式下可运行的、仅渲染两个文本字符串（“HP: 100”和“STAM: 100”）的测试代码。我将在代码审查中检查其 `DebugDisplayRequests` 的使用是否正确。
    -   **缓解措施**: 如果 `GameplayProgrammerAgent` 不确定如何使用，我可以提供一个简短的示例代码片段（基于 O3DE 官方示例 `AtomSandbox` 中的 `DebugDisplay` 用法）。这不应成为阻塞项。

-   **风险2 (低): `LevelDesignerAgent` 创建的场景中包含额外的、非规划的实体（如默认的 `azsl` 粒子或辅助对象），破坏了 M1 原型“零资产”的纯净性。**
    -   **验证方式**: 在 M1.2 集成验证阶段，由 `QAAgent` 检查场景的实体层级结构，确保只包含 `PlayerSpawnPoint`、`Target_Stake` 和 `Floor_Plane`。
    -   **缓解措施**: 我在 `Scene_Layout_Spec.md` 中已明确约束。如果仍然出现，不是一个需要我处理的技术问题，可以由 `GameDirectorAgent` 进行体验验收时拒绝。

-   **风险3 (低): `GameplayProgrammerAgent` 在实现 `IUIHUDProvider` 接口时，未能正确地将 HUD 逻辑与 `SoulsCharacterController` 的主循环解耦，出现了强耦合。**
    -   **验证方式**: 在代码审查中，我会检查 `SoulsCharacterController::OnTick()` 的实现。如果它直接调用了 `DebugDisplayRequests::DrawText2d()`，而不是通过 `m_hudProvider->OnHealthUpdate(...)`，则视为架构违规。
    -   **缓解措施**: 这是一个**加强制性规则**。我会将“必须通过 `IUIHUDProvider` 接口更新 HUD”写进技术路线文档中，作为架构性要求。`GameplayProgrammerAgent` 必须遵守。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/architecture/M1_Technical_Route.md` 和 `/doc/architecture/Scene_Layout_Spec.md`。
    2.  **启动下游**:
        -   通知 **GameplayProgrammerAgent**：“我已批准技术路线和 `IUIHUDProvider` 接口。请基于此开始产出核心代码骨架，优先提供 `o3de_codegen_spec` 文件。”
        -   通知 **LevelDesignerAgent**：“我已定义场景布局规范。请基于此文档创建 `M1_TrainingGround` 场景，无需等待 `GameplayProgrammerAgent` 的代码完成。场景实体命名必须与我规范一致。”
    3.  **长期行动**: 在 M1.1 代码合并前，我将进行一次最终的技术架构审查，确保所有组件都遵循了 `IUIHUDProvider` 的解耦原则。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作。** 我所有的工作都是输出纯文本文档，用于指导和约束其他 Agent 的工作。我的工作不阻塞任何下游，且我已经为 `LevelDesignerAgent` 和 `GameplayProgrammerAgent` 的并行执行做好了准备。

---

**TechnicalDirectorAgent 本轮输出结束。** 我已成功为 M1 阶段定义了清晰、可执行的技术路线。所有决策都基于现有契约和低风险假设，并为最高风险的代码生成规范和场景布局提供了明确的、非阻塞性的解决方案。我已将关键决策和约束通知了相关 Agent，可以开始执行。
## 2026-04-29T08:39:01.205518+00:00 / 在现有 PlayerControllerComponent 旁边新加一个 SoulsAttackComponent 处理普通攻击和连击逻辑（旁补，不改老的）；同时把关卡布置系统也搭起来

### control-routing

作为 **TechnicalDirectorAgent**，我已审阅上游所有上下文（`ProducerAgent` 的拆分、`GameDirectorAgent` 的 UX 规格、`PerformanceAgent` 的遥测需求、`AutomationTestAgent` 的测试计划等）。我的职责是**控制技术风险、选择实现路径、批准架构**。

我将基于“旁补 SoulsAttackComponent + 关卡布置系统”这一新需求，输出我的技术路线和风险审批。

---

## TechnicalDirectorAgent 技术路线与风险审批

### 1. 我理解的目标

本次 M1 扩展的**技术核心目标**是：
1.  **安全扩展组件系统**：在不修改 `SoulsCharacterController` 或 `PlayerControllerComponent` 的前提下，旁补一个新的 `SoulsAttackComponent`，并确保其在编译、运行时与现有系统零冲突。
2.  **构建数据驱动的关卡系统**：通过 `LevelDirectorComponent` 实现场景实体的动态部署，而非硬编码坐标。组件必须通过 `Reflect` 暴露可编辑属性，使得 `LevelDesignerAgent` 和 `EditorToolsAgent` 可以无代码工作。
3.  **保持工程基线稳定**：所有新增代码必须通过现有的 `CMakeLists.txt` 结构集成，不得引入新的第三方依赖或库。新组件必须在 `Editor` 和 `GameLauncher` 模式下均可正常工作。

### 2. 当前需求如何兼容已有系统（技术兼容性分析）

我已检查所有上游设计文档、EBus 契约和现有代码架构。结论是：**高度兼容，无架构性冲突**。具体分析如下：

#### a. 组件挂载与生命周期

- **现状**：`Player_Cube` 实体上挂载了 `PlayerControllerComponent` 和 `SoulsCharacterController`（自定义组件）。
- **兼容方案**：`SoulsAttackComponent` 作为一个独立的 `AZ::Component`，通过 `Activate()`/`Deactivate()` 管理自己的生命周期。它将挂载在 `Player_Cube` 的同一实体上，作为同级组件。**O3DE 实体允许多个组件共存，只要它们不占用相同的系统钩子**（例如，两个组件都能监听 `TickBus`，这是允许的）。
- **技术决策**：**批准旁补方案**。`SoulsAttackComponent` 的 `Activate()` 中连接 `TickBus`，`Deactivate()` 中断开。不与 `SoulsCharacterController` 的 `OnTick` 产生任何直接耦合。

#### b. 输入系统复用

- **现状**：`PlayerControllerComponent` 通过 `AzFramework::InputChannelEventListener` 处理移动和闪避输入。
- **兼容方案**：`SoulsAttackComponent` 将**注册一个新的 `AzFramework::InputChannelEventListener`** 实例，专门监听“轻击”和“重击”按键（假设为鼠标左键和鼠标右键）。这将完全独立于老输入系统，避免任何输入处理顺序冲突。
- **技术决策**：**批准独立监听方案**。注意：需要确保 `SoulsAttackComponent` 的 `InputChannelEventListener` 优先级高于 `PlayerControllerComponent` 或至少不干扰它。O3DE 的输入系统允许设置 `InputChannelEventListener::GetPriority()`，我们将设置一个中性优先级（如 `0`），以确保两个监听器都能收到事件。

#### c. 战斗事件与 EBus 契约

- **现状**：`SoulsCombatBus` 定义了 `OnAttackHit` 事件，`Target_Cube` 已注册为受击目标。
- **兼容方案**：`SoulsAttackComponent` 在攻击激活帧生成临时碰撞体，通过 `PhysX Trigger Notification Bus` 检测与 `Target_Cube` 的重叠。触发后，调用 `SoulsCombatBus::Broadcast(&SoulsCombatBus::Events::OnAttackHit, hitEntityId, damage, attackType)`。
- **技术决策**：**批准使用现有 `SoulsCombatBus`**。`GameplayProgrammerAgent` 必须确保 `SoulsCombatBus.h` 中已包含 `OnAttackHit(AZ::EntityId, float, int)` 签名。如果缺失，需要 `SystemDesignerAgent` 补充。**这是阻塞风险点**，详见章节5。

#### d. 体力系统交互

- **现状**：`StaminaComponent` 通过 `SoulsPlayerDataBus` 暴露了 `ConsumeStamina(float)` 接口（假设存在）。
- **兼容方案**：`SoulsAttackComponent` 在攻击发生前，通过 `SoulsPlayerDataBus::Broadcast(&SoulsPlayerDataBus::Events::ConsumeStamina, cost)` 消耗体力。如果接口不存在，`SoulsAttackComponent` 将**内部维护一个简单的体力计数器**，但会在日志中发出警告“WARN: ConsumeStamina EBus not found. Using internal fallback.”。
- **技术决策**：**批准内部降级方案**，但必须在代码注释中明确标记为“TODO: M2 阶段迁移到 StaminaComponent”。这避免了因 `SystemDesignerAgent` 延迟而导致代码阻塞。

#### e. 投射系统（道具/背包暂无）

- **现状**：尚无道具、背包或投射系统。
- **兼容方案**：`SoulsAttackComponent` 仅处理近战攻击，不与任何投射物或物品数据交互。无冲突。
- **技术决策**：**无额外操作**。

### 3. 我要交付的具体清单（技术路线文档）

作为技术总监，我将产出两份核心文档，用于指导 `GameplayProgrammerAgent` 和 `EngineIntegrationAgent` 实现。

#### 交付物 1：`/docs/architecture/M1_Attack_Level_Architecture.md`

**内容**：
- **新组件类图**：
    - `SoulsAttackComponent` : public AZ::Component
        - 成员：`m_lightAttackCost`, `m_heavyAttackCost`, `m_comboWindowMs`, `m_attackSequenceCount` (int, 默认3)
        - 方法：`OnTick(float deltaTime)`, `OnInputChannelEvent(const AzFramework::InputChannel&)`, `SpawnAttackCollider()`, `HandleHit(AZ::EntityId)`
    - `LevelDirectorComponent` : public AZ::Component
        - 成员：`m_spawnPoints` (AZStd::vector<AZ::EntityId>), `m_targetPrefab` (AZ::Data::Asset<AzFramework::Spawnable>)
        - 方法：`Activate()`, `SpawnTargets()`, `OnSpawnComplete(AZStd::shared_ptr<AzFramework::EntitySpawnTicket>)`
- **数据流图**：输入 -> EBus -> 碰撞检测 -> 伤害事件 -> 反馈
- **CMake 集成规范**：新文件放入 `XXProject/Code/Source/Components/` 目录，`CMakeLists.txt` 中添加对应 `.cpp` 文件。

#### 交付物 2：`/docs/architecture/M1_Codegen_Spec_Requirements.md`

**内容**：
- 对 `GameplayProgrammerAgent` 输出的 `o3de_codegen_spec` 的强制要求：
    1.  **组件反射**：`SoulsAttackComponent` 和 `LevelDirectorComponent` 必须包含完整的 `Reflect(AZ::ReflectContext*)` 实现，包括 `EditContext` 元数据（如 `Attribute::DataContainer`, `Attribute::MinMax` 等）。
    2.  **Editor 可见性**：`Activate()` 中不得有阻塞 Editor 的代码（如死循环或长时间异步等待）。`Deactivate()` 必须清理所有分配的资源。
    3.  **无强制依赖**：`SoulsAttackComponent` 在 `GetRequiredServices()` 中不得硬性依赖 `SoulsCharacterController`。它是可选的旁补组件。
    4.  **Spawnable 支持**：`LevelDirectorComponent` 必须使用 `AzFramework::Spawnable` 来实例化 `Target_Cube`，而不是直接创建实体。这是为了未来能支持复杂的预制体实例化。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **高 (阻塞)** | **阻塞风险点。** 我需要其确认 `SoulsCombatBus::OnAttackHit` 和 `SoulsPlayerDataBus::ConsumeStamina` 的接口签名是否存在以及是否与我设计兼容。如果签名不匹配，我的架构文档必须修改。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心依赖。** 他必须严格按照我的架构文档和 `Codegen Spec Requirements` 产出代码和 `o3de_codegen_spec`。 |
| **EngineIntegrationAgent** | **中** | 他负责集成和验证 `o3de_codegen_spec`。我的架构文档应作为他的集成依据。 |
| **BuildMasterAgent** | **低** | 他确保编译通过。我的架构文档不直接依赖他，但需要他的编译验证来确认新组件的正确性。 |
| **EditorToolsAgent** | **低 (M1.2)** | 我的架构定义了组件在 Editor 中的属性方式，但 `EditorToolsAgent` 的操作在 M1.2 才需要。 |
| **O3DE/MCP 能力** | **不依赖 (本轮)** | 我的所有交付物都是纯文本文档。我不需要操作 Editor 或文件系统。 |

### 5. 风险、验证方式、下一步执行建议

#### 风险1 (高): `SoulsCombatBus` 或 `SoulsPlayerDataBus` 接口签名不兼容。

- **验证方式**: 在 M1.1 代码编写前，`GameplayProgrammerAgent` 必须手动检查现有 `SoulsCombatBus.h` 和 `SoulsPlayerDataBus.h` 文件。如果缺失 `OnAttackHit` 或 `ConsumeStamina`，他必须立即报告给 `SystemDesignerAgent` 补充。
- **缓解措施**: 我的架构文档中已包含**降级方案**（内部体力计数器）。如果接口缺失，`SoulsAttackComponent` 降级运行。但 `GameDirectorAgent` 的 UX 验收标准（体力消耗）将受到限制。**我将标记此风险为“需 `SystemDesignerAgent` 先行确认”**。

#### 风险2 (中): `o3de_codegen_spec` 缺少 `EditContext` 元数据，导致 `EditorToolsAgent` 无法配置组件。

- **验证方式**: `GameplayProgrammerAgent` 提交代码后，`BuildMasterAgent` 编译 Editor 模式。`EditorToolsAgent` 在 PIE 模式下打开 `Player_Cube` 的组件列表，检查 `SoulsAttackComponent` 是否可见且属性可编辑。
- **缓解措施**: 在 `/docs/architecture/M1_Codegen_Spec_Requirements.md` 中明确要求包含 `EditContext`。如果缺失，`BuildMasterAgent` 将拒绝合并 PR，并通知 `GameplayProgrammerAgent` 修复。

#### 风险3 (低): `LevelDirectorComponent` 的 `Spawnable` 实例化回调未处理，导致 `Target_Cube` 不显示。

- **验证方式**: 在 PIE 模式下，检查 `Entity Inspector` 中是否有 `Target_Cube` 的子实体。或者通过 `AZ::Debug` 在 `LevelDirectorComponent::OnSpawnComplete` 中添加打印日志。
- **缓解措施**: 在架构文档中明确要求 `LevelDirectorComponent` 必须实现 `AzFramework::SpawnableNotificationBus::Handler`，并正确处理 `OnSpawnComplete`。如果未实现，`EditorToolsAgent` 将无法看到敌人，需立即报告。

#### 下一步执行建议

1.  **立即行动**: 输出 `/docs/architecture/M1_Attack_Level_Architecture.md` 和 `/docs/architecture/M1_Codegen_Spec_Requirements.md`。
2.  **通知依赖方**: 将文档通知给 **SystemDesignerAgent**（确认 EBus 签名）、**GameplayProgrammerAgent**（作为代码实现输入）和 **EngineIntegrationAgent**（作为集成验证输入）。
3.  **等待确认**: **等待 `SystemDesignerAgent` 的 EBus 接口确认**，以解除风险1的阻塞状态。
4.  **不阻塞开发**: 在等待期间，`GameplayProgrammerAgent` 可以基于架构文档开始编写 `SoulsAttackComponent` 的骨架代码，即使接口尚未确认。降级方案已准备就绪。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作。** 所有交付物为纯文本架构文档。我负责的是**架构选型和风险控制**，所有代码实现、Editor 操作将由 `GameplayProgrammerAgent`、`EngineIntegrationAgent`、`EditorToolsAgent` 在后续阶段通过标记为 `dry-run / needs approval` 的 MCP 请求执行。

---

**TechnicalDirectorAgent 本轮输出结束。** 我已为“旁补 SoulsAttackComponent + 关卡布置系统”任务定义了清晰、低风险的实现路径。主要阻塞风险点在于 `SystemDesignerAgent` 的 EBus 接口确认。一旦确认，`GameplayProgrammerAgent` 即可开始代码编写。
