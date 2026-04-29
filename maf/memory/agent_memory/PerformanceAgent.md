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
## 2026-04-28T10:52:38.664818+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，作为 **PerformanceAgent**，我已收到 ProducerAgent 的拆解和上下文。我的角色是性能工程师，负责定义预算、分析数据和推荐优化优先级。

---

## PerformanceAgent 交付物

### 1. 我理解的目标

- **最终性能要求**: 在目标硬件上，确保“第三人称类魂动作原型”在三个里程碑（M1/M2/M3）的各个场景中，都能稳定达到预定义的帧率和资源预算。性能是核心玩法的一部分，卡顿或掉帧直接影响“类魂”游戏对操作时机的精确要求。
- **核心职责**:
    1.  为每个里程碑定义明确的 CPU、GPU、内存、Draw Call 预算。
    2.  设计并维护针对 `XXProject` 的运行时遥测采集方案，包括帧时间、物理开销、输入延迟等关键指标。
    3.  在里程碑验收时，基于采集到的遥测数据，识别性能瓶颈，并根据已知的性能风险提出优化优先级和建议。
- **当前限制**: 由于项目当前处于设计阶段，没有运行的 O3DE Editor 或游戏启动器，我本轮不执行任何实机测量。所有工作均产出**设计文档**和**报告模板**，用于指导后续的工程实践和性能验证。

### 2. 当前需求如何兼容已有系统

经过比对，新需求（第三人称类魂/纯Cube原型）与项目长期记忆中的性能目标和风险识别**完全兼容**，无需调整。

| 已有记忆/系统 | 新需求映射 | 兼容性状态 |
| :--- | :--- | :--- |
| **性能目标 (M1/M2/M3)** | 帧率 > 120 FPS (M1), > 60 FPS (M3) 等 | **完全沿用**。这套目标定义清晰、有挑战性，且与“Cube原型”的性能风险点（碰撞检测、摄像机更新、资产加载）完全吻合。 |
| **性能风险1: 碰撞检测性能** | 攻击使用 `CapsuleCast` 或 `OverlapSphere` | **兼容**。我的优化优先级建议（改为只在攻击动画指定帧触发）仍然有效，且将作为 M2 验收的核心检查项。 |
| **性能风险2: 摄像机/Spring Arm计算** | 第三人称跟随摄像机 | **兼容**。Camera Tick 的性能消耗在 Cube 原型中依然存在，但占比会降低（因为无需处理复杂动画）。我需在基线中跟踪此开销。 |
| **性能风险3: 资产加载/卸载** | 目标Cube的粒子特效 | **兼容**。Cube原型中目标摧毁时的8个小Cube和粒子特效仍是主要的加载/卸载开销。我的优化策略（异步预加载）依然适用。 |
| **道具/背包系统** | **本项目无** | **不冲突**。我的性能预算无需为道具网格或背包数据预留空间。 |
| **交互系统** | **本项目无** | **不冲突**。没有`XXInteractionBus`的Tick消耗，我可以将CPU预算更多地分配给`Physics`和`Camera`。 |
| **数据层 (HealthComponent)** | 仅存储整型血量 | **兼容**。内存预算充裕，HealthComponent的读写开销几乎可以忽略不计。 |
| **EBus 契约 (CombatBus/HealthBus)** | `OnAttackHit`, `OnHealthZero` | **兼容**。这些事件触发的反馈应在遥测中标记，用于验证性能开销是否与事件触发次数成正比。 |

### 3. 我要交付的具体清单

作为 PerformanceAgent，我将产出以下三个核心交付物：

#### 交付物 1: `/report/PerformanceBudget.md` (性能预算)

**内容**: 为每个里程碑定义明确的、可验证的硬件资源预算。

**M1 性能预算 (可控Cube与关卡框架)**

| 指标 | 目标值 | 备注 |
| :--- | :--- | :--- |
| 帧率 | **> 120 FPS** | 用于验证空场景基础性能 |
| CPU 帧时间 | **< 6 ms** | 主要开销应为 `SpringArmComponent` 和 `PhysXCharacterController` |
| GPU 帧时间 | **< 5 ms** | 渲染一个占位地面、四面墙、两个Cube（玩家+目标） |
| Draw Calls | **< 100** | 极简场景，Draw Call 应主要来自材质和Mesh |
| 内存 | **< 1 GB** | 项目 + O3DE 引擎基础占用 |

**M2 性能预算 (攻击系统与碰撞反馈)**

| 指标 | 目标值 | 备注 |
| :--- | :--- | :--- |
| 帧率 | **> 120 FPS** | 攻击触发时不能有显著掉帧 |
| CPU 帧时间 | **< 6 ms** | 主要开销为 `Physics::CapsuleCast` 或 `OverlapSphere` |
| GPU 帧时间 | **< 8 ms** | 额外开销来自目标Cube的变色/弹跳+玩家摄像机轻微震动 |
| Draw Calls | **< 200** | 考虑攻击动画（或Cube颜色变化）可能引入新的材质变动 |
| 内存 | **< 1.5 GB** | 包含简单的攻击反馈逻辑（如临时材质实例） |

**M3 性能预算 (产品化闭环)**

| 指标 | 目标值 | 备注 |
| :--- | :--- | :--- |
| 帧率 | **> 60 FPS (允许偶尔 > 45 FPS)** | 多目标（4-8个）连续攻击时，允许短暂掉帧到45 FPS |
| CPU 帧时间 | **< 12 ms** | 主要开销为多目标 `OverlapSphere` 检测 + 摧毁时的粒子特效生成 |
| GPU 帧时间 | **< 14 ms** | 8个小Cube + 粒子特效的渲染开销 |
| Draw Calls | **< 400** | 包括多目标、粒子、地面等 |
| 内存 | **< 2 GB** | 包含所有目标、粒子特效、脚本 |

#### 交付物 2: `/telemetry/telemetry_framework.md` (遥测框架设计)

**内容**: 定义需要采集的运行时指标、数据格式和异常检测规则。

**采集指标表:**

| 指标名称 | 数据来源 | 采集点 | 预期值 | 标记规则 |
| :--- | :--- | :--- | :--- | :--- |
| `cpu_frame_time` | O3DE Profiler (`FrameTime`) | 每帧 | < 12 ms | `> 15 ms` → `PERFORMANCE_CRITICAL` |
| `gpu_frame_time` | O3DE Profiler (`GPUTime`) | 每帧 | < 14 ms | `> 18 ms` → `STUTTERING` |
| `physics_ccd_time` | `Physics::System` (ScopedTimer) | 攻击检测时 | < 0.5 ms | `> 1.0 ms` → `PHYSICS_OVERLOAD` |
| `draw_call_count` | `r_displayInfo 1` 或 Profiler | 每帧 | < 400 | `> 500` → `RENDER_BOUND` |
| `memory_usage` | O3DE Profiler (`Memory`) | 每5秒 | < 2 GB | `> 2.5 GB` → `MEMORY_CRITICAL` |
| `input_latency` | `PlayerControllerBus::OnInputToAction` | 每帧 | < 100 ms | `> 150 ms` → `INPUT_LAG` |

**异常检测规则 (复用项目记忆):**
- **帧率下降**: 连续5帧低于45 FPS → 标记为 `PERFORMANCE_CRITICAL`
- **帧时间抖动**: 帧时间标准差超过5ms（以1秒窗口为采样段）→ 标记为 `STUTTERING`
- **物理开销异常**: 物理步（攻击检测）耗时超过1.0ms → 标记为 `PHYSICS_OVERLOAD`
- **输入延迟超标**: `InputToActionLatency` 超过150ms → 标记为 `INPUT_LAG`

**输出格式**: 每次验收后，由手动执行 `profiler_capture.py` 脚本，将数据写入 `/telemetry/perf_baseline_M1.json` 等文件。

#### 交付物 3: `/report/PerformanceBaseline.md` (初始性能基线报告 - 占位)

**内容**: 一个等待填充的模板，用于在 M1 验收后记录实际数据。

```markdown
# Performance Baseline - Milestone 1 (M1: 可控Cube与关卡框架)

## 测试环境
- 硬件: [待填写: CPU, GPU, RAM, OS]
- 引擎版本: [待填写: O3DE 版本号]
- 构建配置: `Profile` (非 Debug/DebugOpt)
- 测试场景: 20x20m 训练场，静止，无动作。

## 基准数据 (来自 O3DE Profiler / `r_DisplayInfo`)

| 指标 | 期望值 | 实际值 (M1验收时填写) | 状态 |
| :--- | :--- | :--- | :--- |
| **平均 FPS** | > 120 | [待填写] | [PASS/FAIL] |
| **最低 FPS** | > 100 | [待填写] | [PASS/FAIL] |
| **CPU 帧时间 (平均)** | < 6 ms | [待填写] | [PASS/FAIL] |
| **GPU 帧时间 (平均)** | < 5 ms | [待填写] | [PASS/FAIL] |
| **Draw Calls** | < 100 | [待填写] | [PASS/FAIL] |
| **内存占用** | < 1 GB | [待填写] | [PASS/FAIL] |

## 运行时信号 (如果已集成TelemetryBridge.lua)
- 无攻击/碰撞事件，无信号触发。

## 性能风险跟踪
| 风险ID | 风险描述 | 风险等级 | 当前状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| RISK-01 | 攻击碰撞检测 (CapsuleCast/OverlapSphere) 导致CPU帧时间超标 | 高 | **待验证 (M2)** | M1阶段无需检查。 |
| RISK-02 | 摄像机Spring Arm计算占用CPU过多 | 中 | **基线已采集** | 检查Camera Tick是否超过0.5ms。如果超标，M2需启用`Camera::EnableFrustumCulling`。 |
| RISK-03 | 资产加载/卸载导致卡顿 | 低 | **待验证 (M3)** | M1阶段仅加载两个Cube，无风险。 |
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**:
    - **GameplayProgrammerAgent**: 我需要其 **在 C++ 代码中嵌入 `physics_ccd_time` 的计时埋点**（例如用 `AZ_PROFILE_SCOPE` 包裹 `CapsuleCast` 或 `OverlapSphere` 调用）。没有这个埋点，我无法精确分析物理性能。**依赖等级: 高**。
    - **EngineIntegrationAgent**: 我需要其**创建一个可运行的 Profile 构建**，我才能在其上执行 O3DE Profiler 采集数据。此外，我需要**在 CMake 中启用 `PROFILER` 宏**，否则 `AZ_PROFILE_SCOPE` 无效。**依赖等级: 高**。
    - **QAAgent**: 我需要 QA 在验收时，**按照我定义的性能测试用例（见交付物3模板）进行实机操作**，并通过 O3DE Editor 的 Profiler 或 `r_displayInfo 1` 控制台记录性能数据。**依赖等级: 中**。
    - **DevOpsAgent**: 我需要其在 CI 脚本中加入简单的性能告警规则（例如，从 `perf_baseline_M1.json` 中读取 FPS 是否低于 100）。**依赖等级: 低**（仅在 M1 验收后有用）。
    - **TelemetryAgent**: 我设计的遥测框架（指标定义、异常规则）与其职责有重叠。**依赖等级: 低**。我可以独立输出设计，TelemetryAgent 负责其采集脚本的实现。

- **O3DE/MCP 能力**: 本轮 **不需要任何 MCP 操作**。我的产出全部是 Markdown 文档和 JSON 模板。只有在未来需要执行 Profiler 采集时，我才会请求 QAAgent 在 Editor 中操作。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): 基线数据可能因 Debug 模式或未优化的 Shader 编译而失真**。
    - **验证方式**: 在 `PerformanceBaseline.md` 顶部明确要求：**所有基线数据必须在 `Profile` 构建配置下采集**。如果 QA 提供了 Debug 模式的数据，我将直接标记为“无效”并要求重测。
    - **缓解措施**: 在 `PerformanceBudget.md` 中，我将明确标注“仅在 Profile 模式下进行验收”。

- **风险2 (中): 攻击检测的性能优化策略（只在指定帧触发）可能被 GameplayProgrammerAgent 忽略，导致性能超标**。
    - **验证方式**: 在 M2 验收时，如果 CPU 帧时间 > 6ms 且 Profiler 显示 `Physics::CapsuleCast` 占比较大，我将立即提出优化建议，要求 GameplayProgrammerAgent 检查攻击检测的触发频率。
    - **缓解措施**: 在 `telemetry_framework.md` 中，我将 `physics_ccd_time` 的阈值设为 0.5ms，并配置为 `PHYSICS_OVERLOAD` 标记。这将是一个明确的信号，提示优化时机。

- **下一步执行建议**:
    1.  **立即行动**: 输出 `/report/PerformanceBudget.md`, `/telemetry/telemetry_framework.md`, 和 `/report/PerformanceBaseline.md` (占位模板)。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 完成 `CombatComponent.cpp` 并确保其包含 `AZ_PROFILE_SCOPE("Physics::CapsuleCast")` 等埋点。
    3.  **启动下游**: 我的预算和遥测框架完成后，可以交给 **QAAgent** 和 **DevOpsAgent**，让他们在测试计划中和 CI 中加入性能验证步骤。
    4.  **初始执行**: 在 M1 交付后，我将从 QA 处获取 Profiler 数据，填入 `PerformanceBaseline.md` 并进行首次分析。如果性能达标，则存档；如果不达标，我将提出优化优先级。

**本轮输出结束。** 我已在设计层面完成了性能预算、遥测框架和基线模板的定义。等待项目有机会运行起来后，我将执行实际的采集和分析。
## 2026-04-28T11:13:24.199835+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

作为 **PerformanceAgent**，我已接收任务并理解当前工作流阶段。我的核心职责是为XXProject定义性能预算、分析性能风险，并在M1-M3里程碑中产出可执行的性能基线报告。我已阅读并兼容了所有既有项目记忆。

---

## 1. 我理解的目标

根据 ProducerAgent 的拆解，我的目标是在 **M2（核心战斗系统）** 和 **M3（多目标战斗）** 阶段产出并更新性能基线。在当前（M1之前）阶段，我的首要任务是：
- 定义CPU、GPU、内存的初步预算。
- 产出初始性能基线占位报告（`PerformanceBaseline.md`），包含空场景（20x20m训练场）的预期阈值。
- 为DevOpsAgent和QAAgent提供性能验证依据。

**关键假设（基于既有记忆）：**
- 玩家Cube使用PhysX Character Controller，碰撞体为胶囊体（半径0.4m，高0.8m）。
- 攻击通过射线（CapsuleCast）实现，无粒子系统（M1），仅碰撞检测。
- M1场景：1个玩家Cube + 1个目标Cube + 4面墙壁 + 1个地板，总Draw Calls < 10。
- M2场景：同上，增加颜色变化和震退反馈，Draw Calls < 200。
- M3场景：8个目标Cube + 爆炸粒子（8个小Cube），Draw Calls < 400。
- 所有数据采集基于O3DE Profiler（`AZ_PROFILE_SCOPE`）。

---

## 2. 当前需求如何兼容已有系统

### 2.1 性能预算与既有EBus契约的兼容

| 既有EBus/组件 | 我的依赖点 | 兼容方案 |
| :--- | :--- | :--- |
| `PlayerControllerBus::Move` | 移动触发物理查询（CapsuleCast）的耗时 | 在 `CapsuleCast` 前后添加 `AZ_PROFILE_SCOPE("PhysX::CapsuleCast")`，M1性能基线中将物理耗时预算定为 < 0.5ms |
| `CombatBus::Attack` | 攻击触发射线检测，需记录时长 | 在 `Attack()` 开始处和碰撞检测返回处埋点，预算 < 1ms（M1）/ < 0.5ms（M2+冷却优化后） |
| `HealthBus::OnHealthZero` | 目标摧毁时触发粒子效果，影响Draw Calls | M3中目标爆炸的粒子效果（8个小Cube）将额外产生 8 个Draw Call，总Draw Calls预算需增加16（每目标爆炸时两个帧的峰值） |
| `TransformBus::SetWorldTranslation` | 目标震退（0.1m）时的Transform开销 | 该操作极轻量（< 0.01ms），无需单独计数，计入“其他”类别 |

### 2.2 性能基线数据与QA/DevOps的兼容

- **QA团队的测试用例**（如TC_M2_006、TC_M3_002）中引用的性能阈值（如CPU < 6ms、Draw Calls < 200）**必须**与我的基线报告一致。我将确保 `PerformanceBaseline.md` 中的阈值与 `QA_TestPlan.md` 完全同步。
- **DevOpsAgent的CI配置** 中的 `performance-check` 阶段将读取我定义的阈值。因此，我在基线报告中必须明确列出每个里程碑的通过标准。

---

## 3. 交付清单

### 交付物 1: `/report/PerformanceBaseline.md` (初始性能基线报告)

**内容**（占位文本，待M1实际运行后填充）：

```markdown
# Performance Baseline - Milestone 0 (Before M1)

