## 2026-04-28T09:29:21.941139+00:00 / 我要做一个第三人称动作原型

### specialist-execution

好的，GameplayProgrammerAgent 已接收任务。基于 ProducerAgent 的拆解、GameDirectorAgent 的核心规则、CreativeDirectorAgent 的体验调性以及其他上游 Agent 的设计输入，我将制定本原型的 C++ 实现计划。

---

### 1. 我理解的目标

我需要实现“第三人称动作原型”的 Gameplay C++ 组件和 EBus 接口的落地，具体包括：
- **角色控制器（PlayerControllerComponent）**：实现基于 O3DE 的 PhysX 角色控制器（Capsule）的移动逻辑，响应输入事件（WASD、Space、Shift），并驱动摄像机（SpringArm + Camera）。
- **战斗组件（CombatComponent）**：实现近战攻击检测逻辑（扇形 Overlap Sphere），响应攻击输入，并调用目标的 `HealthBus::OnHit` 事件。
- **目标组件（TargetComponent / HealthComponent）**：管理目标血量和受击状态，实现 `HealthBus` 的 Handler，处理伤害、死亡和反馈事件。
- **反馈系统（暂由 CombatComponent 触发）**：在攻击命中时，触发屏幕震动、Hit Stop（时间慢放）、视觉闪白。

所有实现必须严格遵循上游 Agent 定义的规格。这是首个任务，无历史冲突。

### 2. 当前需求如何兼容已有系统

这是项目的第一个原型，项目持久记忆中无历史数据。我产出的 C++ 组件、EBus 契约和数据命名将作为未来所有 Gameplay 系统的基础。

**兼容性策略**：
- **命名一致性**：严格遵循 GameDirectorAgent 和 CreativeDirectorAgent 的建议，使用英文命名，并采用模块化前缀：
    - 组件类：`PlayerControllerComponent`, `CombatComponent`, `TargetComponent`
    - EBus 接口：`PlayerControllerBus`, `CombatBus`, `HealthBus`, `FeedbackBus`
    - 文件命名：`PlayerControllerComponent.h/.cpp`, `CombatComponent.h/.cpp`, `TargetComponent.h/.cpp`
- **数据契约**：所有组件内部不做硬编码参数，而是通过 O3DE 的 `EditContext` 公开可配置的 Inspector 属性。例如攻击范围、跳跃力、行走速度等，均由 GameDirector 的 CoreLoopSpec 决定，在组件中定义为可编辑的 `float`、`AZ::u32` 等。
- **EBus 契约设计（草稿）**：为解耦，EBus 作为模块间通信的唯一方式。本原型需要以下 EBus 接口：

| EBus 名称 | 事件类型 | 事件签名 | 用途 |
| :--- | :--- | :--- | :--- |
| `HealthBus` | `OnHit` | `void OnHit(float DamageAmount, const AZ::EntityId& InstigatorId)` | 被攻击目标处理伤害。TargetComponent 实现 Handler。 |
| `HealthBus` | `OnDeath` | `void OnDeath(const AZ::EntityId& InstigatorId)` | 目标死亡事件。TargetComponent 或音效系统监听。 |
| `FeedbackBus` | `RequestPlayerCameraShake` | `void RequestCameraShake(float Intensity, float Frequency)` | Gameplay 触发摄像机震动。Camera 组件（或 Manager）实现 Handler。 |
| `FeedbackBus` | `RequestHitStop` | `void RequestHitStop(float Duration)` | 触发全局时间慢放。Engine/Time 模块实现 Handler。 |
| `FeedbackBus` | `RequestPlayerScreenFlash` | `void RequestScreenFlash(const AZ::Color& Color, float Duration)` | 触发玩家屏幕闪白。UI/HUD 系统实现 Handler。 |

*注：以上 EBus 契约草稿将提交给 EngineIntegrationAgent 和 TechnicalDirectorAgent 审核与最终定稿，并作为 `SystemBusContract.md` 的一部分纳入项目持久记忆。*

### 3. 我要交付的具体清单

作为 GameplayProgrammerAgent，我将在 XXProject Gem 的 `Code/Source/Components/` 目录下创建 C++ 组件源代码文件，并修改对应的 `CMakeLists.txt` 和 `AzComponentDescriptor`。具体交付物如下：

**交付物 1：`PlayerControllerComponent.h / .cpp`**

- **类职责**：控制角色移动和跳跃。
- **关键成员变量（通过 EditContext 暴露）**：
    - `m_walkSpeed`（float，默认 4.0 m/s）
    - `m_runSpeed`（float，默认 7.0 m/s）
    - `m_jumpVelocity`（float，默认 6.0 m/s）
    - `m_airControlMultiplier`（float，默认 0.3）
    - `m_rotationSpeed`（float，默认 540.0 度/秒，用于平滑转向）
    - `m_cameraEntityId`（AZ::EntityId，引用 SpringArm / Camera 实体）
