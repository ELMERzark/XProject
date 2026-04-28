## 2026-04-28T09:29:21.942007+00:00 / 我要做一个第三人称动作原型

### specialist-execution

好的，PerformanceAgent 已接收任务。基于 ProducerAgent 的拆解、GameDirectorAgent 的玩法规则和 CreativeDirectorAgent 的体验调性，我将定义本原型的性能基线、预算和优化优先级。

---

### 1. 我理解的目标

为“第三人称动作原型”建立**可量化的性能基线**和**资源预算**，确保原型在目标硬件（假设为中等配置PC）上能稳定、流畅运行，并为未来更复杂的内容（如真实AI、特效、UI）预留性能空间。具体包括：
- **定义性能目标**：设定帧率、内存、加载时间的硬性指标。
- **建立性能基线**：在M1（空场景）、M2（单角色+单目标）、M3（完整关卡）阶段分别测量并记录性能数据。
- **识别性能瓶颈**：基于基线数据，预测可能的性能风险（如碰撞检测开销、摄像机计算、动画系统负载）。
- **设定优化优先级**：如果性能不达标，推荐最有效率的优化方向。

### 2. 当前需求如何兼容已有系统

这是项目的首个任务，**项目持久记忆中无任何历史数据**，因此当前需求不构成任何冲突。

- **兼容性宣言**：我的性能基线报告 `/report/PerformanceBaseline.md` 将成为所有后续性能优化工作的**唯一基准**。任何未来Agent（如GameplayProgrammer, EditorToolsAgent, ScriptingAgent）在提交代码或资产前，必须确保其修改不会导致性能指标低于基线。如果发现冲突，PerformanceAgent将标记为性能回归，并拒绝合并。
- **与EBus契约的兼容**：我的性能监测将**仅使用引擎提供的非侵入式分析工具**（如 O3DE Profiler, Crash Reporter 的帧时间数据），**不会**向任何自定义EBus（如 `PlayerControllerBus`, `CombatBus`, `HealthBus`）注入性能监测代码。这确保了EBus契约的纯净性，不会因性能监测而影响总线性能。
- **与数据契约的兼容**：我将在 `/report/PerformanceBaseline.md` 中定义性能数据采集的**标准格式**（帧时间、内存占用、Draw Call 数量），未来其他Agent（如TelemetryAgent）如果想要进行更深入的数据埋点，必须以此格式为最小基准进行扩展，而不是另起炉灶。

### 3. 我的交付清单

我将产出 `/report/PerformanceBaseline.md`，作为本原型的核心性能规格文档。

**交付物：`/report/PerformanceBaseline.md` - 性能基线报告（初版）**

该报告将定义以下内容：

1.  **目标硬件配置**：
    - **CPU**: Intel Core i5-10400F 或等效 AMD Ryzen 5 3600
    - **GPU**: NVIDIA GeForce GTX 1660 Super 6GB 或等效 AMD Radeon RX 5600 XT
    - **内存**: 16 GB DDR4
    - **存储**: SSD (SATA III 或 NVMe)
    - **操作系统**: Windows 10 64-bit (最新更新)

2.  **性能预算 (Performance Budgets)**：
    - **帧率目标**：**60 FPS** 作为首要目标，**30 FPS** 作为最低可接受值。
    - **帧时间预算**：
        - **总帧时间预算**: 16.67 ms (60 FPS) / 33.33 ms (30 FPS)
        - **CPU 帧时间预算**: 10 ms (最大)
        - **GPU 帧时间预算**: 12 ms (最大) — *假设渲染是主要瓶颈*
        - **网络 / IO 帧时间预算**: < 0.5 ms (本地单人游戏，忽略不计)
    - **内存预算**：
        - **总内存使用**: < 4 GB (物理内存)
        - **纹理 / 模型内存**: < 1.5 GB (所有白盒资产顶多几MB，此预算主要为引擎自身开销预留)
        - **脚本 / 逻辑内存**: < 500 MB (Lua/SC)
    - **加载时间预算**：
        - **项目启动时间 (Editor/Launcher)**: < 30 秒 (首次编译后)
        - **关卡加载时间**: < 5 秒 (M1/M2/M3 关卡)
    - **Draw Call 预算**：
        - **原型阶段**: < 500 draw calls (所有白盒几何体+光源+粒子)

3.  **基线测量计划 (Baseline Measurement Plan)**：
    - **M1 核心骨架阶段**：
        - **测量场景**: 空场景，仅包含玩家控制器 + 平坦地板 + 一个光源。
        - **测量动作**: 原地站立、行走、奔跑、跳跃。
        - **目标数据**:
            - 帧率: 应 > 200 FPS (极端简单场景)
            - CPU 帧时间: < 3 ms
            - GPU 帧时间: < 5 ms
            - Draw Calls: < 100
            - 内存: < 1 GB
    - **M2 游戏性实现阶段**：
        - **测量场景**: M1场景 + 1个玩家角色 + 1个AI目标 (木桩)。
        - **测量动作**: 移动 + 攻击（触发碰撞检测）。
        - **目标数据**:
            - 帧率: 应 > 120 FPS
            - CPU 帧时间: < 6 ms (主要开销为碰撞检测 `CapsuleCast`)
            - GPU 帧时间: < 8 ms
            - Draw Calls: < 200
            - 内存: < 1.5 GB
    - **M3 可交付闭环阶段**：
        - **测量场景**: 完整封闭关卡 (包含地形、边界、多个目标、约10个粒子特效、音效源)。
        - **测量动作**: 在关卡内移动、对多个目标进行连续攻击。
        - **目标数据**:
            - 帧率: 应 > 60 FPS (允许偶尔掉帧到45 FPS)
            - CPU 帧时间: < 12 ms (主要开销为多目标检测和反馈)
            - GPU 帧时间: < 14 ms
            - Draw Calls: < 400
            - 内存: < 2 GB

