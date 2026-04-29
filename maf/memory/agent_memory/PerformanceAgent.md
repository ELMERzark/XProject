## 2026-04-29T12:20:43.507708+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，作为 PerformanceAgent，我已收到 ProducerAgent 的首轮工作流计划以及上游 GameDirectorAgent 的设计产出。我将基于这些输入，定义本项目的性能基线、预算和优化策略。

---

### 1. 我的目标

作为项目的 performance engineer，我在本轮（M1 原型阶段）的核心目标不是优化，而是**建立性能基线**和**定义约束条件**，确保后续功能迭代不会超出硬件能力范围，同时为 QAAgent 打下可衡量的性能验证基础。

- **建立性能预算 (Performance Budget)**：为 M1 原型设定 CPU、GPU、内存和 I/O 的保守上限，防止早期代码写出不可回头的低效路径。
- **定义性能监控契约 (Telemetry Contract)**：指定 O3DE 的哪些 Profiler/System 工具和性能计数器应该被 M1 代码和 QA 用例监测。
- **提出优化优先级 (Optimization Priorities)**：虽然 M1 不做优化，但需要明确哪些架构决策可能在未来成为瓶颈，并给出设计建议。

### 2. 当前需求如何兼容已有系统

- **判断：新项目，无冲突，遵循 ProducerAgent 和 GameDirectorAgent 的设计对齐。**
- **对齐点：**
    - **协议无冲突**：M1 项目骨架、Core Loop、Stats 和 Combat 模块都是全新创建，不涉及对现有系统的改动。我定义的预算和监控只约束这些新模块。
    - **遵循 Core Tenets**：GameDirectorAgent 定义的“体力即一切”、“高惩罚高回报”、“清晰战斗反馈”对于性能而言意味着：
        1.  **高频率的属性读写**：体力/生命值在帧循环中被频繁查询和修改。这要求 StatsComponent 的访问必须是轻量级的（避免使用 EBus 进行每帧查询，应使用直接指针或缓存引用）。
        2.  **碰撞检测频率**：攻击碰撞盒是持续激活的，因此需要确保 Box Shape 碰撞检测（PhysX / AzPhysics）的开销被合理控制。一个简单的静态敌人不会带来问题，但多人或动态敌人会。
        3.  **状态机切换**：PlayerStateComponent 的状态机需要在每帧 Tick 中运行。虽然复杂度低，但需确保状态切换和条件判断逻辑不包含循环、阻塞调用或高开销的查询。

### 3. 我的交付清单

我将输出以下性能文档，以 `design_doc_spec` JSON 块形式落地。

#### 交付物 1：M1 性能预算表 (`M1_PerformanceBudget.md`)

- **目标平台：** 假设中等配置 PC（如 GTX 1060, i5-8400, 16GB RAM）。M1 是纯逻辑原型，无 GPU 负载，但预算需考虑未来 M2/M3 的图形和 AI 开销。
- **CPU 预算：** 整个游戏模拟帧时间预算 **≤ 16ms**（60 FPS 目标）。M1 纯逻辑负载应 **< 1ms**，留出空间给未来渲染、动画、UI 和物理。
- **GPU 预算：** 帧时间预算 **≤ 16ms**。M1 因只有默认立方体，GPU 负载极低（< 1ms），预算主要用于留白。
- **内存预算：** 总内存使用量 **< 512MB**。M1 的 C++ 组件、基本场景数据和 EBus 路由不应超过 **50MB**。注意 O3DE 引擎 Core 本身会占用 ~400MB。
- **I/O 预算：** 在 M1 阶段，唯一的 I/O 是引擎启动时的资源加载。单次启动总加载时间应 **< 10秒**，不包括 Editor 自身的启动时间。
- **体力/属性查询延迟预算：** 从输入事件到属性更新的端到端延迟应 **< 1ms**。这意味着 StatsComponent 的 `SetCurrentStamina()` / `GetCurrentStamina()` 调用必须实现为内联函数或直接成员访问，避免 EBus 调用。
- **碰撞检测预算：** 单个攻击碰撞盒（Box Shape）的物理查询延迟应 **< 0.1ms**。