- **关键方法**：
    - `OnTick(float deltaTime)`：每次 Tick 从 `InputEventBus` 读取移动输入（WASD 轴、Run 修饰键、Jump 触发），结合 `m_cameraEntityId` 计算朝向，使用 `AZ::CharacterControllerComponent`（基于 PhysX）的 `Move` 接口施加位移。如果 Jump 被按下且角色在地面，调用 `Jump`。
    - `OnInputEvent(const InputEventNotification& event)`：监听攻击键（专用事件），转发给 `CombatComponent`。
- **状态机集成**：维护一个简单的 `AZ::u32` 状态变量（`Idle`、`Moving`、`Jumping`、`Falling`、`Attacking`），Tick 中根据状态和输入切换，如 `Attacking` 状态时不响应移动输入。
- **连接 EBus**：
    - `TickBus::Handler`（实现 `OnTick`）
    - `InputEventBus::Handler`（监听移动轴/Action）
    - `CombatBus`（获取攻击状态，控制移动锁定）

**交付物 2：`CombatComponent.h / .cpp`**

- **类职责**：管理近战攻击的触发和碰撞检测。
- **关键成员变量（通过 EditContext 暴露）**：
    - `m_attackArcAngle`（float，默认 60.0 度）
    - `m_attackRadius`（float，默认 2.0 米）
    - `m_attackDamage`（float，默认 10.0 点）
    - `m_attackCoolDown`（float，默认 0.3 秒）
    - `m_hitStopDuration`（float，默认 0.1 秒）
    - `m_cameraShakeIntensity`（float，默认 0.05）
    - `m_cameraShakeFrequency`（float，默认 1.0）
- **关键方法**：
    - `StartAttack()`：检查冷却状态。如果冷却结束，设置角色状态为 `Attacking`，启动一个 `AZ::Timer` 模拟攻击动画耗时（假设 0.5 秒），在计时器中途调用 `PerformHitDetection()`。
    - `PerformHitDetection()`：使用 PhysX 的 `Overlap` 查询（或手动扇形计算）找出 `m_attackRadius` 半径内、在以角色前方向量为中心的 `m_attackArcAngle` 扇形内的所有实体。过滤掉忽略碰撞的类型。对碰撞到的、实现了 `HealthBus::OnHit` Handler 的实体调用 `HealthBus::OnHit` 事件，传入 `m_attackDamage` 和攻击者的 EntityId。
    - `OnHitSuccess(AZ::EntityId targetId)`：触发反馈：
        - 调用 `FeedbackBus::RequestHitStop(m_hitStopDuration)`
        - 调用 `FeedbackBus::RequestPlayerCameraShake(m_cameraShakeIntensity, m_cameraShakeFrequency)`
        - 调用 `FeedbackBus::RequestPlayerScreenFlash(AZ::Colors::White, 0.1f)`
        - 播放（通过 Audio System EBus）命中音效（占位）
- **碰撞检测实现细节**：由于 O3DE 的 `AzPhysics::OverlapQuery` 支持 Shape Overlap。在 `PerformHitDetection()` 中使用 `Physics::SphereShapeConfiguration`（半径为 `m_attackRadius`）在角色位置做 Overlap，然后在代码中过滤角度。或者使用 Capsule Overlap 更符合人体形状。
- **连接 EBus**：
    - `CombatBus::Handler`（如果外部需要获取攻击状态）
    - `TickBus::Handler`（处理冷却计时）

**交付物 3：`TargetComponent.h / .cpp`**

- **类职责**：管理目标的血量、受击反馈和死亡行为。
- **关键成员变量（通过 EditContext 暴露）**：
    - `m_maxHealth`（float，默认 50.0 点）
    - `m_currentHealth`（float，运行时私有）
- **关键方法**：
    - `SetHealth(float value)`：内部设置 `m_currentHealth`。
    - `OnHit(float DamageAmount, const AZ::EntityId& InstigatorId) override`：来自 `HealthBus::OnHit` 的 Handler。计算新血量。触发受击效果（如播放受击动画/缩放变化）。如果 `m_currentHealth <= 0`，调用 `OnDeath(InstigatorId)`。
    - `OnDeath(const AZ::EntityId& InstigatorId) override`：播放死亡动画/销毁实体（取决于预制体设计）。调用 `HealthBus::OnDeath` 事件供其他系统监听。
- **反馈集成**：
    - 受击瞬间：播放一个 Displacement 动画（简单的 Translation Y 轴 -0.2 再恢复，在几帧内）。或者直接触发一个粒子效果（由环境 Art 提供粒子预制体，以 EBus `FxRequest` 触发）。
- **连接 EBus**：
    - `HealthBus::Handler`（实现 `OnHit` 和 `OnDeath`）
    - `TickBus::Handler`（处理受击动画插帧）

**交付物 4：EBus 接口定义文件（草稿）**