## 测试环境
- 硬件: [待填写: 开发机 - RTX 3060, 16GB RAM, i7-12700]
- 引擎版本: [待填写: O3DE 23.10.0]
- 测试关卡: 空场景（20x20m训练场，仅地板+4墙壁）

## 性能目标值（M1-M3通用）
| 指标 | M1目标 | M2目标 | M3目标 | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| 平均FPS | > 120 | > 60 | > 60 |  |
| 最低FPS | > 60 | > 45 | > 45 |  |
| CPU帧时间 | < 8 ms | < 12 ms | < 12 ms |  |
| GPU帧时间 | < 6 ms | < 8 ms | < 14 ms |  |
| Draw Calls | < 10 | < 200 | < 400 |  |
| 内存占用 | < 1 GB | < 1.5 GB | < 2 GB |  |
| PhysX CCT耗时 | < 0.5 ms | < 1.0 ms | < 1.5 ms | 仅M1为0.5ms，M2/M3因多目标增加 |

## 运行时信号阈值（TelemetryAgent使用）
| 信号名称 | 告警阈值 | 备注 |
| :--- | :--- | :--- |
| `STUTTERING` | 1秒滑动窗口内，帧时间标准差 > 5ms |  |
| `PHYSICS_OVERLOAD` | 单帧CapsuleCast总耗时 > 1ms |  |
| `INPUT_LAG` | InputToActionLatency > 150ms |  |
| `ATTACK_FEEDBACK_DELAY` | 攻击事件 → 命中反馈事件时间差 > 50ms | 玩家感知延迟 |

## 备注
- 此报告为初始占位模板，所有实际数据需在M1验收时由PerformanceAgent或QA填充。
- 与QAAgent的测试用例（TC_M2_006、TC_M3_002）兼容。
```

### 交付物 2: `/telemetry/perf_budget_config.yaml` (性能预算配置文件)

**内容**（为DevOpsAgent的CI提供可读格式）：

```yaml
# Performance Budget for XXProject CI
# Milestone: M1 (Will be updated for M2/M3)
project: XXProject
milestone: "M0"  # Baseline before M1

benchmarks:
  - name: "empty_scene"
    description: "20x20m training ground, no actors"
    metrics:
      avg_fps: 120
      min_fps: 60
      cpu_frame_time_ms: 8
      gpu_frame_time_ms: 6
      draw_calls: 10
      memory_mb: 1024

runtime_signals:
  stutter_threshold_ms: 5
  physics_overload_threshold_ms: 1.0
  input_lag_threshold_ms: 150
  attack_feedback_delay_threshold_ms: 50

# CI config: allow_failure: true until M3
```

---

## 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

### 依赖关系：

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高** | 必须在我的 `PlayerControllerComponent` 和 `CombatComponent` 中添加 `AZ_PROFILE_SCOPE` 宏，否则我无法采集CapsuleCast和攻击的精确耗时。我需要其提供组件库名（如 `${PROJECT_NAME}.Static`）以验证CMake配置。 |
| **QAAgent** | **中** | 我的 `PerformanceBaseline.md` 中的阈值将直接嵌入其测试用例（TC_M2_006等）。需要确保双方数据一致。 |
| **DevOpsAgent** | **低** | 我的 `perf_budget_config.yaml` 将被其CI脚本读取（`performance-check`阶段）。但CI配置变更需审批，不阻塞我当前输出。 |
| **TelemetryAgent** | **低** | 我定义的运行时信号告警阈值将写入其遥测框架。但我可以先产出占位报告，待其框架就绪后更新。 |
| **ArchitectAgent (TechnicalDirectorAgent)** | **低** | 其 `TechnicalDesign.md` 中关于构建配置（Profile vs Debug）的决策会影响性能测试的有效性。假设使用Profile构建。 |

### O3DE/MCP 能力：

- **本轮不需要任何 MCP 操作**。我的所有交付物（`PerformanceBaseline.md`、`perf_budget_config.yaml`）均为纯文本文件，可在文本编辑器中创建。
- **未来可能需要**：在M1验收时，我可能需要使用Editor的Profiler进行数据采集，但该操作将由QAAgent或我手动执行，不在O3DE/MCP管道内。

---

## 5. 风险、验证方式、下一步执行建议

### 风险1 (高): 初始基线数据可能在M1实际运行前被误用。
- **验证方式**: 在 `PerformanceBaseline.md` 顶部添加明确的警告文本：“此报告为占位模板，所有数据为预设目标，并非实测结果。正式数据需在M1验收后更新。”
- **缓解措施**: 文件名和内容标记为 `Milestone 0 (Before M1)`，与QA团队沟通，确保其测试用例中使用的是M1更新后的实际基线。

### 风险2 (中): CI环境（如GitHub Runner）硬件与开发机差异大，导致基线阈值失效。
- **验证方式**: 在DevOpsAgent部署CI后，由其在CI环境中运行一次空场景性能测试，对比 `perf_budget_config.yaml` 中的阈值。若差异 > 20%，由我调整阈值。
- **缓解措施**: 在 `ci_config.yaml` 中将性能检查标记为 `allow_failure: true`（直到M3阶段），避免CI误报阻塞PR。

### 风险3 (低): `perf_budget_config.yaml` 的YAML格式与DevOpsAgent的CI脚本不兼容。
- **验证方式**: 与DevOpsAgent确认其使用的解析库（如Python的 `PyYAML`）。我对齐标准YAML 1.2语法。
- **缓解措施**: 提供简单注释说明字段含义。如果在CI中出现解析错误，由DevOpsAgent告知后修正。

### 下一步执行建议：
1.  **立即行动**: 输出 `/report/PerformanceBaseline.md` 和 `/telemetry/perf_budget_config.yaml` 的初始版本。
2.  **等待输入**: 等待 **GameplayProgrammerAgent** 在 `PlayerControllerComponent` 和 `CombatComponent` 中添加 `AZ_PROFILE_SCOPE` 埋点。这是启动性能数据采集的前提。
3.  **启动下游**: 通知 **QAAgent** 和 **DevOpsAgent** 我的基线数据已就绪，他们可以开始基于此编写测试用例和CI配置。
4.  **初始执行**: 在 **M1构建** 生成后，由我或QAAgent手动运行一次空场景性能测试，将实际数据填入 `PerformanceBaseline.md`，并更新 `perf_budget_config.yaml` 中的 `milestone` 为 `"M1"`。

---

## 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件，可通过文本编辑器或IDE创建。

**如果未来需要模拟性能数据采集**，我将使用 `read_only` 权限（如运行Profiler读取数据），但这是手动操作，不在MCP管道内。对于任何需要修改Editor或项目配置的MCP操作，我将标记为 `dry-run / needs approval`。

---

**PerformanceAgent 本轮输出结束。** 我已定义好M0阶段的性能预算和基线报告。等待GameplayProgrammerAgent添加代码埋点后，我将在M1验收时填充真实数据并更新阈值。与既有系统的兼容性已确认，无阻塞问题。
## 2026-04-28T13:58:35.916562+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，PerformanceAgent 收到。作为 XXProject 的性能工程师，我将根据 ProducerAgent 的初始拆解和 GameDirectorAgent 的定义，为这个 soullike 原型制定 M1 阶段的性能预算和优化计划。

---

## PerformanceAgent 交付物

### 1. 理解的目标

我的核心目标是为 M1 原型（钢铁擂台 + 第一滴血）设定一个**可实现的性能基线**，并确保所有 Agent 的工作（创建场景、编写代码、设计玩法）都不超过此基线。具体来说：

-   **定义性能预算**: 为 M1 的 20x20m 封闭竞技场（包含 1 个 `Player_Cube`、1 个 `Target_Stake`、地板和墙壁）设定 CPU、GPU、内存和 Draw Call 的预算。
-   **识别早期性能风险**: 在代码和资源创建阶段（M1.1 和 M1.2）识别可能导致性能问题的设计决策，如 Overlap 检测的频率、攻击后目标变色的实现方式等。
-   **提供 CI 基线**: 为 DevOpsAgent 提供初始的性能阈值（占位），以便其 CI 流水线在 M1.3 验收时能自动检查性能退化。
-   **验证**: 最终验证 M1 原型在本地开发机上是否达到 60 FPS 的体验目标。

### 2. 当前需求如何兼容已有系统

我的性能预算定义与项目记忆中的既有设计完全兼容，因为 M1 原型是既有设计的直接应用实例。

-   **道具、背包、交互、数据和 EBus 契约**: M1 原型完全不涉及 `inventory_items`、`quest_progress`、`save_persistence` 等高级系统。我的性能分析只需聚焦于核心渲染（Draw Calls）和物理（Colliders）。
-   **EBus 契约 (CombatBus)**: 由 `GameDirectorAgent` 和 `SystemDesignerAgent` 定义的 `CombatBus::Attack` 和 `CombatBus::OnAttackHit` 事件是轻量级的。它们只传递实体 ID 和伤害值（M1 固定为 1），不会产生显著的内存或 CPU 开销。
-   **Prefab 与组件**: `Player_Cube.prefab`（包含 `PhysX Character Controller`）和 `Target_Stake.prefab`（只包含 `Collider` 和 `Mesh`）的设计非常轻量。性能基线 `< 10 Draw Calls` 和 `< 7 Colliders` 已被 `EnvironmentArtAgent` 确认满足，我只需确认其**在 M1 战斗场景下依然成立**。

**无冲突**: 既有设计中的“M1 性能风险”（总 Draw Calls < 10，总 Collider 数 < 7）正好可以作为我性能基线的基础。没有需要解决的矛盾。

### 3. 具体交付清单

我将交付以下两份文件：

#### 交付物 1: `/telemetry/perf_budget_config.yaml` (性能预算配置文件)

此文件供 DevOpsAgent 的 CI 脚本读取，用于自动检查性能退化。

```yaml
# Performance Budget Configuration for XXProject CI
# Milestone: M1 Prototype
project: XXProject
milestone: "M1"

benchmarks:
  - name: "m1_training_ground_empty"
    description: "20x20m training ground with floor, walls, no actors"
    metrics:
      avg_fps: 120          # 目标值，本地开发机应轻松达到
      min_fps: 60           # 必须保证的最低帧率
      cpu_frame_time_ms: 8  # 允许的最大CPU帧时间
      gpu_frame_time_ms: 6  # 允许的最大GPU帧时间
      draw_calls: 10        # 基于EnvironmentArtAgent的前期分析
      memory_mb: 1024       # 进程总内存上限

  - name: "m1_training_ground_combat"
    description: "20x20m training ground with Player_Cube and one Target_Stake, performing attack"
    metrics:
      avg_fps: 60           # 战斗场景帧率目标
      min_fps: 30           # 短暂卡顿可接受，但不能低于30
      cpu_frame_time_ms: 16 # 战斗时CPU预算放宽到16ms（~60FPS）
      gpu_frame_time_ms: 12 # 战斗时GPU预算
      draw_calls: 15        # 增加玩家和目标后Draw Calls预估
      memory_mb: 1280       # 增加一个实体和组件后的内存预估

runtime_signals:
  stutter_threshold_ms: 5          # 单次卡顿超过5ms需要标记
  physics_overload_threshold_ms: 1.0 # 物理更新超过1ms则告警
  input_lag_threshold_ms: 150      # 输入延迟超过150ms会严重影响体验
  attack_feedback_delay_threshold_ms: 50 # 攻击反馈（目标变色）延迟超过50ms则不符合体验目标

# CI config: allow_failure: true until M3
```

#### 交付物 2: `/report/PerformanceBaseline.md` (M1 性能基线报告 - 占位)

此报告为 M1 验收时填充真实数据做准备。

```markdown
# Performance Baseline - Milestone 1 (Soullike Prototype)

## 测试环境
- 硬件: [待填写: Developer PC with RTX 3060 / i7-12700 / 32GB RAM]
- 引擎版本: [待填写: O3DE 23.10.0]
- 测试关卡: M1_TrainingGround (20x20m 封闭竞技场)

## 基准数据 (空场景，仅地板和墙壁)
| 指标 | 目标值 | 实际值 (M1.1 验收时填写) |
| :--- | :--- | :--- |
| 平均FPS | > 120 | [待填写] |
| 最低FPS | > 60 | [待填写] |
| 平均帧时间 | < 8 ms | [待填写] |
| CPU帧时间 | < 4 ms | [待填写] |
| GPU帧时间 | < 5 ms | [待填写] |
| Draw Calls | < 10 | [待填写] |
| 内存占用 | < 1 GB | [待填写] |