4.  **性能风险识别与优化优先级**：
    - **风险1：碰撞检测性能**。M2阶段，如果 `CapsuleCast` 或 `OverlapSphere` 每帧都被执行，且场景中目标数量增多，CPU帧时间可能超标。
        - **优化优先级**: **高**。如果超标，首先检查攻击检测的频率（改为只在攻击动画的指定帧触发，而不是每帧触发）。如果仍然超标，将 `CapsuleCast` 改为 `OverlapSphere`，减少物理查询复杂度。
    - **风险2：摄像机/Spring Arm计算**。Spring Arm的每帧更新（特别是碰撞检测和插值）可能消耗CPU时间。
        - **优化优先级**: **中**。如果基线显示CPU帧时间在M1就接近6ms，需要检查是否在摄像机 tick 中执行了不必要的逻辑。标准方案是启用 `Camera::EnableFrustumCulling` 和使用 **子帧更新** (Sub-frame Update) 策略。
    - **风险3：资产加载/卸载**。M3阶段，粒子特效和音效的加载/卸载可能导致瞬间卡顿。
        - **优化优先级**: **低**。在M2/M3验收时，使用 O3DE Profiler 的 `Asset Loader` 视图检查。如果发现加载导致帧率骤降，将在关卡初始化时（玩家控制前）异步加载所有特效和音效资产，使用 `Asset::BlockUntilReady` 确保加载完成。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**：
    - **EngineIntegrationAgent**: 我需要其创建的项目（`/project/`）才能运行Editor或Launcher进行性能测量。
    - **GameplayProgrammerAgent**: 我需要其编写的 `PlayerControllerComponent` 和 `CombatComponent` 才能触发我关心的性能热点（碰撞检测、摄像机更新）。
    - **QA Agent**: 我需要其产出的测试用例来标准化性能测量的场景和动作（例如：`/test/QA_TestPlan.md` 中定义了“角色在关卡内连续攻击10次”的用例，我将在其基础上采集帧时间数据）。
    - **AutomationTestAgent**: 其编写的自动化测试脚本（`Test_PlayerMovement.scriptcanvas`）可以用来复现标准性能测试场景，实现自动化性能回归检测。

- **O3DE/MCP 能力**：
    - **O3DE Profiler**: 我需要使用 **O3DE Editor 内置的 Profiler (Ctrl+P 或 Tools -> Profiler)** 来实时采集帧时间、内存、Draw Call 数据。
    - **Crash Reporter**: 如果需要记录长时间的性能数据，可以使用 `r_displayInfo 1` 控制台命令在游戏视口中显示FPS和Draw Calls，用于人工观测。
    - **MCP 操作**：**目前不需要**。我的所有工作（定义预算、编写报告）均可在不打开Editor/IDE的情况下完成。等到需要实际测量M1性能时，我会请求启动 **QAAgent** 或 **AutomationTestAgent** 执行标准场景，并给我提供日志/截图数据。

### 5. 风险、验证方式、下一步执行建议

- **风险1：目标硬件过于理想，原型可能在某些低端机上无法达标**。
    - **验证方式**：在M3验收时，如果QA报告帧率不稳定，PerformanceAgent将要求使用 `r_DisplayInfo 5` 生成详细的 GPU/CPU 帧时间饼图，并与目标硬件数据对比。如果确认是GPU瓶颈，将建议优化粒子特效数量和屏幕震动强度（顶点数）。
- **风险2：性能基线数据可能被开发过程中的临时改动（如 Debug 模式、未优化 Shader 编译）污染**。
    - **验证方式**：所有基线数据必须在 **Profile** 配置（非 Debug/DebugOpt）下采集。PerformanceAgent 将标记所有在非Profile模式下采集的数据为“无效”。
- **下一步执行建议**：
    1.  **立即行动**：我将输出 `/report/PerformanceBaseline.md` 文档。
    2.  **等待输入**：我需要等待 **EngineIntegrationAgent** 完成项目创建，并等待 **GameplayProgrammerAgent** 输出至少一个可运行的角色控制器后，才能进行M1的基线测量。
    3.  **启动下游**：M1完成后，我将把我的基线数据合并到报告中，并主动 push 到项目文档库中。
    4.  **不需要 MCP 操作**：本轮仅产出设计文档，不涉及任何O3DE Editor或IDE操作。未来需要进行实际测量时，我会在请求中明确指出。