- 在 `Code/Include/Components/` 下创建 `HealthBus.h`, `CombatBus.h`, `FeedbackBus.h`。这些文件定义了 EBus 的 Event（发送端）和 Handler（接收端）的纯虚函数接口，但具体实现由上述 Component 的 .cpp 文件中通过 `AZ_EBUS_HANDLER` 实现。
- **重要**：此草稿将提交给 `EngineIntegrationAgent` 和 `TechnicalDirectorAgent` 审核与定稿。**我不会在未经审核的情况下修改核心系统 EBus**。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent / 系统 | 依赖类型 | 具体依赖内容 | 备注 |
| :--- | :--- | :--- | :--- |
| **SystemDesignerAgent** | 设计输入 | 最终定稿的 `SystemBusContract.md` 文件，确认 EBus 接口定义和参数签名。 | 我必须基于其最终的契约编写代码。 |
| **EngineIntegrationAgent** | 项目设置 | 创建 XXProject 项目、配置 Gem、导入 O3DE SDK。我的代码必须在其创建的项目结构中编译。 | 需要 MCP 操作来创建项目目录和 CMakeLists.txt。我将在其完成后提交代码。 |
| **TechnicalDirectorAgent** | 技术选型 | 确认使用 PhysX 作为物理引擎，选择 PhysX Character Controller API，确认 Overlap Query 的接口（`AzPhysics::OverlapQuery`）。 | 其 `TechnicalDesign.md` 决定了我的具体 API 调用。 |
| **O3DE / MCP** | 编译 | 执行 `cmake` 和编译命令，确保我的 C++ 代码无编译错误。 | 仅在代码完成后需要 MCP 触发编译。本轮暂不需要。 |
| **EditorToolsAgent** | 预置体集成 | 创建 Player 角色预置体（挂载 PlayerControllerComponent, CombatComponent）和 Target 预置体（挂载 TargetComponent）。 | 我需要提供组件清单，由其创建 Editor 内预置体。 |

### 5. 风险、验证方式、下一步执行建议

**风险**：
1.  **碰撞检测性能风险**：在攻击帧执行 Overlap 查询可能引入微小性能开销，特别是当目标数量增加时。
    - **验证方式**：在 M2 末期由 PerformanceAgent 测量单次攻击时的帧时间花费。如果超过 0.1ms，考虑使用预演算的碰撞数据集或降低 Overlap 更新频率。
2.  **状态机死锁风险**：角色状态机（Idle/Moving/Jumping/Attacking）在极端输入（如在攻击动画中按跳跃）可能进入未定义状态。
    - **验证方式**：在 PlayerControllerComponent 中添加 `AZ_Assert` 捕获非法状态转换。在 QA_TestPlan 中包括“攻击中跳跃”等边界输入测试。
3.  **EBus 接口未就位**：如果 `FeedbackBus` 的 Handler（如 CameraShake 和 HitStop）尚未实现，我的 `FeedbackBus::Broadcast` 调用将产生警告或崩溃。
    - **验证方式**：在 `OnHitSuccess` 方法中添加 `AZ_Warning` 检查 Handler 是否存在：`if (!FeedbackBus::HasHandlers())`。如果 Handler 不存在，暂用简单的 `AZ::Debug::Log` 替代反馈。**需要人工确认**：是否允许在 Handler 未实现时发出 Warning 并继续，还是必须阻塞等待。

**下一步执行建议**：
1.  **立即行动**：我将在收到 `SystemBusContract.md` 和 `TechnicalDesign.md` 后，输出 C++ 组件代码文件。当前等待上游设计完成。
2.  **启动协作**：我需要与 **EngineIntegrationAgent** 协调，在其创建项目后提交代码文件。
3.  **不需要 MCP 操作**：目前是纯代码设计阶段，未涉及 Editor 内操作或编译。如果需要编译，我将在后续迭代中明确标记 `dry-run / needs approval`。

### 6. 询问（如果需要）

根据询问深度限制（basic，最多 3 个），我提出以下阻塞性问题：

1.  **阻塞级 Q1**：关于 `OverlapQuery` 的类型选择和 `Physics::CollisionGroup` 配置？
    - **背景**：攻击检测需忽略玩家自身和地面，仅检测目标。O3DE 中 Overlap 需要指定 `CollisionGroup`。
    - **保守假设**：使用默认的 `CollisionLayer::Game` + 排除 `CollisionLayer::Character` 和 `CollisionLayer::Terrain`。我需要知道目标物应被分配到哪个 `CollisionLayer`。
    - **需要确认**：TechincalDirector 是否已在 `TechnicalDesign.md` 中定义了这些层？如果无，请明确指定 `CollisionLayer` 的值。

2.  **阻塞级 Q2**：关于时间慢放（Hit Stop）的实现方式？
    - **背景**：CreativeDirector 要求 0.1 秒的全局时间慢放。在 O3DE 中，这可能需要修改全局 `TimeScale` 或 `TickBus` 的 delta time。
    - **保守假设**：调用 `AZ::Debug::TimeSystemRequestBus::Broadcast(&AZ::Debug::TimeSystemRequests::SetTimeScale, 0.01f)` 并在 0.1 秒后恢复为 1.0f。
    - **需要确认**：TechnicalDirector 是否有现成的 TimeScale 系统？还是需要在组件中手动实现？**如果无现成系统，我必须阻塞，因为这是 CreativeDirector 要求的核心反馈之一**。

以上为我的完整交付计划和当前进展。我将等待上游组件（TechnicalDesign, SystemBusContract）完成后，直接产出 C++ 代码。