#### 交付物 2：性能监控契约 (`M1_PerformanceMonitoringContract.md`)

- **必备计数器：**
    - `System/LoadOrder/TotalTime`（启动加载时间）
    - `System/Application/TickTime`（每帧总时间）
    - `System/Application/UsedMemory`（进程内存）
    - `Physics/Colliders/ActiveCount`（活动碰撞体数量）
    - `Physics/Collisions/TotalQueries`（每帧物理查询次数）
    - `StatsComponent/GetStaminaCallCount`（性能追踪标签，代码中打点）
    - `StatsComponent/SetStaminaCallCount`
    - `PlayerStateMachine/TickTime`（每帧状态机 CPU 开销）
- **工具要求：**
    - 在 Editor 运行 `ctrlc` 启动性能追踪时，必须能够看到上述计数器的实时数据。
    - 建议在 `PlayerControllerComponent::Activate()` 中注册一个 `AZ::Debug::PerformanceTrackingScope`，用于自动采集 Tick 时间。
    - QAAgent 在其测试用例中，应包含一个“性能快照”用例，至少在 `Run` 模式下 60 秒内监控上述计数器是否超出预算。

### 4. 依赖项与执行建议

- **依赖 Agent：**
    - `GameplayProgrammerAgent`：需要在 `StatsComponent` 和 `PlayerStateComponent` 中嵌入性能追踪标签（如 `AZ_PROFILE_FUNCTION_STALL`、`AZ_PROFILE_SCOPE`），并确保属性读写路径是轻量级的。
    - `EngineIntegrationAgent`：需要确认 O3DE 的 Profiler 工具（如 `Metrics` 系统）可用，并确保 `StatsComponent` 的 EBus 事件如果是跨线程的，需要绑定原子变量。
    - `QAAgent`：将性能预算表和监控契约转化为可执行的 QA 测试用例（如“在 60 FPS 下运行 60 秒，CPU 帧时间不超过 16ms”）。
- **不依赖 O3DE/MCP Editor 操作**：本轮所有工作都是文档和代码规范，不需要操作 Editor。

### 5. 风险、验证方式、下一步执行建议

- **主要风险：**
    1.  **延迟超出预算的风险**：如果 GameplayProgrammerAgent 为 `GetCurrentStamina()` 使用了 EBus 而不是直接成员访问，那么每次状态机查询（每帧可能多次）都会产生 EBus 调用开销，在高负载下可能超出 0.1ms 延迟预算。
    2.  **物理碰撞开销风险**：如果未来扩展攻击碰撞盒数量（例如多个敌人），且物理引擎使用不优化的 Broadphase 算法，可能每帧碰撞查询超预算。
- **验证方式：**
    - **代码审查**：TechnicalDirectorAgent 必须确认 `StatsComponent` 的属性访问路径是直接指针或 `AZ::Reflect::Component` 的 `GetComponent()`，而不是 `EBus::Send/RuntimeSendEvent`。
    - **性能 Profiler 快照**：QAAgent 在 M1.2 验收测试中加入“性能基线”测试用例，在 Editor `Run` 模式下运行 60 秒，输出 Profiler 快照。我用快照数据验证预算是否达标。
- **下一步执行建议：**
    - 请 `TechnicalDirectorAgent` 在 `tech_design_review.md` 中强调：对 `StatsComponent` 属性的访问**必须使用直接成员访问**，严禁 EBus 调用。
    - 请 `GameplayProgrammerAgent` 在编写 `PlayerStateComponent` 和 `StatsComponent` 时，在 `OnTick` 函数和属性设置函数体内添加 `AZ_PROFILE_FUNCTION_STALL` 宏。