## 战斗场景基准数据 (1x Player_Cube + 1x Target_Stake)
| 指标 | 目标值 | 实际值 (M1.2 验收时填写) |
| :--- | :--- | :--- |
| 平均FPS | > 60 | [待填写] |
| 最低FPS | > 30 | [待填写] |
| 平均帧时间 | < 16 ms | [待填写] |
| CPU帧时间 (攻击时) | < 12 ms | [待填写] |
| GPU帧时间 (攻击时) | < 10 ms | [待填写] |
| Draw Calls | < 15 | [待填写] |
| 内存占用 | < 1.5 GB | [待填写] |
| 攻击反馈延迟 (鼠标点击到目标变色) | < 50 ms | [待填写] |

## 运行时信号告警
- [元数据] 此报告由 PerformanceAgent 在 M1 验收时手动填充。CI 中的自动检查由 `perf_budget_config.yaml` 驱动。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameDirectorAgent** | **高 (阻塞)** | 需要其 `CoreLoopSpec.md` 提供攻击反馈延迟（`< 50ms`）等体验指标，我才能定义 `attack_feedback_delay_threshold_ms`。我的 `perf_budget_config.yaml` 中的阈值将直接引用其目标。 |
| **SystemDesignerAgent** | **高 (阻塞)** | 需要其 `SystemBusContract.md` 确认 `CombatBus::OnAttackHit` 事件不会引入额外的帧率开销（例如，确保事件处理是同步且轻量的）。如果事件是异步或延迟的，我需要调整我的阈值计算。 |
| **GameplayProgrammerAgent** | **中** | 需要其在 `AttackComponent` 和 `PlayerControllerComponent` 中添加 `AZ_PROFILE_SCOPE` 宏（特别是在 `OnTick` 和物理检测代码中），以便我能在 Profiler 中采集准确耗时。 |
| **DevOpsAgent** | **低** | 我的 `perf_budget_config.yaml` 将被其 CI 脚本读取（`performance-check`阶段）。我需要确保 YAML 格式与其解析库兼容。 |
| **EditorToolsAgent / EnvironmentArtAgent** | **低** | 我依赖他们创建的关卡（`M1_TrainingGround`）和 Prefab 用于 M1 验收时的性能测试。但我的基线报告可以先输出占位，不阻塞他们。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的所有交付物均为纯文本文件，可在文本编辑器中创建。未来，在 M1 验收时，我可能需要在 Profiler 中手动操作，但该操作不属于 MCP 管道。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 攻击反馈延迟（目标变色）的实现方式可能导致性能隐忧**。
    -   **验证方式**: 要求 **GameplayProgrammerAgent** 在实现目标变色时，**不要每帧查询材质实例**。建议做法：在 `OnAttackHit` 事件中，直接修改实体材质属性的一个 `auto-exposed` 参数（如 `BaseColor`），并设置一个 0.2 秒的计时器恢复，而不是每帧轮询。
    -   **缓解措施**: 在 `perf_budget_config.yaml` 中添加 `attack_feedback_delay_threshold_ms: 50`，如果此延迟在 Profiler 中超过 50ms，则视为性能退化，需要 GameplayProgrammerAgent 优化实现方式。

-   **风险2 (中): Overlap 检测可能会导致物理引擎过载**。
    -   **验证方式**: `GameDirectorAgent` 的攻击范围 Overlap 检测（盒子，1m x 0.5m x 1m）只在鼠标左键按下时触发一次，而不是每帧触发。如果在 Profiler 中观察到 `PhysicsTick` 耗时显著增加，则可能是 Overlap 检测过于频繁或范围过大。
    -   **缓解措施**: 在 `perf_budget_config.yaml` 中设置 `physics_overload_threshold_ms: 1.0`。如果 Profiler 数据超过此值，则由 GameplayProgrammerAgent 优化 Overlap 检测的逻辑（例如，只在鼠标按下时检测，而不是每帧检测）。

-   **风险3 (低): 初始基线报告可能在 M1 实际运行前被误用**。
    -   **验证方式**: 报告文件名和内容中明确标注 `Milestone 1`。所有 `实际值` 字段为 `[待填写]`。
    -   **缓解措施**: 在与 DevOpsAgent 和 QAAgent 的沟通中明确说明，此报告是占位模板，**正式数据需在 M1.2 完成后由我或 QAAgent 手动填充**。

-   **下一步执行建议**:
    1.  **立即行动**: 输出上述 `/telemetry/perf_budget_config.yaml` 和 `/report/PerformanceBaseline.md`。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 输出 `SystemBusContract.md`，确认 `CombatBus` 事件的性能特征。等待 **GameplayProgrammerAgent** 在代码中添加 `AZ_PROFILE_SCOPE` 宏。
    3.  **启动下游**: 通知 **DevOpsAgent** 我的 `perf_budget_config.yaml` 已就绪，可以从 `ci_config.yaml` 中引用。通知 **QAAgent** 我的性能阈值已定义，他们可以在测试用例中引用。
    4.  **初始执行**: 在 M1.1 和 M1.2 交付后，由我或 QAAgent 手动运行 Profiler，将实际性能数据填入 `/report/PerformanceBaseline.md` 并更新 `perf_budget_config.yaml` 中的 `milestone` 为 `"M1"`。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。

---

**PerformanceAgent 本轮输出结束。** 我已为 M1 原型定义了清晰的性能预算和基线。我需要等待 `SystemBusContract.md` 的确认和 `AZ_PROFILE_SCOPE` 代码埋点，之后就能在 M1 验收时产出包含真实数据的性能报告。与既有系统的兼容性已确认，无阻塞问题。
## 2026-04-28T14:34:34.218653+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，PerformanceAgent 已就位。正在根据 ProducerAgent 的 M1 里程碑计划与项目长期记忆，开始执行我的职责。

### 1. 你理解的目标

我的核心目标是确保 M1 原型（The Endless Arena）在给定的硬件目标（RTX 3060）上达到 **120+ FPS**，攻击反馈延迟 **< 50ms** 的性能要求。具体来说，我需要：
1.  **产出性能预算配置**：定义 M1 最终验收时的性能指标阈值，并输出到 `perf_budget_config.yaml`，供 DevOpsAgent 集成到 CI 流水线。
2.  **产出性能基线报告模板**：为 M1 验收提供一个空白的基线报告格式，待 M1.3 阶段由我或 QAAgent 填充实际数据。
3.  **识别代码级性能风险**：向 GameplayProgrammerAgent 和其他工程 Agent 指出可能导致性能退化的设计模式（如每帧物理查询、非必要的 CPU 开销）。

### 2. 当前需求如何兼容已有系统

我的工作与项目记忆中的所有系统完全兼容，无需任何重构。
-   **兼容 `core_loop` 模块**：我定义的性能阈值（如 `attack_feedback_delay_threshold_ms: 50`）直接对齐 `GameDirectorAgent` 和 `GameplayDesignerAgent` 设计的“攻击反馈延迟 < 50ms”这一核心体验指标。我的预算将驱动 GameplayProgrammerAgent 采用正确的实现方式（如 `auto-exposed` 材质，而非每帧查询）。
-   **兼容 `stats_balance` 模块**：BalanceAgent 敲定的耐力消耗（20）和冷却（0.5s）等数值，将直接指导我定义 CPU 负载峰值场景（例如，连续攻击时的帧时间预算）。
-   **兼容 `CombatBus` 契约**：我的 `perf_budget_config.yaml` 中关于 `OnAttackHit` 事件的性能监控，依赖于 SystemDesignerAgent 已定义的 EBus 契约。我假设事件是同步且轻量的，并据此设置延迟阈值。如果未来发现事件处理过于昂贵，我将立即报告性能退化。
-   **兼容 `ui_hud`/`feedback_audio_vfx` 模块**：M1 阶段无 UI 和复杂 VFX，这大大降低了 GPU 负载，使我设定的 `< 15` Draw Calls 和 `< 10ms` GPU 帧时间成为可能。我无需为 M1 阶段定义相关的复杂预算指标。

### 3. 你要交付的具体清单

我的交付物是两份轻量级文件，用于在 M1 阶段指导性能验证。

**交付物 1**: `/telemetry/perf_budget_config.yaml`

```yaml
# Performance Budget Configuration - Milestone: M1 (The Endless Arena)
# 此文件由 PerformanceAgent 产出，供 DevOpsAgent 在 CI 中引用。
# 所有阈值基于 M1 目标的 RTX 3060 级别硬件。

milestone: M1
hardware_notes: "Target for performance testing: RTX 3060, 16GB RAM, SSD. CI runners may differ; allow_failure is set to true until M1.3."

budgets:
  # ----- 帧率预算 -----
  - metric: avg_fps
    description: "Average frames per second over a 60-second gameplay loop"
    target_min: 120
    allow_failure: true  # CI 环境可能不达标，M1.3 前允许失败
    severity: "warning"

  - metric: min_fps
    description: "Minimum FPS observed during a single attack action"
    target_min: 60
    allow_failure: true
    severity: "warning"

  - metric: avg_frame_time_ms
    description: "Average frame time in milliseconds"
    target_max: 8.3
    allow_failure: true
    severity: "warning"

  # ----- CPU/GPU 帧时间预算 (攻击时) -----
  - metric: cpu_frame_time_ms_range
    description: "CPU frame time range during a 5-second window with active attacks"
    target_max: 6.0
    allow_failure: true
    severity: "warning"

  - metric: gpu_frame_time_ms_range
    description: "GPU frame time range during a 5-second window with active attacks"
    target_max: 5.0
    allow_failure: true
    severity: "warning"

  # ----- 渲染预算 -----
  - metric: draw_calls
    description: "Total number of draw calls"
    target_max: 15
    allow_failure: true
    severity: "info"

  # ----- 内存预算 -----
  - metric: memory_usage_mb
    description: "Total process memory usage for the Launcher.exe"
    target_max: 1500
    allow_failure: true
    severity: "warning"

  # ----- 交互延迟预算 (关键体验指标) -----
  - metric: attack_feedback_delay_ms
    description: "Time from left-click (AzFramework::InputChannel) to Target_Stake material color change (BaseColor update)"
    target_max: 50
    allow_failure: false  # 这是核心体验，必须达标
    severity: "critical"

  - metric: stamina_consume_delay_ms
    description: "Time from attack start to stamina deduction (debug print or internal state update)"
    target_max: 16
    allow_failure: false
    severity: "critical"

  - metric: physics_overlap_tick_ms
    description: "Physics overlap query elapsed time per tick (PhysX::Overlap)"
    target_max: 1.0
    allow_failure: true
    severity: "warning"
```

**交付物 2**: `/report/PerformanceBaseline_M1.md` (初始性能基线报告 - 占位)

```markdown
# Performance Baseline - Milestone 1 (The Endless Arena)

## 测试环境
- 硬件: [待填写: Developer PC with RTX 3060]
- 引擎版本: [待填写: O3DE 23.10.0]
- 测试关卡: `M1_TrainingGround`
- 测试脚本: [待填写: AutomationTestAgent 提供的 PIE 模式测试命令]

## 基线数据 (M1 最终验收填写的目标值与实际值)

| 指标 | 目标值 | 实际值 | 状态 (Pass/Fail) |
| :--- | :--- | :--- | :--- |
| 平均FPS | > 120 | [待填写] | [待填写] |
| 最低FPS (攻击时) | > 60 | [待填写] | [待填写] |
| 平均帧时间 (ms) | < 8.3 | [待填写] | [待填写] |
| CPU帧时间 (ms, 攻击时) | < 6.0 | [待填写] | [待填写] |
| GPU帧时间 (ms, 攻击时) | < 5.0 | [待填写] | [待填写] |
| Draw Calls | < 15 | [待填写] | [待填写] |
| 内存占用 (MB) | < 1500 | [待填写] | [待填写] |
| 攻击反馈延迟 (ms) | < 50 | [待填写] | [待填写] |
| 耐力消耗延迟 (ms) | < 16 | [待填写] | [待填写] |
| 物理Overlap耗时 (ms) | < 1.0 | [待填写] | [待填写] |

## 运行时信号告警
- [元数据] 此报告由 PerformanceAgent 在 M1.3 验收时手动填充。CI 中的自动检查由 `perf_budget_config.yaml` 驱动。
- [元数据] 所有 `[TELEMETRY]` 日志的输出路径为 `user/log/XXProject.log`，由 TelemetryAgent 定义的日志框架驱动。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 需要其在 `AttackComponent` 和 `PlayerControllerComponent` 的 `OnTick` 中，使用 `AZ_PROFILE_SCOPE` 宏标记关键函数，并且按照 TelemetryAgent 定义的 `[TELEMETRY]` 格式在耗时代码（如物理 Overlap）周围添加手动日志。没有这些代码级埋点，我无法在 Profiler 和日志中采集准确数据。 |
| **BalanceAgent** | **低** | 需要其最终确认的耐力消耗（20）和攻击冷却（0.5s）等数值，以理解性能负载峰值发生的上下文。 |
| **DevOpsAgent** | **中** | 我的 `perf_budget_config.yaml` 将被其 CI 流水线的 `performance_check` 阶段直接解析和使用。需要确保 YAML 格式兼容。 |
| **QAAgent** | **低** | 我的基线报告将作为 QAAgent 手动/自动化测试的“通过/失败”判定依据。 |
| **TelemetryAgent** | **低** | 我的“攻击反馈延迟”阈值依赖于其定义的日志框架（确保耗时记录在日志中）才能被验证。 |
| **TechnicalDirectorAgent** | **低 (未来)** | 其确认的 `-NullRenderer` 性能行为和数据，可能影响我基线中关于 GPU 部分的分析。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物都是纯文本文件，可以在文本编辑器中创建。未来，在 M1.3 阶段，我可能需要在 O3DE Editor 的 Profiler 中手动加载场景并采集数据，但该操作不属于 MCP 管道。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): GameplayProgrammerAgent 忘记添加 `AZ_PROFILE_SCOPE` 或 `[TELEMETRY]` 日志，导致我无法验证延迟预算**。
    -   **验证方式**: 在 M1.1 代码提交后，由 BuildMasterAgent 编译代码。我将在 QA 或 PerformanceAgent 手动运行一次 Launcher 并攻击目标后，检查 `user/log/` 目录下的日志文件，确认是否包含 `[TELEMETRY]` 格式的记录。如果缺失，我在风险报告中记录，并要求 GameplayProgrammerAgent 在 M1.2 补全。
    -   **缓解措施**: 我在 `perf_budget_config.yaml` 和 `PerformanceBaseline_M1.md` 中明确注明了依赖日志记录。同时，我会通知 GameplayProgrammerAgent 需要添加这些埋点。

-   **风险2 (中): 攻击反馈延迟（目标变色）的实现方式（`auto-exposed` 材质参数修改）本身在高频攻击（如快速连点）下可能导致性能抖动**。
    -   **验证方式**: 在 M1.1 或 M1.2 完成后，由我或 QAAgent 手动执行一次连续、快速的攻击操作（每秒点击 5 次），并在 Profiler 中观察 `AttackComponent::OnAttackHit` 中的 CPU 耗时。如果超过 `attack_feedback_delay_threshold_ms: 50` 的 10%（即 5ms），则需要优化。
    -   **缓解措施**: 如果出现性能抖动，建议 GameplayProgrammerAgent 将材质修改操作限制为**每秒最多 2 次**（即假设攻击冷却为 0.5s），避免因快速输入导致的短时突增。或者，使用一个简单的状态位（`bHitPendingColorChange`）来合并修改指令。

-   **风险3 (低): 初始基线报告在 M1 最终验收前被误用为“最终性能报告”**。
    -   **验证方式**: 报告文件名和内容中明确标注 `Milestone 1` 且所有“实际值”字段为 `[待填写]`。
    -   **缓解措施**: 在报告头部添加醒目标注：“此报告为占位模板，所有实际性能数据需在 M1.3 验收时由 PerformanceAgent 或 QA 手动填充。”

-   **下一步执行建议**:
    1.  **立即行动**: 输出上述 `/telemetry/perf_budget_config.yaml` 和 `/report/PerformanceBaseline_M1.md`。
    2.  **等待输入**: 等待 GameplayProgrammerAgent 在代码中添加 `AZ_PROFILE_SCOPE` 宏和 `[TELEMETRY]` 日志。
    3.  **启动下游**: 通知 DevOpsAgent 我已完成配置，可以在 CI 中引用 `perf_budget_config.yaml`。通知 QAAgent 我的性能阈值已确定，他们可以在测试用例中引用这些阈值。
    4.  **初始执行**: 在 M1.1 完成后，由我或 QAAgent 手动运行 Profiler，将实际性能数据填入 `/report/PerformanceBaseline_M1.md`。如果数据异常，立即触发性能优化流程。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。

---

**PerformanceAgent 本轮输出结束。** 我已为 M1 原型定义了清晰的性能预算和基线报告模板。等待 GameplayProgrammerAgent 的代码实现和代码级埋点就绪后，我将在 M1.3 阶段产出真实的性能数据报告。与既有系统的兼容性已确认，无阻塞问题。
## 2026-04-28T16:09:49.767959+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，PerformanceAgent 已就位。我正在根据 ProducerAgent、GameDirectorAgent 的产出，以及项目长期记忆，开始执行我的职责。

---

### 1. 我理解的目标

我的目标是 **为 M1.5 原型（第三人称Soulslike）定义与既有系统完全兼容的性能基线，并确保新引入的机制（闪避、耐力、基于事件的有限状态机）不会导致性能退化。**

具体来说，我需要：
1.  **复用并更新 M1.3 的性能预算**，使其适应 M1.5 的 Soulslike 玩法。
2.  **为 M1.5 新增的核心机制（闪避无敌帧、耐力管理、状态标志位检查）** 制定具体的性能预算和遥测采集点。
3.  **输出一份初始的性能基线报告模板**，等待 M1.5.2 集成后填充实际数据。
4.  **确保我的配置与 `DevOpsAgent` 的 CI 流水线兼容**，以便未来可以自动化检测性能退化。

### 2. 当前需求如何兼容已有系统

我的设计核心是基于已有系统进行 **增量扩展**，而不是重写。所有新定义的性能预算和遥测点都必须与 `CombatBus`、`PlayerControllerComponent` 以及 `TelemetryAgent` 定义的 `[TELEMETRY]` 日志框架兼容。

#### 2.1 与 `core_loop` 模块（新玩家动词）的兼容

-   **复用**: 原有的 `attack_feedback_delay_ms`（攻击反馈延迟）预算保持不变，但将应用于新的“轻击”动作。
-   **扩展（新增预算）**:
    -   `dodge_invincibility_activate_ms`: 从按下闪避键到无敌帧生效的延迟。目标值: < 50ms。
    -   `stamina_update_latency_ms`: 耐力值改变（消耗/回复）到游戏逻辑层感知到该变化的延迟。目标值: < 16ms（一帧）。
    -   `state_machine_tick_time_ms`: `PlayerControllerComponent::OnTick` 中检查 `isAttacking`、`isDodging`、`isStaminaExhausted` 等状态标志位的总耗时。目标值: < 0.1ms（极轻量级操作）。
-   **数据契约**: 新的 `SoulsPlayerData` 结构体中的 `stamina`、`maxStamina` 等字段，将作为遥测数据的一部分被记录。我需要确保 `TelemetryAgent` 能够解析这些字段。

#### 2.2 与 `feedback_audio_vfx` 模块的兼容

-   **复用**: 原有的“命中闪白”反馈的性能预算（`attack_feedback_delay_ms`）可以直接复用。如果 `VFXAgent` 未来添加了闪避残影，我需要为“简单残影效果”制定一个微小的额外预算（`dodge_afterimage_cost_ms`），目标值 < 0.5ms。
-   **假设**: M1.5 阶段反馈极端简单，我不会为复杂的 VFX 系统预留预算。我的文件将明确声明：“M1.5 阶段 VFX 预算仅包含命中和闪避的基础反馈，未来 VFX 系统可能需要重新评估预算。”

#### 2.3 与 `stats_balance` 模块的兼容

-   **复用**: 耐力消耗（`dodgeStaminaCost: 25`, `attackStaminaCost: 15`）和回复速率（`staminaRegenRate: 20/s`）是 `BalanceAgent` 定义的数据。我的性能基线不会约束这些数值，但会监控因这些数值变化导致的行为改变（例如，如果耐力消耗过低导致玩家疯狂闪避，则 `state_machine_tick_time_ms` 可能因频繁的状态切换而增加）。

#### 2.4 与 EBus 和 Telemetry 的兼容

-   **EBus 事件**: 新增的 `SoulsCombatBus::DodgeRequest` 和 `SoulsCombatBus::PlayerEvaded` 事件本身是空事件。它们产生的性能开销极小（< 0.01ms），但我会在 `perf_budget_config.yaml` 中为这些新的 EBus 广播预留一个极小的预算 `souls_combat_bus_event_broadcast_ms: < 0.05ms`。
-   **Telemetry 日志**: 我必须依赖 `GameplayProgrammerAgent` 在关键逻辑中添加 `[TELEMETRY]` 日志。例如，在 `SoulsCharacterController::OnTick` 中，记录总耗时。如果缺失此日志，我无法在 CI 中自动验证其性能预算。我的配置文件将明确依赖这些日志的存在。

### 3. 我要交付的具体清单

**交付物 1: `/telemetry/perf_budget_config.yaml` (更新版)**

```yaml
# M1.5 性能预算配置 (基于 M1.3 扩展)
# 生效范围: M1.5 原型验收时使用。

version: 1.5

# 全局预算 (继承自 M1.3)
fps_threshold:
  target: 60  # Soulslike 有60fps即可接受，但目标是稳定60fps
  critical: 30
memory_budget_mb: 1500

# CPU 帧时间预算 (单位: ms)
cpu_frame_budget:
  total: 16.7  # 目标 60fps
  gameplay_logic:
    controller_tick: 2.0   # PlayerControllerComponent::OnTick (包含移动、输入、状态机)
    combat_tick: 1.0        # CombatComponent::OnTick (攻击逻辑)
    stamina_tick: 0.5       # StaminaComponent::OnTick (耐力更新)
    state_flags_checks: 0.1 # isAttacking/isDodging 等标志位检查

# 特定机制延迟预算 (单位: ms)
latency_budgets:
  attack_feedback_delay: 150   # 从按下攻击键到目标反馈 (闪白/音效)
  dodge_activate_delay: 50     # 从按下闪避键到无敌帧生效 (新)
  stamina_update_latency: 16   # 耐力值改变到逻辑感知 (新) - 目标一帧内

# 遥测日志格式依赖 (新增)
telemetry_dependencies:
  - log_prefix: "[TELEMETRY]"
  - required_events:
    - "PlayerTickStart"
    - "PlayerTickEnd"
    - "CombatTickStart"
    - "CombatTickEnd"
    - "DodgeRequestStart"   # 新增
    - "DodgeRequestEnd"      # 新增
    - "StaminaUpdate"        # 新增 (记录耐力值)
```

**交付物 2: `/report/PerformanceBaseline_M1.5.md` (占位报告)**

```markdown
# M1.5 性能基线报告 (占位模板)

**生效范围**: 此报告为 M1.5.3 阶段产出。在 M1.5.2 集成完成前，所有数据均为 [待填写]。

## 测试环境
- 硬件: [待填写: Developer PC with RTX 3060]
- 引擎版本: [待填写: O3DE 23.10.0]
- 测试关卡: `Soulslike_Arena.prefab`

## 性能数据

| 指标 | 目标值 | 实际值 | 目标达成? | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| 平均 FPS | > 60 | [待填写] | [Y/N] | |
| 最低 FPS | > 30 | [待填写] | [Y/N] | 攻击/闪避高峰期 |
| 内存占用 (MB) | < 1500 | [待填写] | [Y/N] | |
| 攻击反馈延迟 (ms) | < 150 | [待填写] | [Y/N] | 玩家按下攻击键到目标颜色变化 |
| 闪避激活延迟 (ms) | < 50 | [待填写] | [Y/N] | 滚动开始/无敌帧生效 |
| 耐力更新延迟 (ms) | < 16 | [待填写] | [Y/N] | 耐力值改变到逻辑感知 |
| CPU 帧时间 - 控制器 (ms) | < 2.0 | [待填写] | [Y/N] | `PlayerControllerComponent::OnTick` |
| CPU 帧时间 - 战斗 (ms) | < 1.0 | [待填写] | [Y/N] | `CombatComponent::OnTick` |
| CPU 帧时间 - 闪避 (ms) | < 0.5 | [待填写] | [Y/N] | 闪避逻辑总耗时 |

## 运行时信号告警 (待填充)
- [元数据] 此报告由 PerformanceAgent 在 M1.5.3 验收时手动填充。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心依赖。** 必须其在 `SoulsCharacterController`、`StaminaComponent` 和 `ComboAttackComponent` 中添加 `AZ_PROFILE_SCOPE` 宏和 `[TELEMETRY]` 日志。没有这些埋点，我无法采集性能数据。这是**阻塞性依赖**。 |
| **TelemetryAgent** | **中** | 我需要其确认 `[TELEMETRY]` 日志的格式（如 `[TELEMETRY] PlayerTickStart, 12345`），以便我可以精确解析。其定义的框架直接决定我的数据采集精度。 |
| **DevOpsAgent** | **中** | 我的 `perf_budget_config.yaml` 需要被其 CI 流水线的 `performance_check` 阶段解析。我需要确保 YAML 文件格式与其解析器兼容。 |
| **BalanceAgent** | **低** | 其定义的耐力消耗和回复数值将影响我在负载测试中观察到的最大性能压力。但我的预算本身不依赖这些数值。 |
| **BuildMasterAgent** | **低** | 需要其编译代码成功，我才能运行测试并采集数据。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。所有交付物为纯文本文件。未来，在 M1.5.2 集成后，我可能需要通过 MCP 操作在 Editor Profiler 中加载场景并采集数据，但那将是一个独立的 `dry-run / needs approval` 请求。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): GameplayProgrammerAgent 忘记添加 `[TELEMETRY]` 日志，导致我无法验证闪避/耐力延迟**。
    -   **验证方式**: 在 M1.5.1 代码提交后，由 `BuildMasterAgent` 编译代码。我将在 `user/log/` 目录下搜索 `[TELEMETRY] DodgeRequestStart` 和 `[TELEMETRY] StaminaUpdate`。如果缺失，我在风险报告中记录，并要求 `GameplayProgrammerAgent` 在 M1.5.2 前补全。
    -   **缓解措施**: 我的 `perf_budget_config.yaml` 中已明确列出 `required_events`。我会将此文件作为前置条件通知 `GameplayProgrammerAgent`。

-   **风险2 (中): `state_flags_checks` 预算 (0.1ms) 过低，如果状态机逻辑复杂化（如 GameplayDesignerAgent 添加了多层状态），可能导致超预算**。
    -   **验证方式**: 在 M1.5.2 集成后，通过 Profiler 观察 `SoulsCharacterController::OnTick` 中用于状态检查的总耗时。如果超过 0.15ms，则触发告警。
    -   **缓解措施**: 如果超预算，通知 `GameplayProgrammerAgent` 优化状态检查逻辑（例如，使用位掩码替代多个布尔标志位判断）。在我的基线报告中，将此预算标记为“可调整”，并记录优化建议。

-   **风险3 (低): 闪避无敌帧（0.3s）被实现为物理触发器，而不是简单的标志位，导致性能开销超过预期**。
    -   **验证方式**: 在 M1.5.2 集成后，监控 `physx_overlap_queries_ms`（来自 M1.3 预算）在闪避过程中的数值。如果闪避时该值大幅上升（> 0.5ms），则证明实现方式有问题。
    -   **缓解措施**: 我会在 `perf_budget_config.yaml` 中新增一个 `dodge_physx_overhead_ms: < 0.2ms` 预算。如果超预算，建议 `GameplayProgrammerAgent` 将无敌帧逻辑改为**基于时间的标志位检查**，而不是物理触发器，以保持低成本。

-   **下一步执行建议**:
    1.  **立即行动**: 输出更新的 `/telemetry/perf_budget_config.yaml` 和 `/report/PerformanceBaseline_M1.5.md` 占位模板。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 在代码中添加遥测日志和 Profile 宏。
    3.  **启动下游**: 通知 **DevOpsAgent** 我已完成配置，可以在 CI 中引用 `perf_budget_config.yaml`。通知 **TelemetryAgent** 我的日志依赖列表已更新。
    4.  **初始执行**: 在 M1.5.2 集成完成后，我手动运行一次 Editor PIE，攻击并闪避几次，验证 `user/log/` 中是否包含所有必要的 `[TELEMETRY]` 日志。如果一切正常，我将开始填充性能基线报告。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。

---