### 6. 设计文档规范输出 (design_doc_spec)

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "定义 M1 原型的性能基线、CPU/GPU/内存/I/O 预算以及性能监控契约。确保当前代码路径的延迟和内存消耗在可接受范围内，并为后续迭代建立约束条件。",
    "source_agents": ["PerformanceAgent"],
    "modules": ["core_loop", "stats_balance", "level_world"],
    "files": [
      {
        "path": "maf/design/performance/M1_PerformanceBudget.md",
        "content": "# M1 Performance Budget Table\n\n**Target Platform:** Medium PC (GTX 1060, i5-8400, 16GB RAM, SSD)\n\n| Resource | Budget | Unit | Notes |\n| :--- | :--- | :--- | :--- |\n| CPU Total Frame Time | ≤ 16.0 | ms | 60 FPS target. Total frame may exceed once Editor UI renders. |\n| CPU M1 Logic Tick Time | < 1.0 | ms | Includes Player Controller, State Machine, Combat, Stats update. |\n| GPU Total Frame Time | ≤ 16.0 | ms | Negligible in M1 due to default cubes. Budget reserved for future. |\n| Total Memory Usage | < 512 | MB | Engine Core ~400MB. Game content (cubes, components) < 50MB. |\n| Startup Load Time | < 10 | s | Engine + scene load. Not including Editor launch. |\n| Stamina Get/Set Latency | < 0.001 | ms | Must use direct member access; no EBus per frame. |\n| Box Shape Collision Query | < 0.1 | ms | Single box collider; PhysX Broadphase cost. |\n\n## Recommendations for Code Agents\n- **StatsComponent** must expose `float GetCurrentStamina() const AZ_PURE_FUNCTION;` as a header-only inline function that reads a cached `float m_currentStamina` member variable. Do not use EBus for per-frame property reads.\n- **PlayerStateComponent::OnTick()** must measure its own tick time using `AZ_PROFILE_SCOPE_DYNAMIC(\"PlayerStateMachine::Tick\")`.\n- **Collision box** should use AzPhysics::ColliderConfiguration with `m_trigger = false` and `m_isSimulated = false` (static environment collision only for M1)."
      },
      {
        "path": "maf/design/performance/M1_PerformanceMonitoringContract.md",
        "content": "# M1 Performance Monitoring Contract\n\n## Mandatory Counters (to be injected by code agents)\n- `PerformanceAgent/StaminaGetCallCount` (uint64, increment each `GetCurrentStamina()` call)\n- `PerformanceAgent/StaminaSetCallCount` (uint64, increment each `SetCurrentStamina()` call)\n- `PerformanceAgent/PlayerStateMachineTickTime` (float, average ms per frame)\n- `Physics/ActiveColliders` (int, number of colliders in scene)\n- `Physics/CollisionQueriesPerFrame` (int, total queries)\n\n## Profiling Tools\n- Use `AZ_PROFILE_FUNCTION_STALL` around the `OnTick` of `PlayerStateComponent` to capture stalls.\n- Use `MetricsSystem` to register a custom metric `PlayerController::TickTime` for continuous recording.\n- Editor: Run `CTRL+C` to start Metrics capture; stop after 60 seconds.\n\n## QA Test Case Template\n```\nTest ID: T_PERF_001\nTitle: Performance baseline capture under empty movement\nSetup: Create player cube, one enemy cube. No combat.\nSteps: 1. Run game (CTRL+R). 2. Wait 5s for loading. 3. Move player with WASD for 60s.\nExpected: CPU frame time ≤ 16ms. Stamina get/set latency ≤ 0.001ms avg.\nMetrics: Record all counters above.\n```"
      }
    ],
    "validation_notes": [
      "GameplayProgrammerAgent must embed AZ_PROFILE macros in StatsComponent and PlayerStateComponent.\nQAAgent must create T_PERF_001 as a locked test case.\nTechnicalDirectorAgent must enforce the direct-member-access rule for StatsComponent in code review.\nPerformanceAgent will review Profiler snapshots after M1.2 is merged to verify budget adherence."
    ]
  }
}
```

---

**本轮任务执行完毕，无待决问题。我已产出 M1 性能预算表和监控契约，请 ProducerAgent 和 TechnicalDirectorAgent 在后续工作流中采纳。**