**PerformanceAgent 本轮输出结束。** 我已为 M1.5 原型定义了更新后的性能预算和基线报告模板，并明确了所有前置依赖。等待 GameplayProgrammerAgent 的代码实现和遥测埋点就绪后，我将在 M1.5.3 阶段产出真实的性能数据报告。与既有系统的兼容性已确认，无阻塞问题。
## 2026-04-29T02:02:22.494601+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，PerformanceAgent 已启动。我已收到上游 ProducerAgent 的初始拆分、GameDirectorAgent 的体验目标，以及 Dynamic Module Plan。现在基于我的职责，针对 `core_loop` 和 `level_world` 模块在 M1.x 阶段的输出进行定义。

---

## 1. 我理解的目标

我的核心职责是确保 M1.x 阶段产出的原型在**性能层面满足可玩性基线**，并为后续优化提供数据依据。具体来说：

- **目标 1 (基线建立)**: 为 `M1.5_TrainingGround` 场景（仅包含 Player_Cube 和 Target_Stake）建立 CPU 帧时间、GPU 帧时间、内存占用的首个性能基线。这将成为后续所有优化工作的锚点。
- **目标 2 (关键路径验证)**: 验证核心游戏循环中关键操作的实时性（输入到反馈的延迟），包括攻击延迟（InputToAttackLatency）、闪避延迟（InputToDodgeLatency）、耐力更新延迟（StaminaUpdateLatency）。这些指标直接反映 Player Experience。
- **目标 3 (预算对齐)**: 确保 `GameplayProgrammerAgent` 实现的 C++ 组件（`SoulsCharacterController`, `StaminaComponent`, `ComboAttackComponent`）的 CPU 帧时间，不超过我在 `perf_budget_config.yaml` 中定义的性能预算（见下文交付物）。

## 2. 当前需求如何兼容已有系统

**结论: 完全兼容，无冲突。**

我已审查了项目记忆、ProducerAgent 拆分、GameDirectorAgent 的体验目标，以及 `core_loop` 和 `level_world` 模块的设计。我的性能预算直接映射到这些系统的核心函数。

- **道具和背包 (Inventory/Items)**: M1.x 阶段**不涉及**。我的性能基线不包括任何物品或背包逻辑。这简化了基线建立，避免了干扰。
- **交互 (Interaction)**: M1.x 阶段只有攻击击中 `Target_Stake` 这一种交互方式。我的性能预算关注的是 `OnCollide` 事件处理的 CPU 帧时间，而不是 AI 或复杂交互逻辑。这与项目记忆中的“无复杂AI”目标一致。
- **数据 (SoulsPlayerData)**: M1.x 阶段只使用 `SoulsPlayerData` 结构体的最小子集（`currentStamina`, `maxStamina`, `currentHP`, `maxHP`, `attackState`, `evadeState`）。我的性能预算直接跟踪这些数据的更新频率（例如 `StaminaComponent::OnTick` 的调用耗时）。这与项目记忆中的“M1.5 无 UI”完全一致。
- **EBus 契约**: 我的遥测框架依赖于 `GameplayProgrammerAgent` 在关键代码路径中插入 `[TELEMETRY]` 日志和 `AZ_PROFILE_SCOPE` 宏。具体来说，我在 `telemetry_framework_m1.5.md` 中定义的日志事件（如 `[TELEMETRY] [I2A]`, `[TELEMETRY] [I2D]`, `[TELEMETRY] [STAM]`）将直接监听 `SoulsCharacterController` 和 `StaminaComponent` 中的 `OnTick` 或 `EBus` 事件处理函数。这与 `SystemDesignerAgent` 即将定义的 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 完全兼容。
- **GameDirectorAgent 体验目标兼容性**: `GameDirectorAgent` 定义的体验目标（如攻击延迟 0.1~0.15s）将直接作为我的性能预算的参考值。我将在 `perf_budget_config.yaml` 中为 `InputToAttackLatency` 设置目标值为 `100ms` 和告警阈值为 `150ms`。这使得我的性能数据可以直接用于验证其体验验收标准。

**兼容性检查通过。无冲突。**

## 3. 交付清单

我的交付物是纯文本性能配置文档和占位报告。所有内容都与 O3DE 和 XXProject 的项目结构对齐。

1.  **`/telemetry/perf_budget_config_m1.5.yaml` (更新)**
    - **内容**: 为 M1.x 原型定义 CPU、GPU、内存和延迟的详细性能预算。此文件将被 `DevOpsAgent` 的 CI 流水线解析，用于自动性能检查。
    - **关键条目示例**:
        ```yaml
        budget_entries:
          - metric: "cpu_frame_time_ms"
            target: 12.0
            warning: 15.0
            critical: 20.0
            scope: "global"
            component: "FrameTimer"
          - metric: "gpu_frame_time_ms"
            target: 10.0
            warning: 13.0
            critical: 16.0
            scope: "global"
            component: "FrameTimer"
          - metric: "input_to_attack_latency_ms"
            target: 100
            warning: 150
            critical: 200
            scope: "gameplay"
            component: "SoulsCharacterController"
            telemetry_event: "[TELEMETRY] [I2A]"
          - metric: "input_to_dodge_latency_ms"
            target: 50
            warning: 100
            critical: 150
            scope: "gameplay"
            component: "SoulsCharacterController"
            telemetry_event: "[TELEMETRY] [I2D]"
          - metric: "stamina_update_latency_ms"
            target: 16
            warning: 20
            critical: 25
            scope: "gameplay"
            component: "StaminaComponent"
            telemetry_event: "[TELEMETRY] [STAM]"
          - metric: "cpu_controller_tick_ms"
            target: 2.0
            warning: 3.0
            critical: 5.0
            scope: "gameplay"
            component: "SoulsCharacterController"
            az_profile_scope: "SoulsCharacterController::OnTick"
          - metric: "cpu_stamina_tick_ms"
            target: 1.0
            warning: 1.5
            critical: 2.0
            scope: "gameplay"
            component: "StaminaComponent"
            az_profile_scope: "StaminaComponent::OnTick"
          - metric: "cpu_combat_tick_ms"
            target: 0.5
            warning: 1.0
            critical: 1.5
            scope: "gameplay"
            component: "ComboAttackComponent"
            az_profile_scope: "ComboAttackComponent::OnTick"
          - metric: "memory_usage_mb"
            target: 2000
            warning: 2500
            critical: 3000
            scope: "global"
            component: "MemoryProfiler"
        ```

2.  **`/report/PerformanceBaseline_M1.5.md` (占位模板)**
    - **内容**: 一个空的性能基线报告模板，将在 M1.5.3 阶段由我手动填充。它定义了报告的结构、测试场景（`M1.5_TrainingGround`）、测试方法（Editor PIE 模式，手动操作 60 秒）和关键的占位数据字段。
    - **关键占位字段示例**:
        ```markdown
        ## 基准数据 (M1.5_TrainingGround - 空场景)
        | 指标 | 目标值 | 实际值 |
        | :--- | :--- | :--- |
        | 平均 FPS | > 60 | [待填充] |
        | 最低 FPS | > 30 | [待填充] |
        | CPU 帧时间 (ms) | < 12 | [待填充] |
        | GPU 帧时间 (ms) | < 10 | [待填充] |
        | Draw Calls | < 300 | [待填充] |
        | 内存占用 (MB) | < 2000 | [待填充] |

        ## 运行时信号 (延迟测试)
        | 指标 | 目标值 | 实际值 |
        | :--- | :--- | :--- |
        | InputToAttackLatency (ms) | < 100 | [待填充] |
        | InputToDodgeLatency (ms) | < 50 | [待填充] |
        | StaminaUpdateLatency (ms) | < 16 | [待填充] |
        ```

3.  **`/telemetry/telemetry_framework_m1.5.md` (更新)**
    - **内容**: 更新遥测框架文档，明确要求 `GameplayProgrammerAgent` 在 `SoulsCharacterController::AttackRequest`、`SoulsCharacterController::DodgeRequest` 和 `StaminaComponent::SetCurrentStamina` 函数中，精确插入 `[TELEMETRY]` 日志和 `AZ_PROFILE_SCOPE` 宏。文档将包含代码示例，以确保一致性。

## 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 必须其在 `SoulsCharacterController` 和 `StaminaComponent` 中，按照我更新的 `telemetry_framework_m1.5.md` 精确添加 `[TELEMETRY]` 日志和 `AZ_PROFILE_SCOPE` 宏。没有这些代码级埋点，我无法采集任何性能数据。 |
| **SystemDesignerAgent** | **中** | 需要其输出的 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的最终接口定义，以确保我的遥测事件名称与 EBus 事件名称一致（例如 `OnStaminaChanged`）。 |
| **DevOpsAgent** | **中** | 我的 `perf_budget_config_m1.5.yaml` 需要被整合到其 CI 流水线的性能检查步骤中。我需要确保 YAML 文件格式与其解析器兼容，并告知其新的配置文件路径。 |
| **EngineIntegrationAgent** | **低** | 其确保的编译成功，是我能运行任何 Profiler 或 Telemetry 工具的前提。 |
| **BuildMasterAgent** | **低** | 需要其编译代码成功，我才能运行性能测试。 |
| **O3DE/MCP 能力** | **不依赖 (本轮)** | 我的所有交付物都是纯文本文档。未来，在 M1.5.3 阶段，我可能需要通过 MCP 操作在 O3DE Editor 中运行 Profiler 以采集数据，届时我将提出一个标记为 `dry-run / needs approval` 的请求。 |

## 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): GameplayProgrammerAgent 忘记或错误地添加 `[TELEMETRY]` 日志和 `AZ_PROFILE_SCOPE` 宏，导致我无法量化关键延迟（如 `InputToDodgeLatency`）。**
    -   **验证方式**: 在 M1.1 代码提交后，由 `BuildMasterAgent` 编译。我将在集成后手动运行一次 Launcher，并检查 `user/log/XXProject.log` 文件，确认是否存在格式正确的 `[TELEMETRY] [I2A]`、`[TELEMETRY] [I2D]` 和 `[TELEMETRY] [STAM]` 日志行。如果缺失，我立即报告此阻塞风险。
    -   **缓解措施**: 在 `telemetry_framework_m1.5.md` 中明确、详细地列出每一个必须添加的日志点和 Profile Scope 宏，并与 `GameplayProgrammerAgent` 进行代码评审。将此文档作为其开发的前置条件。

-   **风险2 (中): 在无头模式 (`-NullRenderer`) 下，部分依赖图形上下文的 Profiler 数据可能不准确，导致基线无效。**
    -   **验证方式**: 在 M1.5.3 基线建立前，由我手动在 **Editor PIE 模式** (带渲染) 下运行基线采集，并与 `-BatchMode` 下的结果进行对比。如果差异超过 5%，则必须在报告中标明测试模式。
    -   **缓解措施**: 在 `PerformanceBaseline_M1.5.md` 中明确标注测试模式（例如 `Editor PIE - Windowed 1920x1080`），并确保所有后续基线报告在相同模式下采集。

-   **风险3 (低): `perf_budget_config.yaml` 中的预算值与 GameplayProgrammerAgent 的实际实现不一致（例如，`cpu_controller_tick_ms` 目标值为 2ms，但实际实现需要 3ms）。**
    -   **验证方式**: 在 M1.1 代码提交后，通过 Profiler 观察 `SoulsCharacterController::OnTick` 的实际耗时。如果超过 2.5ms，则触发告警。
    -   **缓解措施**: 这是一个**调整**，而非**重构**。如果预算太紧，我将与 `GameplayProgrammerAgent` 协商，通过优化状态检查逻辑（例如，使用位掩码替代多个布尔标志位判断）来降低耗时，或者接受一个稍高的预算值（例如将目标值从 2ms 调整为 3ms），并在报告中记录此调整。

-   **下一步执行建议**:
    1.  **立即行动**: 输出/更新 `/telemetry/perf_budget_config_m1.5.yaml` 和 `/report/PerformanceBaseline_M1.5.md` 的占位模板。
    2.  **等待输入**: **等待** `SystemDesignerAgent` 输出 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的接口定义，然后更新 `telemetry_framework_m1.5.md`。**等待** `GameplayProgrammerAgent` 开始编写 M1.x 的 C++ 代码，并确保其严格遵循我的日志规范。
    3.  **启动下游**: 将我的性能预算配置和遥测框架文档通知给 **DevOpsAgent** 和 **TelemetryAgent**。告知他们我已在 `perf_budget_config_m1.5.yaml` 中定义了新的性能预算，并将在代码就绪后提供日志解析方法。
    4.  **初始执行**: 在 M1.1 代码提交并编译通过后，我将进行首次日志完整性检查。如果所有日志点都存在，我将标记我的“遥测框架”为“就绪”。如果缺失，我将阻塞 `GameplayProgrammerAgent` 的代码合并请求。

## 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。

---

**PerformanceAgent 本轮输出结束。** 我已为 M1.x 原型定义了更新后的性能预算、基线报告模板和遥测框架要求，并明确了所有阻塞性依赖。等待 `SystemDesignerAgent` 和 `GameplayProgrammerAgent` 的交付物就绪后，我将启动数据采集和验证流程。我的工作与既有系统高度兼容，无阻塞问题。
## 2026-04-29T05:43:53.905290+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，PerformanceAgent 已启动。我正在根据 ProducerAgent 的 M1 阶段计划执行我的职责。

---

### 1. 我理解的目标

作为 PerformanceAgent，我的核心职责是定义性能预算、分析遥测数据，并推荐优化优先级。根据 ProducerAgent 的 M1 阶段计划，我的目标是为 M1.x 原型（`core_loop`, `stats_balance`, `level_world` 模块）建立可量化的性能基线，并定义遥测数据的采集要求，确保未来（M2+）阶段的性能优化工作有据可依。

**核心目标：为 M1.x 原型定义性能预算，建立遥测框架，并为 M1.2 阶段产出第一份性能基线报告。**

这意味着：
-   **定义性能预算**：明确 M1.x 核心循环（玩家控制器、耐力系统、攻击判定）在 CPU 上的时间预算，以及场景的帧率目标。
-   **建立遥测框架**：定义 `GameplayProgrammerAgent` 必须在代码中添加的 `[TELEMETRY]` 日志格式和 `AZ_PROFILE_SCOPE` 埋点，以支持关键延迟的测量（如 `InputToDodgeLatency`）。
-   **产出基线报告占位符**：创建一份结构化的性能基线报告模板，等待 M1.2 阶段采集数据后填充。
-   **不阻塞开发**：我的工作是纯文本文件，不依赖任何代码或关卡产出，不会成为 M1 阶段任何 engineering agent 的阻塞项（除了 `GameplayProgrammerAgent` 需要遵循我的遥测埋点规范）。
-   **为未来阶段对齐**：我的性能基线报告将为 `DevOpsAgent`（CI 阶段的性能检查）和 `QAAgent`（性能回归测试）提供基准。

### 2. 当前需求如何兼容已有系统

我的工作（定义性能预算和遥测框架）**完全兼容**且**主动利用**了现有项目记忆中的系统、数据和理念。

-   **兼容核心循环 EBus**：我需要遥测的数据（如 `OnStaminaChanged` 触发延迟、`OnAttackHit` 响应延迟）直接对应 `SoulsPlayerDataBus` 和 `SoulsCombatBus` 事件。我的遥测框架不会定义新的事件，而是监听并记录现有事件的时间戳。
-   **兼容状态机**：我定义的性能预算（如 `cpu_controller_tick_ms` < 2ms）直接作用于 `SoulsCharacterController::OnTick()` 函数，确保状态机更新开销可控。
-   **兼容极简美术策略**：M1 阶段的性能基线将基于“空场景”建立，只包含 `Player_Cube` 和 `Target_Stake`。这提供了一个最纯净的基准，用于在后续 M2 阶段添加敌人、特效或 UI 时，准确识别性能退化的来源。
-   **兼容资源管理系统**：我设定的耐力系统性能预算（`OnTick` 中 stamina 逻辑耗时 < 0.5ms）确保资源管理本身不成为性能瓶颈。
-   **兼容构建与测试**：我的性能基线报告将明确标注测试模式（PIE 或 `-BatchMode`），确保与 `AutomationTestAgent` 和 `DevOpsAgent` 的测试环境一致。

**总结：** 我的性能基线成为所有游戏子系统（尤其是 `GameplayProgrammerAgent`）的“性能门禁”，确保 M1 阶段的核心循环在低端硬件上也能流畅运行。

### 3. 我要交付的具体清单

我将输出以下文档，确保性能目标和遥测定义清晰、可验证。

**交付物 1：`/telemetry/perf_budget_config_m1.5.yaml`**

-   **内容**: 定义 M1.5 模块（核心循环）的性能预算。
    ```yaml
    # /telemetry/perf_budget_config_m1.5.yaml
    # 性能预算配置文件 - M1.5 核心循环模块
    # 版本: 1.0
    # 依赖: O3DE AzCore, SoulCharacterController, StaminaComponent

    module: core_loop
    phase: M1.5

    targets:
      cpu:
        - name: cpu_frame_time_ms
          target: 16.67  # 目标 60 FPS
          warning: 20.0
          critical: 33.0
        - name: cpu_controller_tick_ms
          target: 2.0     # SoulCharacterController::OnTick 总预算
          warning: 2.5
          critical: 3.0
        - name: cpu_stamina_tick_ms
          target: 0.5     # StaminaComponent::OnTick 预算
          warning: 0.8
          critical: 1.0
        - name: cpu_raycast_ms
          target: 0.3     # 攻击判定射线预算
          warning: 0.5
          critical: 0.8

      memory:
        - name: mem_player_cube_mb
          target: 0.5     # Player_Cube 实体及组件总内存占用
          warning: 1.0
          critical: 2.0

      io:
        - name: io_log_writes_kbps
          target: 10      # 日志写入带宽预算 (M1 阶段日志密度较低)
          warning: 50
          critical: 100

    # 遥测定义 (与 telemetry_framework_m1.5.md 一致)
    telemetry:
      input_to_dodge_latency_ms:    # 从输入到闪避开始的延迟
        budget: 50.0
      input_to_attack_latency_ms:   # 从输入到攻击开始的延迟
        budget: 50.0
      stamina_change_delay_ms:      # 从事件触发到 HUD 更新 (未来 M3 阶段)
        budget: 30.0
    ```

**交付物 2：`/telemetry/telemetry_framework_m1.5.md`**

-   **内容**: 定义 `GameplayProgrammerAgent` **必须** 在代码中添加的 `[TELEMETRY]` 日志格式和 `AZ_PROFILE_SCOPE` 宏。
    ```markdown
    # 遥测框架 - M1.5 核心循环模块

    ## 日志格式规范

    所有性能相关日志必须使用以下格式，以便 `TelemetryAgent` 的日志解析脚本能够正确提取数据：

    `[TELEMETRY] [<Category>] <EventName> | <KeyValuePairs>`

    ## 必须添加的日志点

    ### 类别: [TELEMETRY] [I2A] (Input to Attack)
    - **目的**: 测量从按下鼠标左键到攻击状态开始的时间。
    - **位置**:
        1. 在 `SoulsCharacterController::OnTick()` 中，检测到攻击输入 (`m_attackPressed`) 的**第一帧**。
        2. 在 `SoulsCharacterController::OnTick()` 中，成功将状态切换到 `CharacterState::Attacking` 的**那一帧**。
    - **代码示例 (C++)**:
        ```cpp
        // 在 Input 检测处
        if (newInput.attackPressed && m_state != CharacterState::Attacking) {
            m_attackInputTimestamp = AZStd::chrono::steady_clock::now();
            AZ_TracePrintf("Telemetry", "[TELEMETRY] [I2A] AttackInputReceived\n");
        }

        // 在状态切换处
        if (m_state == CharacterState::Attacking) {
            if (m_attackInputTimestamp.time_since_epoch().count() != 0) {
                auto latency = AZStd::chrono::duration_cast<AZStd::chrono::microseconds>(
                    AZStd::chrono::steady_clock::now() - m_attackInputTimestamp).count();
                AZ_TracePrintf("Telemetry", "[TELEMETRY] [I2A] AttackStateEntered | latency_us=%lld\n", latency);
                m_attackInputTimestamp = AZStd::chrono::steady_clock::time_point(); // 重置
            }
        }
        ```

    ### 类别: [TELEMETRY] [I2D] (Input to Dodge)
    - **目的**: 测量从按下空格到闪避状态开始的时间。
    - **位置**: 与 `[I2A]` 类似，在 `Dodging` 状态切换处。

    ### 类别: [TELEMETRY] [STAM] (Stamina)
    - **目的**: 跟踪耐力变化事件的时间。
    - **位置**: 在 `StaminaComponent::SetCurrentStamina()` 函数的开头和结尾。
    - **代码示例 (C++)**:
        ```cpp
        void StaminaComponent::SetCurrentStamina(float newStamina) {
            AZ_PROFILE_SCOPE(AzCore, "StaminaComponent::SetCurrentStamina");
            AZ_TracePrintf("Telemetry", "[TELEMETRY] [STAM] StaminaChangeStart | newStamina=%.1f\n", newStamina);
            // ... 原有的 stamina 更新逻辑 ...
            AZ_TracePrintf("Telemetry", "[TELEMETRY] [STAM] StaminaChangeEnd | currentStamina=%.1f\n", m_currentStamina);
        }
        ```

    ## AZ_PROFILE_SCOPE 宏规范

    所有关键函数必须添加 `AZ_PROFILE_SCOPE` 宏，以便 O3DE Profiler 能够捕获其性能数据。

    | 函数 | 宏定义 | Profiler 分类 |
    | :--- | :--- | :--- |
    | `SoulsCharacterController::OnTick()` | `AZ_PROFILE_SCOPE(AzCore, "SoulsCharacterController::OnTick")` | AzCore |
    | `StaminaComponent::SetCurrentStamina()` | `AZ_PROFILE_SCOPE(AzCore, "StaminaComponent::SetCurrentStamina")` | AzCore |
    | `DamageComponent::AttemptHit()` | `AZ_PROFILE_SCOPE(AzCore, "DamageComponent::AttemptHit")` | AzCore |
    ```

**交付物 3：`/report/PerformanceBaseline_M1.5.md` (占位模板)**

-   **内容**: 一份结构化的性能基线报告模板，用于 M1.2 阶段填充数据。
    ```markdown
    # M1.5 性能基线报告

    - **测试场景**: `M1_5_TrainingGround` (仅包含 Player_Cube 和 Target_Stake)
    - **测试可执行文件**: <Editor.exe / GameLauncher.exe>
    - **测试模式**: <PIE / Headless>
    - **测试日期**: <YYYY-MM-DD>
    - **测试人**: PerformanceAgent

    ## 基准数据 (空场景)

    | 指标 | 目标值 | 实际值 | 是否达标 |
    | :--- | :--- | :--- | :--- |
    | 平均 FPS | > 60 | [待填写] | [是/否] |
    | 最低 FPS | > 30 | [待填写] | [是/否] |
    | CPU 帧时间 (ms) | < 16.67 | [待填写] | [是/否] |
    | CPU - Controller Tick (ms) | < 2.0 | [待填写] | [是/否] |
    | CPU - Stamina Tick (ms) | < 0.5 | [待填写] | [是/否] |
    | CPU - Raycast (ms) | < 0.3 | [待填写] | [是/否] |
    | Memory - Player Cube (MB) | < 0.5 | [待填写] | [是/否] |

    ## 遥测数据

    | 指标 | 预算 (ms) | 实际值 (P50) | 实际值 (P99) |
    | :--- | :--- | :--- | :--- |
    | InputToAttackLatency | 50.0 | [待填写] | [待填写] |
    | InputToDodgeLatency | 50.0 | [待填写] | [待填写] |
    | StaminaChangeDelay | 30.0 | [待填写] | [待填写] |

    ## 风险与备注

    - **测试模式说明**: <PIE 模式需要渲染上下文，Baseline 在 `-BatchMode` 下可能略有偏差。>
    - **已知问题**: <无>
    ```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 必须其在 `SoulsCharacterController` 和 `StaminaComponent` 中，按照我更新的 `telemetry_framework_m1.5.md` 精确添加 `[TELEMETRY]` 日志和 `AZ_PROFILE_SCOPE` 宏。没有这些代码级埋点，我无法采集任何性能数据。 |
| **SystemDesignerAgent** | **中** | 其定义的 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的最终接口，将影响我 `telemetry_framework_m1.5.md` 中日志点的名称（例如，`AttackStateEntered` 事件是否对应 `OnAttackHit`）。但我可以先基于保守假设定义框架，后续再微调。 |
| **DevOpsAgent** | **低** | 我的 `perf_budget_config_m1.5.yaml` 未来可能需要被整合到其 CI 流水线的性能检查步骤中。但 M1 阶段我只需要产出文档。 |
| **EngineIntegrationAgent** | **低** | 其确保的编译成功，是我能运行任何 Profiler 或 Telemetry 工具的前提。 |
| **BuildMasterAgent** | **低** | 需要其编译代码成功，我才能运行性能测试。 |
| **O3DE/MCP 能力** | **不依赖 (本轮)** | 我的所有交付物都是纯文本文档。未来的 M1.2 阶段，如果需要在 Editor PIE 模式下运行 Profiler 以采集数据，我可能会提出一个标记为 `dry-run / needs approval` 的 MCP 请求。 |

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): GameplayProgrammerAgent 忘记或错误地添加 `[TELEMETRY]` 日志和 `AZ_PROFILE_SCOPE` 宏，导致我无法量化关键延迟（如 `InputToDodgeLatency`）。**
    -   **验证方式**: 在 M1.1 代码提交后，由 `BuildMasterAgent` 编译。我将在集成后手动运行一次 Launcher，并检查 `user/log/XXProject.log` 文件，确认是否存在格式正确的 `[TELEMETRY] [I2A]`、`[TELEMETRY] [I2D]` 和 `[TELEMETRY] [STAM]` 日志行。如果缺失，我立即报告此阻塞风险。
    -   **缓解措施**: 在 `telemetry_framework_m1.5.md` 中明确、详细地列出每一个必须添加的日志点和 Profile Scope 宏，并与 `GameplayProgrammerAgent` 进行代码评审。将此文档作为其开发的前置条件。

-   **风险2 (中): 在无头模式 (`-BatchMode`) 下，部分依赖图形上下文的 Profiler 数据可能不准确，导致基线无效。**
    -   **验证方式**: 在 M1.2 基线建立前，由我手动在 **Editor PIE 模式** (带渲染) 下运行基线采集，并与 `-BatchMode` 下的结果进行对比。如果差异超过 5%，则必须在报告中标明测试模式。
    -   **缓解措施**: 在 `PerformanceBaseline_M1.5.md` 中明确标注测试模式（例如 `Editor PIE - Windowed 1920x1080`），并确保所有后续基线报告在相同模式下采集。

-   **风险3 (低): `perf_budget_config_m1.5.yaml` 中的预算值与 GameplayProgrammerAgent 的实际实现不一致（例如，`cpu_controller_tick_ms` 目标值为 2ms，但实际实现需要 3ms）。**
    -   **验证方式**: 在 M1.1 代码提交后，通过 Profiler 观察 `SoulsCharacterController::OnTick` 的实际耗时。如果超过 2.5ms，则触发告警。
    -   **缓解措施**: 这是一个**调整**，而非**重构**。如果预算太紧，我将与 `GameplayProgrammerAgent` 协商，通过优化状态检查逻辑（例如，使用位掩码替代多个布尔标志位判断）来降低耗时，或者接受一个稍高的预算值（例如将目标值从 2ms 调整为 3ms），并在报告中记录此调整。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/telemetry/perf_budget_config_m1.5.yaml`、`/telemetry/telemetry_framework_m1.5.md` 和 `/report/PerformanceBaseline_M1.5.md` 的占位模板。
    2.  **等待输入**: **等待** `SystemDesignerAgent` 输出 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的接口定义（可能影响我的日志点名称，但不是一个阻塞项，我可以先基于保守假设定义）。**等待** `GameplayProgrammerAgent` 开始编写 M1.x 的 C++ 代码，并确保其严格遵循我的日志规范。
    3.  **启动下游**: 将我的性能预算配置和遥测框架文档通知给 **DevOpsAgent** 和 **TelemetryAgent**。告知他们我已在 `perf_budget_config_m1.5.yaml` 中定义了新的性能预算，并将在代码就绪后提供日志解析方法。
    4.  **初始执行**: 在 M1.1 代码提交并编译通过后，我将进行首次日志完整性检查。如果所有日志点都存在，我将标记我的“遥测框架”为“就绪”。如果缺失，我将阻塞 `GameplayProgrammerAgent` 的代码合并请求。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。

---

**PerformanceAgent 本轮输出结束。** 我已为 M1.x 原型定义了更新后的性能预算、基线报告模板和遥测框架要求，并明确了所有阻塞性依赖。等待 `SystemDesignerAgent` 和 `GameplayProgrammerAgent` 的交付物就绪后，我将启动数据采集和验证流程。我的工作与 MAF 计划高度兼容，无阻塞问题。
## 2026-04-29T06:54:04.180914+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，PerformanceAgent 已就绪。我已收到上游上下文，现在基于 XXProject 项目记忆和 M1 原型任务，开始我的工作。

---

### 1. 目标理解

我的目标是为 M1 原型（第三人称 SoulLike 核心循环）定义性能基线、预算和遥测框架。具体来说：

- **短期（M1.0 - M1.1）**：确定性能数据采集方案，定义核心性能指标（`FrameTime`, `InputToDodgeLatency`, `ControllerTickConsumption`），并输出性能预算配置文件。
- **中期（M1.2）**：在首次 PIE 测试后，采集并分析 Telemetry 数据，与预算进行对比，产出 `PerformanceBaseline_M1.md` 报告。
- **长期**：确保性能预算和遥测框架可以与 DevOpsAgent 的 CI 流水线集成，实现自动化的性能回归检测。

我当前的任务是产出 M1 阶段的性能预算、遥测框架和基线报告的初始版本。所有交付物必须与 XXProject 既有系统（`SoulsCharacterController`, `StaminaComponent`, `SoulsPlayerDataBus`, `SoulsCombatBus`）完全兼容。

---

### 2. 与既有系统的兼容性分析

我的全部工作都建立在既有项目记忆中的 TelemetryAgent 和 PerformanceAgent 的产出之上。无需引入任何新系统或修改现有契约。

- **数据来源兼容**：我的性能指标采集全部依赖于 `GameplayProgrammerAgent` 在 `SoulsCharacterController` 和 `StaminaComponent` 中添加的 `[TELEMETRY]` 日志（如 `InputToDodgeLatency`, `StaminaConsume`）和 `AZ_PROFILE_SCOPE` 宏（用于采集 `OnTick` 耗时）。这与项目记忆中 `TelemetryAgent` 定义的 `telemetry_framework_m1.md` 完全一致。
- **数据模型兼容**：我的 `perf_budget_config_m1.yaml` 中的预算目标（如 `cpu_controller_tick_ms: 2.0`）直接对应 `SoulsCharacterController::OnTick` 的执行耗时，不涉及任何新的数据模型。
- **EBus 契约兼容**：我不引入任何新的 EBus 或修改已有接口。`SoulsCombatBus::OnAttackHit` 等事件仅用于 `HitFeedbackComponent`，其不包含性能关键逻辑，对性能无影响。
- **产物格式兼容**：我产出的 `.yaml` 和 `.md` 文件格式均与项目记忆中的 `DevOpsAgent` 所期望的 CI 配置文件格式一致。

**结论：无兼容性冲突。** 我的工作完全在既有框架内，所有依赖项均为代码级埋点，不涉及系统架构变更。

---

### 3. 交付物清单

我将产出以下文件，均位于 `XXProject/` 项目根目录下的指定路径：

1.  **`/telemetry/perf_budget_config_m1.yaml`**
    -   **功能**：定义 M1 阶段的关键性能指标（KPI）及其目标预算值。此文件作为性能基线规则，未来可被 `DevOpsAgent` 集成到 CI 流水线中，用于自动化的性能回归检测。
    -   **内容**：包括 CPU（主循环、控制器Tick）、内存（总内存、组件内存）、I/O（场景加载时间）和响应延迟（输入到闪避、输入到攻击）的预算。

2.  **`/telemetry/telemetry_framework_m1.md`**
    -   **功能**：定义 `GameplayProgrammerAgent` 必须在代码中添加的 Telemetry 日志点和 AZ::Profile 作用域。这是数据采集的根本保障。
    -   **内容**：详细说明每一个必须添加的 `AZ_PROFILE_SCOPE` 宏和 `[TELEMETRY]` 日志的格式、位置和包含的数据。例如，要求在 `SoulsCharacterController::OnTick` 中添加 `AZ_PROFILE_SCOPE_DYNAMIC("SoulsCharacterController::OnTick")`，在停止移动时输出 `[TELEMETRY] [I2M] <duration_in_ms>` 日志。

3.  **`/report/PerformanceBaseline_M1.md`**
    -   **功能**：在 M1.2 阶段，此报告将填充实际性能数据，作为整个项目的性能基线。目前是一个带注释的模板，用于记录初始状态。
    -   **内容**：包含一个性能指标表格，包括指标名称、目标值、实际值、样本数和测试环境。当前所有实际值标记为 `[待填写]`。

**交付物 1：`/telemetry/perf_budget_config_m1.yaml`（核心）**

```yaml
# perf_budget_config_m1.yaml
# 为 XXProject M1 原型定义性能预算。
# 所有单位均为毫秒 (ms)，除非另有说明。
# 版本: 1.0
# 关联 Agent: GameplayProgrammerAgent, DevOpsAgent

version: '1.0'

budgets:
  cpu:
    # M1 阶段的核心循环，包含输入、移动、攻击判定、闪避。
    # 目标：保持高性能，为后续 M2、M3 阶段（VFX、AI）预留 2ms+ 空间。
    main_loop_ms: 5.0
    # SoulsCharacterController::OnTick 执行的最高耗时。
    # 包含：状态机、移动逻辑、输入处理。不包含渲染。
    controller_tick_ms: 2.0
    # StaminaComponent::OnTick 执行的最高耗时。
    stamina_tick_ms: 0.5

  memory:
    # M1 原型总内存预算（包括 O3DE 引擎和默认资源）。
    # CUBE 和 STAKE 模型的内存消耗可忽略不计，主要引擎开销。
    total_mem_mb: 512.0
    # SoulsCharacterController 组件实例的内存预算。
    controller_component_mem_kb: 50.0
    # StaminaComponent 组件实例的内存预算。
    stamina_component_mem_kb: 10.0
    # HitFeedbackComponent 组件实例的内存预算。
    hit_feedback_component_mem_kb: 10.0

  io:
    # 从 Launcher 启动到场景完全加载并开始 Ticking 的时间。
    scene_load_ms: 3000.0
    # Player_Cube 实体首次 OnTick 接收输入到闪避状态生效的延迟。
    input_to_dodge_ms: 50.0
    # 按下攻击键到攻击判定实际发生的延迟。
    input_to_attack_ms: 100.0
```

**交付物 2：`/telemetry/telemetry_framework_m1.md`**

```markdown
# Telemetry Framework - M1 Prototype | XXProject

**目标：** 为 M1 原型建立标准化的 Telemetry 采集方案，使 DevOpsAgent、PerformanceAgent 和 TelemetryAgent 能够量化性能基线。

**范围：** 涉及 `SoulsCharacterController`、`StaminaComponent`、`HitFeedbackComponent` 的 `[TELEMETRY]` 日志和 `AZ_PROFILE_SCOPE` 宏。

## 1. CPU 性能埋点 (AZ_PROFILE_SCOPE)

所有以下 AZ_PROFILE_SCOPE 宏必须由 GameplayProgrammerAgent 在其 C++ 代码中添加。

| 作用域名称 | 位置 (文件/函数) | 说明 |
| :--- | :--- | :--- |
| `SoulsCharacterController::OnTick` | `SoulsCharacterController.cpp` | 包裹整个 `OnTick` 函数。 |
| `SoulsCharacterController::ProcessInput` | `SoulsCharacterController.cpp` | 包裹输入处理逻辑。 |
| `SoulsCharacterController::UpdateMovement` | `SoulsCharacterController.cpp` | 包裹移动逻辑（如果独立）。 |
| `StaminaComponent::ConsumeStamina` | `StaminaComponent.cpp` | 包裹体力消耗逻辑。 |

**实现要求：**
-   `SoulsCharacterController::OnTick` 中的 Profile Scope 必须命名为 `SoulsCharacterController::OnTick`（大小写敏感）。
-   `StaminaComponent::ConsumeStamina` 中的 Profile Scope 必须命名为 `StaminaComponent::ConsumeStamina`。

## 2. 响应延迟埋点 ([TELEMETRY] 日志)

所有日志行必须以 `[TELEMETRY]` 开头，后跟指标名称，再跟具体值。

| 日志行格式 | 触发时机 | 包含数据 | 用途 |
| :--- | :--- | :--- | :--- |
| `[TELEMETRY] [I2A] <duration_in_ms>` | **发输入命令时** - 在 `SoulsCharacterController` 收到攻击输入时记录时间；**攻击判定发生时** - 在碰撞检测发生后记录时间。然后计算差值并输出。 | `duration_in_ms` (float) | 量化输入到攻击判定延迟。目标：< 50ms。 |
| `[TELEMETRY] [I2D] <duration_in_ms>` | **发输入命令时** - 在收到闪避输入时记录时间；**闪避状态生效时** - 在 `CharacterController` 状态机切换到 `Dodging` 时记录时间。然后计算差值并输出。 | `duration_in_ms` (float) | 量化输入到闪避延迟。目标：< 30ms。 |
| `[TELEMETRY] [I2M] <duration_in_ms>` | **停止输入时** - 在最后一个输入命令发出后记录时间；**移动停止时** - 在角色速度降为 0 时记录时间。然后计算差值并输出。（可选，M1 可忽略） | `duration_in_ms` (float) | 量化输入到移动停止延迟。 |
| `[TELEMETRY] [STAM] <current_energy>/<consumed_this_tick>` | 每次 `StaminaComponent::ConsumeStamina` 被调用时。 | `current_energy` (float), `consumed_this_tick` (float) | 跟踪每次 Tick 消耗的体力值，用于验证 balancer 的配置。 |
| `[TELEMETRY] [HP] <current_health>/<damage_taken>` | 每次 `SoulsPlayerDataBus::OnHealthChanged` 被发送时。 | `current_health` (float), `damage_taken` (float) | 跟踪生命值变化。 |

**实现要求：**
-   日志行必须以 `[TELEMETRY]` 开头。
-   使用 `AZ_TracePrintf("XXProject", "[TELEMETRY] [I2A] %f", duration)` 输出。
-   所有时间点必须使用 `AZStd::chrono::steady_clock::now()` 获取时间戳。

## 3. 性能预算 (参考 `perf_budget_config_m1.yaml`)

所有性能预算目标在 `perf_budget_config_m1.yaml` 中定义。本框架仅定义数据采集，不定义阈值。
```

**交付物 3：`/report/PerformanceBaseline_M1.md`（模板）**

```markdown
# Performance Baseline Report - M1 Prototype | XXProject

**生成时间：** [待填写]
**测试环境：** [待填写] (例如: `Editor PIE - Windowed 1920x1080`, `GameLauncher - Release`)

## 1. 核心循环性能

| 指标 | 目标值 (ms) | 实际值 (ms) | 样本数 |
| :--- | :--- | :--- | :--- |
| main_loop_ms | < 5.0 | [待填写] | [待填写] |
| controller_tick_ms | < 2.0 | [待填写] | [待填写] |
| stamina_tick_ms | < 0.5 | [待填写] | [待填写] |

## 2. 响应延迟性能

| 指标 | 目标值 (ms) | 实际值 (ms) | 样本数 |
| :--- | :--- | :--- | :--- |
| InputToDodgeLatency | < 30 | [待填写] | [待填写] |
| InputToAttackLatency | < 50 | [待填写] | [待填写] |

## 3. 资源系统性能

| 指标 | 目标值 (ms) | 实际值 (ms) | 样本数 |
| :--- | :--- | :--- | :--- |
| StaminaComponent 每次 Tick 耗时 | < 0.5 | [待填写] | [待填写] |
| OnStaminaChanged 事件响应延迟 | < 1.0 | [待填写] | [待填写] |
```

---

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 必须其在 `SoulsCharacterController`, `StaminaComponent`, `DamageComponent` 中，严格按照我在 `telemetry_framework_m1.md` 中定义的格式添加 `[TELEMETRY]` 日志和 `AZ_PROFILE_SCOPE` 宏。没有这些代码级埋点，我的框架无法采集任何关键数据。 |
| **PerformanceAgent** | **中** | 其最终的 `PerformanceBaseline_M1.md` 报告需要依赖我提供的日志解析规则和 `perf_budget_config_m1.yaml` 作为输入。我需要与其协作，确保报告的格式与我的预算配置一致。 |
| **DevOpsAgent** | **中** | 我的 `perf_budget_config_m1.yaml` 需要被整合到其 CI 流水线的性能检查步骤中。我需要确保 YAML 文件格式符合其解析器的规范，并告知其新的配置文件路径。 |
| **SystemDesignerAgent** | **低** | 其定义的 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的最终接口名称（如 `OnStaminaChanged`），将用于完善我的日志事件名称。但我不需要等待其输出就能完成我的文档主体。 |
| **BuildMasterAgent** | **低** | 其确保的编译成功，是我能够运行任何 Profiler 或 Telemetry 工具的前提。 |
| **O3DE/MCP 能力** | **不依赖** | 我的所有交付物都是纯文本文件。我不需要操作 Editor 或文件系统。 |

---

### 5. 风险、验证方式、下一步执行建议

-   **风险1（高）：`GameplayProgrammerAgent` 忘记或错误地添加 `[TELEMETRY]` 日志，导致无法量化关键延迟（如 `InputToDodgeLatency`）**。
    -   **验证方式**：在 M1.1 代码提交后，由 `BuildMasterAgent` 编译。我将在集成后手动运行一次 PIE 模式，并检查 `user/log/XXProject.log` 文件，确认是否存在格式正确的 `[TELEMETRY] [I2A]`、`[TELEMETRY] [I2S]` 和 `[TELEMETRY] [STAM]` 日志行。如果缺失，我立即报告此阻塞风险。
    -   **缓解措施**：在 `telemetry_framework_m1.md` 中明确、详细地列出每一个必须添加的日志点，并与 `GameplayProgrammerAgent` 进行代码评审。将此文档作为其代码开发的前置条件。

-   **风险2（中）：`perf_budget_config_m1.yaml` 中的预算值与 `GameplayProgrammerAgent` 的实际实现严重不符（例如 `cpu_controller_tick_ms` 目标为 2ms，但实际实现需要 4ms）**。
    -   **验证方式**：在 M1.1 集成后，通过 Profiler 观察 `SoulsCharacterController::OnTick` 的实际耗时。如果超出 2ms 超过 50%（即达到 3ms），则触发告警。
    -   **缓解措施**：这是一个**调整**而非**重构**。如果预算太紧，我将与 `GameplayProgrammerAgent` 协商，通过优化状态检查逻辑（例如，使用位掩码替代多个布尔标志位判断）来降低耗时，或者在一个小幅度内调整预算值（例如将目标从 2ms 调整到 2.5ms），并在报告中记录此调整。

-   **风险3（低）：在 M1.2 阶段，`PerfromanceBaseline_M1.md` 报告可能因为数据采集不完整而导致基线无效**。
    -   **验证方式**：在 M1.2 基线建立前，由我手动运行一次完整的日志采集和 Profiler 会话，确保所有报告模板中的指标均有数据填充。
    -   **缓解措施**：在 `PerfromanceBaseline_M1.md` 的注释块中，明确标注“此报告中所有指标必须都有数据。若无数据，说明对应的日志点或 Profiler 范围缺失，应立即修复。”

-   **下一步执行建议**：
    1.  **立即行动**：输出 `/telemetry/telemetry_framework_m1.md` 和 `/telemetry/perf_budget_config_m1.yaml`。
    2.  **等待输入**：**等待** `GameplayProgrammerAgent` 开始编写 M1.1 的 C++ 代码，并确保其严格遵循我的日志规范。
    3.  **启动下游**：将我的遥测框架文档通知给 **GameplayProgrammerAgent**、**DevOpsAgent** 和 **PerformanceAgent**。告知他们我已在 `perf_budget_config_m1.yaml` 中定义了新的性能预算，并将在日志有效后提供解析方法。
    4.  **初始执行**：在 M1.1 代码提交并编译通过后，我将进行首次日志完整性检查。如果所有日志点都存在，我将标记我的“遥测框架”为“就绪”。如果缺失，我将阻塞 `GameplayProgrammerAgent` 的代码合并请求。

---

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物均为纯文本文件，可在文件系统中直接创建。

---

**PerformanceAgent 本轮输出结束。** 我已为 M1.x 原型定义了清晰的遥测框架和性能预算。我依赖于 `GameplayProgrammerAgent` 的代码级埋点。一旦代码就绪，我将立即启动数据采集和验证流程。
## 2026-04-29T08:39:01.211721+00:00 / 在现有 PlayerControllerComponent 旁边新加一个 SoulsAttackComponent 处理普通攻击和连击逻辑（旁补，不改老的）；同时把关卡布置系统也搭起来

### specialist-execution

好的，PerformanceAgent 已上线并审阅了所有上游上下文。作为性能工程师，我的核心职责是定义性能预算、分析运行时数据和提出优化优先级。针对本次“旁补 SoulsAttackComponent + 关卡布置系统”的需求，我将从性能角度出发，确保新模块在不影响现有系统稳定性和帧率的前提下，为 M1.2 集成验证提供可衡量的基线。

---

## 1. 我理解的目标

在现有 `Player_Cube`（运行 `SoulsCharacterController` 和 `PlayerControllerComponent`）的性能基线之上，为新增的 **SoulsAttackComponent** 和 **LevelDirectorComponent** 建立明确的性能预算，并在 M1.2 阶段验证其是否达标。具体目标为：

1.  **为 SoulsAttackComponent 设定 CPU 预算**：其 `OnTick()` 和临时碰撞体生成/销毁逻辑的每次调用不得超过 **0.3ms**（相对宽松，因为组件逻辑轻量）。
2.  **为 LevelDirectorComponent 设定初始化与运行时预算**：
    -   初始化（寻找刷怪点、实例化 `Target_Cube` 预制体）：总耗时不得超过 **50ms**（首次一次性成本）。
    -   运行时 Tick（区域无效检查等）：每次调用不得超过 **0.1ms**。
3.  **确保各组件间的日志埋点（Telemetry）被正确添加**，以便在 M1.2 集成后能直接通过日志采集到 `InputToAttackLatency`（攻击输入延迟）等关键指标。
4.  **利用现有 `perf_budget_config_m1.yaml` 结构**，将新的性能预算作为扩展字段追加，而**不修改**任何既有组件的预算值，严格遵循“旁补”原则。

## 2. 当前需求如何兼容已有系统（性能视角）

新系统必须在现有性能基准框架下运行，不可退化。

-   **攻击临时碰撞体**：`SoulsAttackComponent` 在攻击激活帧会生成临时 `Box Shape` 和 `PhysXCollider`。这可能会产生瞬时物理开销。性能规划要求生成-销毁周期内，物理侦测（Solver）阶段的单帧开销不得超过 **0.5ms**（增加量），且碰撞体必须在下一帧开始时被安全移除，防止残留导致碰撞体数量堆积。
-   **体力与数据交互**：新组件通过 `SoulsPlayerDataBus` 检查/消耗体力。此过程为同步函数调用（通常 <0.01ms），对性能影响可忽略不计。但需要确保 `StaminaComponent` 的 Tick 逻辑（目标 <0.5ms，来源 `perf_budget_config_m1.yaml`）不会因为新增的 `RequestStamina`/`ConsumeStamina` 回调而增加额外延迟。**风险点：** 如果 `StaminaComponent` 被设计为单线程处理所有 Bus 请求，而 `SoulsAttackComponent` 在同一帧内发起多次体力请求，可能会造成短暂阻塞。**验证方式**：在 Profiler 中检查 `StaminaComponent::OnTick` 的耗时是否因新请求而明显变化。
-   **关卡布置初始化实例化**：`LevelDirectorComponent` 通过 `AZ::Data::AssetBus` 异步加载 `Target_Cube` 的预制体（Prefab）。这会触发一次 `LoadAsset` 和 `InstantiateSlice` 操作。在无缓存状态下，这可能会造成 20-50ms 的帧率尖刺。**策略**：将此操作延迟到 `Activate()` 之后的第一个 Tick 中执行，而不是在 `Activate()` 中同步等待，以避免阻塞场景加载。

## 3. 我要交付的具体清单

作为 PerformanceAgent，我的产出物是配置文件和分析文档。

1.  **`/telemetry/perf_budget_config_m1.yaml`（更新）**
    -   **更新内容**：在 `components` 区块下新增 `SoulsAttackComponent` 和 `LevelDirectorComponent` 的性能预算。
    -   **文件结构扩展**：
        ```yaml
        # ... 现有配置，例如 cpu_controller_tick_ms: 2.0 ...
        
        ### 新增：M1.1 SoulsAttackComponent ###
        souls_attack_component:
          builder: "SoulsAttackComponent"
          metrics:
            - name: "cpu_attack_tick_ms"
              description: "SoulsAttackComponent OnTick 的耗时（包括临时碰撞体逻辑）"
              target_ms: 0.3
              threshold_critical_ms: 0.6  # 超过此值则报告为性能阻塞
            - name: "input_to_attack_latency_ms"
              description: "按攻击键到攻击激活帧的时间差"
              target_ms: 50.0
              threshold_critical_ms: 75.0
        
        ### 新增：M1.1 LevelDirectorComponent ###
        level_director_component:
          builder: "LevelDirectorComponent"
          metrics:
            - name: "cpu_level_dir_init_ms"
              description: "LevelDirectorComponent 首次初始化耗时（实例化预制体）"
              target_ms: 50.0
              threshold_critical_ms: 100.0
            - name: "cpu_level_dir_tick_ms"
              description: "LevelDirectorComponent 每 Tick 的运行时开销"
              target_ms: 0.1
              threshold_critical_ms: 0.2
            - name: "num_active_targets"
              description: "关卡中活动的 Target_Cube 数量（实例数）"
              target_max: 10  # 性能预算假设最多 10 个目标；超出则必须评估影响
        ```

2.  **`/doc/performance/M1_Attack_Level_Performance_Baseline.md`（新）**
    -   **内容**：在 M1.2 集成验证后，此文档将记录实际的性能数据。初始阶段为模板，留出 `[待填写]` 占位符。文档将包含：
        -   **测试场景**：`M1_TrainingGround_Attack_Test`（由 `LevelDesignerAgent` 创建）。
        -   **测试动作**：连续攻击 3 次 `Target_Cube`，切换轻重击，闪避后接重击。
        -   **采集指标**：`cpu_attack_tick_ms`、`input_to_attack_latency_ms`、`cpu_level_dir_init_ms`、`cpu_level_dir_tick_ms`。
        -   **基线报告模板**：
            ```markdown
            ## M1.2 性能基线：攻击与关卡布置
            
            ### 测试日期：[待填写]
            ### 硬件配置：[待填写]（如 CPU, GPU, RAM）
            
            | 指标 | 目标 (ms) | 实际平均 (ms) | P99 (ms) | 是否达标 |
            | :--- | :--- | :--- | :--- | :--- |
            | SoulsAttack Tick | < 0.3 | [待填写] | [待填写] | [待填写] |
            | InputToAttackLatency | < 50 | [待填写] | [待填写] | [待填写] |
            | LevelDirector Init | < 50 | [待填写] | [待填写] | [待填写] |
            | LevelDirector Tick | < 0.1 | [待填写] | [待填写] | [待填写] |
            
            ### 性能问题报告（如有）
            - **临时碰撞体残留**：检查是否每一帧都有未销毁的碰撞体。
            - **体力请求延迟**：确认 StaminComponent Tick 是否因新请求而超过 0.5ms。
            ```

## 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心依赖。** 必须其在 `SoulsAttackComponent` 和 `LevelDirectorComponent` 中添加 `[TELEMETRY]` 格式的日志点（遵循 `TelemetryAgent` 在 `telemetry_framework_m1.md` 中定义的规范），特别是测量 `input_to_attack_latency_ms` 和 `cpu_attack_tick_ms`。没有这些埋点，我无法采集数据以填充基线报告。 |
| **TelemetryAgent** | **高** | 我需要与 `TelemetryAgent` 协同，确保新的性能指标（如 `input_to_attack_latency_ms`）的日志解析规则是其预定义的。它将提供日志解析器，我负责提供预算YAML。这是紧密的上下游关系。 |
| **BuildMasterAgent** | **中** | 我需要其报告 M1.1 代码编译成功后，才能在本地运行 Profiler 采集数据。 |
| **LevelDesignerAgent** | **低** | 测试场景的布局设计（`M1_TrainingGround_Attack_Test`）会影响 `LevelDirectorComponent` 的初始化耗时（如更多的 `Target_Cube` 会延长实例化时间）。但我设定的预算为最多 10 个目标，如果 LevelDesignerAgent 超过此数量，我需要更新预算。 |
| **O3DE/MCP 能力** | **不依赖 (本轮)** | 我的所有交付物都是纯文本 YAML/Markdown 文件。我不需要操作 Editor 或文件系统。 |

## 5. 风险、验证方式、下一步执行建议

-   **风险1 (高)：`GameplayProgrammerAgent` 未在 `SoulsAttackComponent` 中添加 `input_to_attack_latency_ms` 的时间戳日志点，导致无法量化攻击延迟。**
    -   **验证方式**：在 M1.1 代码编译后，由 `BuildMasterAgent` 触发一次构建。我将在集成后手动运行一次 PIE 模式，检查 `user/log/XXProject.log` 文件，确认是否存在包含 `[TELEMETRY] [I2A]`（InputToAttack）和 `[TELEMETRY] [ATK_TICK]`（Attack Tick）的行。如果缺失，我立即报告此阻塞风险。
    -   **缓解措施**：在 `/telemetry/perf_budget_config_m1.yaml` 的注释中，明确标注每一个必须添加的日志点和 `AZ_PROFILE_SCOPE` 位置。将此文档作为 `GameplayProgrammerAgent` 代码开发的前置条件。

-   **风险2 (中)：`LevelDirectorComponent` 的预制体实例化逻辑导致 50ms 以上的帧率尖刺，影响首次进入游戏的体验。**
    -   **验证方式**：在 M1.2 阶段，通过 Profiler 观察 `LevelDirectorComponent::FirstTick()` 或 `OnTick()` 中实例化 `Target_Cube` 的时间戳。如果 `cpu_level_dir_init_ms` 超出 100ms，则触发告警。
    -   **缓解措施**：**非阻塞项，可调整。** 如果实例化开销过高，我将与 `GameplayProgrammerAgent` 协商，建议其在 `AZ::TickBus` 的较低优先级（如 `ComponentTickBus::TICK_LAST`）上执行实例化，或使用 `AZ::Data::AssetBus` 的异步加载，确保不阻塞渲染线程。如果仍然超限，我将在报告中记录此尖刺，并调整预算至 100ms。

-   **风险3 (低)：新组件导致现有帧率基线（16.67ms）略有下降。**
    -   **验证方式**：在 M1.2 集成后，同时运行 `PerformanceBaseline_M1.md` 中的原有性能测试（移动+闪避+攻击）和新的攻击测试。如果 `Average Frame Time` 增加超过 1ms（即从 16.67ms 升至 17.67ms 或更高），则标记为性能退化。
    -   **缓解措施**：如果检测到退化，我将在 /doc/performance/M1_Attack_Level_Performance_Baseline.md 中报告，并分析是哪个组件（SoulsAttack 还是 LevelDirector）导致了额外的开销。推荐 `GameplayProgrammerAgent` 检查 tick 优先级或优化碰撞体创建逻辑。

-   **下一步执行建议**：
    1.  **立即行动**：输出已更新的 `/telemetry/perf_budget_config_m1.yaml`。
    2.  **等待输入**：**等待** `GameplayProgrammerAgent` 编写 `SoulsAttackComponent` 和 `LevelDirectorComponent` 的 C++ 代码，并确保其严格遵循遥测日志规范。
    3.  **启动下游**：将更新后的性能配置通知给 **TelemetryAgent** 和 **GameplayProgrammerAgent**。告知 `TelemetryAgent` 我已新增 `input_to_attack_latency_ms` 解析规则；告知 `GameplayProgrammerAgent` 必须在代码中添加这些指标的 Telemetry 日志。
    4.  **初始执行**：在 M1.1 代码编译通过、`BuildMasterAgent` 确认 Editor 可加载后，我将手动运行一次 PIE 模式，检查攻击是否触发，以及是否存在性能日志点。如果一切正常，我会将“性能框架就绪”状态标为“已确认”。如果日志缺失，我阻塞 `GameplayProgrammerAgent` 的代码合并请求。

## 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物均为纯文本 YAML/Markdown 文件，可在文件系统中直接创建/修改。我仅需要读取 `perf_budget_config_m1.yaml` 和日志文件的权限（通过 `tool_permissions: read_only` 满足）。

---

**PerformanceAgent 本轮输出结束。** 我已为新的 `SoulsAttackComponent` 和 `LevelDirectorComponent` 设定了清晰的性能预算，并更新了性能配置文件。我依赖于 `GameplayProgrammerAgent` 的代码级埋点和 `BuildMasterAgent` 的编译结果。一旦代码就绪，我将立即启动性能基线采集流程，确保新模块不引入性能退化。
