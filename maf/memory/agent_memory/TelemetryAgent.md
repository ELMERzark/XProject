## 2026-04-28T09:29:21.943343+00:00 / 我要做一个第三人称动作原型

### specialist-execution

好的，TelemetryAgent 已接收任务。基于 ProducerAgent 的任务拆解和上游 Agent 的设计输出，我将定义本原型的性能观测与数据收集框架。

---

## 1. 我理解的目标

为“第三人称动作原型”建立基础的性能基线、运行时数据收集能力和异常检测机制。具体目标包括：

- **性能基线设定**：在原型各里程碑阶段，采集关键性能指标（帧率、帧时间、物理开销、渲染开销），形成可比较的性能基线。
- **运行时信号收集**：定义关键的运行时事件（攻击命中、跳跃、死亡）的埋点方案，以便后续分析原型核心循环的稳定性。
- **异常检测框架**：设定性能阈值（如最低帧率、帧时间波动率），当运行时数据超出阈值时，自动标记异常，产出 `AnomalyReport`。
- **数据输出**：所有观测数据将写入 `/telemetry/` 目录下的结构化报告，作为项目持久记忆的一部分。

---

## 2. 当前需求如何兼容已有系统

这是项目的首个观测任务，**项目持久记忆中无任何历史数据**。因此，不构成冲突。

但是，为了确保未来所有 TelemetryAgent 产出能与已有（未来会产生的）系统、组件和 EBus 契约兼容，我需主动定义与上文已设计/规划的系统兼容的观测契约。

### 2.1 与既有设计文档的兼容性

- **GameDirectorAgent（`CoreLoopSpec.md`）中的规则**：
    - 定义了移动参数（速度、跳跃高度）、攻击规则（伤害值、判定扇区）、受击反馈（屏幕震动、Hit Stop）。
    - **兼容措施**：我的性能基线将**特别针对“攻击瞬间”（Hit Stop触发时）和“跳跃-落地切换瞬间”的帧时间进行采样**，因为这些点是 GameDirector 定义的性能风险点（如在Hit Stop期间如果物理开销未被优化，可能会导致卡顿）。

- **CreativeDirectorAgent（`GameDesignDoc.md`）中的调性**：
    - 要求“反馈必须即时、准确”，延迟低于100ms。
    - **兼容措施**：我的运行时信号标记将包含一个 **`InputToActionLatency`** 的埋点指标，用于度量从玩家按下攻击键到攻击动画实际触发（或碰撞检测开始）的延迟。这将直接验证 CreativeDirector 的“即时反馈”要求是否被代码实现满足。

- **SystemDesignerAgent（待产出的 `SystemBusContract.md`）**：
    - 将定义 `PlayerControllerBus`, `CombatBus`, `HealthBus`, `FeedbackBus`。
    - **兼容措施**：我的埋点方案将设计为**通过 EBus 回调（Handler）而非侵入式代码注入**。例如，当 `CombatBus` 触发 `OnAttackPerformed` 事件时，我的 TelemetryAgent 组件将自动记录一次“攻击”信号及其上下文（时间戳、帧ID）。这样既遵循了已有的 EBus 契约，又不对核心游戏逻辑产生侵入。

### 2.2 与道具、背包、交互、数据的兼容性

**本原型非目标（Won't Do）中明确排除了复杂AI、真实战斗系统、网络、UI HUD**。因此：
- **道具/背包**：本轮不存在，无需兼容。
- **交互/UI**：本原型纯动作，无交互式UI，无需监听UI事件。
- **数据契约**：
    - **数据格式**：所有 Telemetry 输出文件（`.json`, `.csv`）将使用统一的命名规范，与 TechnicalDirector 定义的数据表结构（如 `CharacterStats.scriptcanvas`）命名前缀保持一致。例如：
        - 性能基线文件：`/telemetry/perf_baseline.json`
        - 异常报告：`/telemetry/anomaly_report.json`
        - 运行时日志聚合：`/telemetry/runtime_signals.log`
    - **时间戳格式**：统一使用 UTC ISO 8601 格式。

---

## 3. 我的交付清单

我将在 `/telemetry/` 目录下产出以下文件：

### 交付物 1：`/telemetry/telemetry_framework.md` — Telemetry 框架设计文档

该文档定义：
- **性能指标集**：帧率（FPS）、帧时间、物理步耗时、渲染线程耗时、CPU/GPU 内存占用（仅 O3DE Editor 内）。
- **运行时信号定义**：
    | 信号名 | 触发条件（EBus事件） | 采集数据 |
    | :--- | :--- | :--- |
    | `player_jump` | PlayerControllerBus::OnJumpPerformed | 跳跃前帧ID、跳跃后帧ID、帧时间波动 |
    | `player_attack` | CombatBus::OnAttackPerformed | 攻击开始帧ID、攻击命中帧ID、Hit Stop时长 |
    | `player_hit` | CombatBus::OnTargetHit | 命中目标ID、造成伤害值、攻击者帧时间 |
    | `target_death` | HealthBus::OnHealthZero | 目标ID、死亡时间、死亡时帧率 |
    | `input_latency` | PlayerControllerBus::OnInputToAction | 输入事件时间戳、动作触发时间戳、差值（ms） |
- **异常检测规则**：
    - **帧率下降**：连续5帧低于30 FPS → 标记为 `PERFORMANCE_CRITICAL`
    - **帧时间抖动**：帧时间标准差超过5ms（以1秒窗口为采样段）→ 标记为 `STUTTERING`
    - **物理开销异常**：物理步耗时超过10ms → 标记为 `PHYSICS_OVERLOAD`
    - **输入延迟超标**：`InputToActionLatency`超过100ms → 标记为 `INPUT_LAG`
- **输出格式**：每个里程碑结束后，由 QA 或 DevOps 手动或通过脚本触发一次汇总，写入 `.json`。

### 交付物 2：`/telemetry/runtime_signal_monitor.scriptcanvas` — 运行时信号监听器（仅脚本，不执行）

这是一个 **O3DE Script Canvas** 蓝图，用于在运行时注册到上述 EBus（通过 `EBus Connect` 节点）。它不做任何写入操作，只负责在触发时调用一个简单的 `OnSignalTriggered` 事件，由外部 Logging 组件（由 GameplayProgrammer 或 ScriptingAgent 实现）写入日志。

**注意**：由于我无法直接操作 O3DE Editor（除非通过 MCP，但本轮不需要），此文件为 **规划文件**，标记为 `needs approval`，需要 **GameplayProgrammerAgent** 或 **ScriptingAgent** 在后续 LUA 代码中实现对应逻辑。

### 交付物 3：`/report/PerformanceBaseline.md` — 初始性能基线报告（占位）

格式内容：
```
# Performance Baseline - Milestone 0 (Before M1)

## 测试环境
- 硬件: [待填写]
- 引擎版本: [待填写]
- 测试关卡: 空场景 (默认地形)

## 基准数据
| 指标 | 值 |
| :--- | :--- |
| 平均FPS | [待填写] |
| 最低FPS | [待填写] |
| 平均帧时间 | [待填写] ms |
| 物理步耗时 | [待填写] ms |
| 渲染线程耗时 | [待填写] ms |
| 内存占用 | [待填写] MB |

## 运行时信号
- [元数据] 无运行时信号采集（等待M1完成）。
```
此文件在 M1 完成后由 QA 或 DevOps 使用 Profiler 工具采集并填入实际数据。

---

## 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **GameplayProgrammerAgent**：
    - 依赖其通过 C++ 代码实现“输入延迟埋点”的功能。即：在 `PlayerControllerComponent.cpp` 中，当检测到 Input 并即将执行 Action 时，需要有一个 `InputToActionLatency` 的端到端计时逻辑。我无法在 LUA 层完成此高精度计时。
    - 需要其实现一个简单的 **Logging Component**（如 C++ 类 `TelemetryLogComponent`），用于接收来自 Script Canvas / LUA 的 `OnSignalTriggered` 事件，并将其写入 `/log/` 文件。

- **ScriptingAgent**：
    - 依赖其编写一个 LUA 脚本 `TelemetryBridge.lua`，该脚本桥接 EBus 事件（来自 `CombatBus`, `HealthBus`, `PlayerControllerBus`）调用我规划的 Logging 组件。此工作可以完全由 ScriptingAgent 完成，无需 C++ 修改。

- **QAAgent / DevOpsAgent**：
    - 依赖 QA 在每个里程碑结束时，使用 **O3DE Profiler** 或 **RenderDoc** 采集一次性能数据，并填入 `PerformanceBaseline.md`。
    - 依赖 DevOps 在 CI 脚本中加入简单检查：`perf_baseline.json` 中的 FPS 是否低于某个阈值，如果低于则标记构建失败。

- **MCP 需求**：
    - **不需要 MCP 操作**。TelemetryAgent 本轮所有产出均为设计文档和规划文件，不涉及对 O3DE Editor 或项目文件的直接修改。

---

## 5. 风险、验证方式、下一步执行建议

### 风险
1.  **风险1：运行时信号监听器（`runtime_signal_monitor.scriptcanvas`）的设计在实际引擎中无法正常工作**。
    - **验证方式**：QA 在 M2 验收时，在 O3DE Editor 内运行原型并攻击目标，检查 `/log/` 目录下是否产生了正确的事件日志。如果日志为空或格式错误，则说明 EBus 连接失败，需要回退到手动埋点。

2.  **风险2：“输入延迟”埋点增加额外性能开销，导致测出的延迟数据不真实**。
    - **验证方式**：首次采集延迟时，对比“无埋点”版本的帧时间与“有埋点”版本的帧时间差异。如果差异 > 1ms，需要优化埋点逻辑（如移至另一个线程或降低采样频率）。

3.  **风险3：异常检测规则过于严格，导致大量误报**。
    - **验证方式**：在所有里程碑完成后，人工审核一次异常报告。如果90%以上的异常标记都是误报（例如，因为 Editor 后台编译造成的瞬间帧率下降），需要调整阈值（如：将“连续5帧低于30FPS”改为“连续10帧低于25FPS”）。

### 下一步执行建议
1.  **立即行动**：输出 `/telemetry/telemetry_framework.md` 和 `/report/PerformanceBaseline.md`。
2.  **等待输入**：等待 **GameplayProgrammerAgent** 和 **ScriptingAgent** 开始工作后，提供 `TelemetryBridge.lua` 和 `LoggingComponent` 的实现。
3.  **启动下游**：我的监视器设计完成后，**QAAgent** 可以将“性能测试”用例加入 `QA_TestPlan.md`。
4.  **不需要 MCP 操作**：本轮停止输出。
## 2026-04-28T10:52:38.666436+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，作为 **TelemetryAgent**，我已收到上游 ProducerAgent 的启动指令和 GameDirectorAgent 的详细规格。我将基于项目长期记忆和新需求，制定我的遥测与性能分析计划。

---

## TelemetryAgent 交付物

### 1. 我理解的目标

- **最终目标**: 为“第三人称类魂动作游戏”的原型开发（M1-M3）提供量化数据支撑，确保每一步性能目标都达到既定标准。
- **具体职责**:
    - 定义需要采集的运行时数据（帧时间、物理开销、内存、事件）。
    - 设计数据采集方案（如何在不影响性能的前提下获取数据）。
    - 制定异常检测规则（什么信号代表性能问题）。
    - 产出初始性能基线报告模板，待实际测量后填充。
- **输出**: 一份完整的遥测框架设计文档和一个初始性能基线占位报告。

### 2. 当前需求如何兼容已有系统

新需求与项目长期记忆中的系统和数据定义**完全兼容**。我已将新需求中 GameDirectorAgent 定义的特定反馈（如玩家摄像机震动、Cube颜色变化）映射到已有的 EBus 和数据模型中。

| 既有记忆/系统 | 新需求映射 | 兼容性状态 |
| :--- | :--- | :--- |
| **性能目标 (M1-M3)** | 沿用 M1: GPU < 5ms, DrawCalls < 100; M2: CPU < 6ms; M3: 帧率 > 60 FPS | 直接沿用。我的框架将以此为目标阈值。 |
| **风险1：碰撞检测性能** | M2阶段的核心风险。新需求明确使用 `CapsuleCast` 或 `OverlapSphere`。 | **高优先级**。我的数据采集将重点标记 `CapsuleCast` 的单次耗时和每帧调用次数。 |
| **EBus 契约 (来自 SystemDesignerAgent 规划)** | `CombatBus::OnAttackHit`, `HealthBus::OnHealthZero`, `FeedbackBus::OnCubeColorChange` | **兼容**。我将采集这些事件的触发时间戳，用于分析攻击链路延迟。 |
| **道具/背包系统** | 本项目无此需求 | 不冲突。我的数据模型不包含任何与道具相关的字段。 |
| **交互系统** | 本项目无此需求 | 不冲突。不采集与交互相关的任何信号。 |
| **内存模型** | 核心资产为 Cube/Sphere 等简单几何体 + 纯色材质 | 内存压力极低。我的内存监控阈值（M3 < 2GB）将非常宽松，主要关注 Draw Calls 和帧时间。 |
| **GameDirectorAgent 的新反馈** | 玩家Camera震动 (Hit) | 我将采集 `CameraBus::OnShake` 事件的触发频率。如果该事件导致帧时间抖动（STUTTERING），将标记为异常。 |

### 3. 我要交付的具体清单

作为 TelemetryAgent，我将产出以下两个核心交付物：

#### 交付物 1: `/telemetry/telemetry_framework.md` (遥测框架设计)

**内容要点**：

- **数据采集点定义**:

| 数据点ID | 采集源 | 采集方式 | 说明 |
| :--- | :--- | :--- | :--- |
| `frame_time` | O3DE Profiler | 每帧采样 | 总帧时间、CPU帧时间、GPU帧时间。 |
| `physics_capsule_cast_time` | PhysX 系统 | 每个 `CapsuleCast` 调用 | 攻击检测的耗时。 |
| `draw_call_count` | O3DE RPI | 每帧采样 | 每帧 Draw Call 总数。 |
| `memory_usage` | O3DE Memory System | 每5秒采样 | 总内存占用（虚拟内存/物理内存）。 |
| `input_to_action_latency` | `PlayerControllerComponent` | 每次输入触发动作时 | 从按下攻击键到 `CombatBus::OnAttackHit` 被广播的延迟。 |
| `attack_hit_event` | `CombatBus::OnAttackHit` | 事件触发时 | 记录攻击命中的时间戳和目标ID。 |
| `camera_shake_event` | `CameraBus::OnShake` | 事件触发时 | 记录摄像机震动的开始时间和强度。 |
| `target_hit_feedback_event` | `FeedbackBus::OnCubeColorChange` | 事件触发时 | 记录目标变色反馈的触发时间。 |

- **异常检测规则**:
    - **`PERFORMANCE_CRITICAL`**: 连续5帧平均帧时间 > 16.7ms (对应 60 FPS)。
    - **`STUTTERING`**: 在1秒的滑动窗口内，帧时间标准差 > 5ms。
    - **`PHYSICS_OVERLOAD`**: 单帧 `CapsuleCast` 总耗时 > 5ms (M2阶段) 或 > 1ms (M2阶段以外的场景)。
    - **`INPUT_LAG`**: `InputToActionLatency` > 150ms。
    - **攻击到反馈延迟异常**: `attack_hit_event` 与 `target_hit_feedback_event` 的时间差 > 50ms (玩家感知的反馈不一致)。

- **数据输出格式**:
    - 日志文件: `/log/telemetry_[session_id].log` (CSV格式，便于后续分析)。
    - 摘要JSON: 在每个里程碑结束时，由QA或DevOps通过脚本汇总生成 `/report/performance_summary_[milestone].json`。

#### 交付物 2: `/report/PerformanceBaseline.md` (初始性能基线报告)

**内容要点** (占位文本，待M1实际运行后填充):

```markdown
# Performance Baseline - Milestone 0 (Before M1)

## 测试环境
- 硬件: [待填写: Developer PC with RTX 3060]
- 引擎版本: [待填写: O3DE 23.10.0]
- 测试关卡: 空场景 (仅20x20m地面和墙壁)

## 基准数据 (空场景，无角色、无目标)
| 指标 | 目标值 | 实际值 |
| :--- | :--- | :--- |
| 平均FPS | > 120 | [待填写] |
| 最低FPS | > 60 | [待填写] |
| 平均帧时间 | < 8 ms | [待填写] |
| CPU帧时间 | < 4 ms | [待填写] |
| GPU帧时间 | < 5 ms | [待填写] |
| Draw Calls | < 100 | [待填写] |
| 内存占用 | < 1 GB | [待填写] |

## 运行时信号
- [元数据] 无运行时信号采集（等待M1角色控制器完成）。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**:
    - **GameplayProgrammerAgent (高)**: 必须其在 `PlayerControllerComponent` 和 `CombatComponent` 中实现 **输入延迟埋点**（`PlayerControllerBus::OnInputToAction`）以及 **物理查询计时**（在 `CapsuleCast` 调用前后添加 `AZ_PROFILE_SCOPE` 宏）。没有这些代码级的埋点，我的框架无法采集关键性能数据。
    - **ScriptingAgent (中)**: 我设计的 `runtime_signal_monitor.scriptcanvas` 需要其转换为可运行的 Lua 脚本 (`TelemetryBridge.lua`)，用于监听 EBus 事件并触发日志写入。
    - **QAAgent (低)**: 其在我的遥测框架产出后，需要将性能验证用例（如帧率、Draw Calls）加入其测试计划中。
    - **DevOpsAgent (低)**: 其 CI 脚本可以集成一个简单的步骤：在构建后运行一个空场景的快速基准测试，并将结果与基线对比，如果低于阈值则标记构建为“性能退化”。

- **O3DE/MCP 能力**: 本轮 **不需要任何 MCP 操作**。我的交付物都是纯文档（设计文档和占位报告），不需要打开 O3DE Editor 或 IDE。所有需要在 Editor 或源码中进行的修改（如添加 `AZ_PROFILE_SCOPE`）将由其他 Agent 完成。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): 输入延迟埋点影响帧时间准确性**。
    - **验证方式**: 在 M2 验收时，对比“启用埋点”和“禁用埋点”两种情况下的帧时间。如果差异 > 0.1ms，需要优化埋点逻辑（如改为只在高Latency事件发生时采样，而非每帧）。
    - **缓解措施**: 在 `telemetry_framework.md` 中，明确将 `InputToActionLatency` 标记为 `[LOW_FREQUENCY_SAMPLE]`，建议在攻击键按下时采样，而非每帧更新。

- **风险2 (中): 攻击到反馈延迟的计算精度不够**。
    - **验证方式**: 手动使用高速摄像机录制屏幕（120 FPS），对比“攻击键按下”到“Cube变色”的视觉帧数，与埋点计算值对比。如果误差 > 1帧 (8.3ms)，需要修正时间戳获取方式（例如，统一使用 `AZStd::chrono::high_resolution_clock::now()`）。
    - **缓解措施**: 要求 GameplayProgrammerAgent 在 EBus 事件广播时，统一使用 `AZStd::chrono::system_clock::now()` 获取精确时间戳，避免在不同组件中产生时间基准不一致的问题。

- **风险3 (低): 初始基线报告可能在M1实际运行前被误用**。
    - **验证方式**: 在报告文件名和内容中明确标注 `Milestone 0 (Before M1)`，所有数据均为占位符。
    - **缓解措施**: 在报告头部添加文本说明：“此报告为占位模板，所有实际性能数据需在 M1 验收时由 PerformanceAgent 或 QA 填充”。

- **下一步执行建议**:
    1.  **立即行动**: 输出 `/telemetry/telemetry_framework.md` 和 `/report/PerformanceBaseline.md` 的初始版本。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 和 **ScriptingAgent** 开始工作，他们需要实现我的埋点方案和 Lua 桥接脚本。
    3.  **启动下游**: 我的遥测框架设计完成，可以通知 **QAAgent** 和 **DevOpsAgent**，告诉他们需要在何时、以何种方式采集数据。
    4.  **初始执行**: 在 M1 第一阶段（仅关卡+角色）交付后，由 QA 或 DevOps 手动运行一次 Profiler，采集数据并填入 `/report/PerformanceBaseline.md`。届时我将产出一份包含真实数据的 M1 性能报告。

**本轮输出结束**。我已经定义了我的遥测与分析框架。等待上游 Agent 的代码实现就绪后，我的框架就可接入。
## 2026-04-28T11:13:24.202072+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，TelemetryAgent 已收到工作流启动指令。我已理解 MAF 工作流已由 ProducerAgent 启动，并读取了所有上游上下文和项目长期记忆。

现在，我将根据我的职责（Telemetry Analyst）和对 XXProject 项目的理解，直接输出我的交付物。

---

### 1. 我理解的目标

我的核心目标是建立一个轻量级、非侵入式的**遥测与分析框架**，用于 XXProject 的 M1-M3 原型阶段。该框架将：

1.  **采集运行时原始数据**：在游戏循环的关键节点（如 Attack、Hit、Destroy）埋入毫秒级精度的时间戳和关键事件。
2.  **设定性能基线**：提供一个初始的 `PerformanceBaseline.md` 占位模板，用于记录空场景的性能数据（FPS、帧时间、Draw Calls），作为后续里程碑的对比基准。
3.  **训练异常检测能力**：在我的 `telemetry_framework.md` 设计文档中，明确定义“需要检测的异常模式”（如卡顿、输入延迟、物理过载）及其判定标准（阈值）。这些规则将在后续由 ScriptingAgent 或 C++ 埋点实现。

**关键原则**：保持对游戏性能的影响最小化。我的框架设计成事件驱动（而非每帧轮询），仅在关键事件发生时采样，避免引入额外的帧开销。

### 2. 当前需求如何兼容已有系统

我的框架设计完全基于上游 Agent 已定义的系统和契约，不引入任何新概念或冲突：

- **兼容已有 EBus 契约**：
    - 我监听的 `PlayerControllerBus::OnInputToAction`、`CombatBus::OnAttackHit`、`HealthBus::OnHealthZero` 完全遵循 **SystemDesignerAgent** 在 `SystemBusContract.md` 中的定义。我不会定义任何新的 Bus 事件。
    - 我依赖的 `TransformBus`、`MaterialComponent` 等都是 O3DE 标准 Bus，与既有设计完全一致。

- **兼容性能基线数据**：
    - 我产出的基线报告 (`PerformanceBaseline.md`) 中的指标（FPS, CPU/GPU 时间, Draw Calls）与 **QAAgent** 的测试用例和 **PerformanceAgent** 的评估标准完全对齐。
    - 我定义的 `STUTTERING` 阈值（方差 > 5ms）和 `INPUT_LAG` 阈值（> 150ms）与 **GameDirectorAgent** 的 `AcceptanceCriteria.md` 中对“平滑移动”和“即时反馈”的要求保持一致。

- **兼容项目结构和命名规范**：
    - 我的日志输出路径 (`/log/telemetry_[session_id].log`) 和报告路径 (`/report/performance_summary_[milestone].json`) 符合项目通用的 `/log/` 和 `/report/` 目录约定。
    - 我的事件数据标签（如 `attack_hit_event`、`player_move`）命名规范，与 `CoreLoopSpec.md` 中的机制名称一致，便于关联分析。

### 3. 我要交付的具体清单

在本轮工作流中，我作为 TelemetryAgent 将交付以下两个文档作为初始设计：

#### 交付物 1: `/telemetry/telemetry_framework.md` (遥测框架设计)

**内容要点**：

```markdown
# XXProject 遥测与分析框架

## 1. 目标
定义XXProject原型阶段，运行时数据采集、异常检测和性能基线生成的标准。

## 2. 数据采集架构 (轻量级，事件驱动)
### 2.1 核心采集点 (由 C++ 或 Lua 埋点触发)
- **玩家事件**:
    - `player_move`: 当 `PlayerControllerBus::OnMove` 被触发时，采集一次当前位置（`TransformBus::GetWorldTranslation`）。
    - `player_attack`: 当 `CombatBus::Attack` 被调用时，记录时间戳。
- **战斗交互事件**:
    - `attack_hit_event`: 当 `CombatBus::OnAttackHit` 被广播时，记录时间戳和命中目标实体ID。
    - `target_hit_feedback_event`: 当导致目标变色的反馈逻辑执行时，记录时间戳。用于计算“攻击到反馈延迟”。
    - `target_destroyed`: 当 `HealthBus::OnHealthZero` 被广播时，记录时间戳和目标最终位置。
- **性能事件**:
    - `frame_time_stats`: 在 Profiler 中，通过 `AZ_PROFILE_SCOPE` 宏采集 `main_update`、`physics_tick`、`render_frame` 的耗时。此数据在 QA 手动运行时采集。

### 2.2 数据格式 (CSV)
每个事件采集点输出一行 CSV 数据到 `/log/telemetry_[session_id].log`:
`timestamp, event_type, entity_id, extra_info`
例如:
`1700000001.234, player_move, PlayerCube, (0.5,0.0,0.0)`
`1700000002.567, attack_hit_event, TargetCube_1, (2.0,0.0,0.0)`

## 3. 异常检测规则 (基于运行时信号)
- **`STUTTERING`**: 在1秒的滑动窗口内，帧时间标准差 > 5ms。
- **`PHYSICS_OVERLOAD`**: 单帧 `CapsuleCast` 总耗时 > 5ms (M2阶段) 或 > 1ms (M2阶段以外的场景)。
- **`INPUT_LAG`**: `InputToActionLatency` > 150ms。
- **攻击到反馈延迟异常**: `attack_hit_event` 与 `target_hit_feedback_event` 的时间差 > 50ms (玩家感知的反馈不一致)。

## 4. 数据输出与报告
- **日志文件**: `/log/telemetry_[session_id].log` (CSV格式，便于后续分析)。
- **摘要JSON**: 在每个里程碑结束时，由QA或DevOps通过脚本汇总生成 `/report/performance_summary_[milestone].json`。

## 5. 依赖项
- **C++ 埋点 (GameplayProgrammerAgent)**: 在 `PlayerControllerComponent` 和 `CombatComponent` 中添加 `AZ_PROFILE_SCOPE` 宏和事件记录点。
- **Lua 桥接 (ScriptingAgent)**: 创建 `TelemetryBridge.lua` 脚本，用于监听 EBus 并写入日志（如果C++直接写入，则跳过此步）。
```

#### 交付物 2: `/report/PerformanceBaseline.md` (初始性能基线报告 - 占位)

```markdown
# Performance Baseline - Milestone 0 (Before M1)

## 测试环境
- 硬件: [待填写: Developer PC with RTX 3060]
- 引擎版本: [待填写: O3DE 23.10.0]
- 测试关卡: 空场景 (仅20x20m地面和墙壁)

## 基准数据 (空场景，无角色、无目标)
| 指标 | 目标值 | 实际值 |
| :--- | :--- | :--- |
| 平均FPS | > 120 | [待填写] |
| 最低FPS | > 60 | [待填写] |
| 平均帧时间 | < 8 ms | [待填写] |
| CPU帧时间 | < 4 ms | [待填写] |
| GPU帧时间 | < 5 ms | [待填写] |
| Draw Calls | < 100 | [待填写] |
| 内存占用 | < 1 GB | [待填写] |

## 运行时信号
- [元数据] 无运行时信号采集（等待M1角色控制器完成）。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**:
    - **GameplayProgrammerAgent (高)**: **核心依赖**。必须其在 `PlayerControllerComponent` 和 `CombatComponent` 中实现 **输入延迟埋点**（`PlayerControllerBus::OnInputToAction`）以及 **物理查询计时**（在 `CapsuleCast` 调用前后添加 `AZ_PROFILE_SCOPE` 宏）。没有这些代码级的埋点，我的框架无法采集关键性能数据。这是**阻塞依赖**。
    - **ScriptingAgent (中)**: 我设计的 `runtime_signal_monitor.scriptcanvas` 需要其转换为可运行的 Lua 脚本 (`TelemetryBridge.lua`)，用于监听 EBus 事件并触发日志写入。如果 C++ 直接实现日志写入，则此依赖可降级。
    - **QAAgent (低)**: 其性能验证用例（如帧率、Draw Calls）将依赖我基线报告中的具体数值作为参考。我需要告知其报告的位置和格式。
    - **DevOpsAgent (低)**: 其 CI 脚本可以集成一个步骤：在构建后运行空场景，将结果与基线对比，如果低于阈值则标记为“性能退化”。

- **O3DE/MCP 能力**: 本轮 **不需要任何 MCP 操作**。我的交付物都是纯文档（设计文档和占位报告），不需要打开 O3DE Editor 或 IDE。所有需要在 Editor 或源码中进行的修改（如添加 `AZ_PROFILE_SCOPE`）将由其他 Agent 完成。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): 输入延迟埋点影响帧时间准确性**。
    - **验证方式**: 在 M2 验收时，由 QAAgent 对比“启用埋点”和“禁用埋点”两种情况下的帧时间。如果差异 > 0.1ms，需要优化埋点逻辑（如改为只在高 Latency 事件发生时采样，而非每帧）。
    - **缓解措施**: 在 `telemetry_framework.md` 中明确将 `InputToActionLatency` 标记为 `[LOW_FREQUENCY_SAMPLE]`，建议在攻击键按下时采样，而非在每一帧更新。

- **风险2 (中): 攻击到反馈延迟的计算精度不够**。
    - **验证方式**: 由 QAAgent 手动使用高速摄像机录制屏幕（120 FPS），对比“攻击键按下”到“Cube 变色”的视觉帧数，与我的埋点计算值对比。如果误差 > 1帧 (8.3ms)，需要修正时间戳获取方式（例如，统一使用 `AZStd::chrono::high_resolution_clock::now()`）。
    - **缓解措施**: 要求 GameplayProgrammerAgent 在 EBus 事件广播时，统一使用 `AZStd::chrono::system_clock::now()` 获取精确时间戳，避免在不同组件中产生时间基准不一致的问题。

- **风险3 (低): 初始基线报告可能在 M1 实际运行前被误用**。
    - **验证方式**: 在报告文件名和内容中明确标注 `Milestone 0 (Before M1)`，所有数据均为占位符。
    - **缓解措施**: 在报告头部添加文本说明：“此报告为占位模板，所有实际性能数据需在 M1 验收时由 PerformanceAgent 或 QA 填充”。

- **下一步执行建议**:
    1.  **立即行动**: 输出 `/telemetry/telemetry_framework.md` 和 `/report/PerformanceBaseline.md` 的初始版本。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 和 **ScriptingAgent** 开始工作，他们需要实现我的埋点方案和 Lua 桥接脚本。
    3.  **启动下游**: 我的遥测框架设计完成，可以通知 **QAAgent** 和 **DevOpsAgent**，告诉他们何时、以何种方式采集数据。
    4.  **初始执行**: 在 M1 第一阶段（仅关卡+角色）交付后，由 QA 或 DevOps 手动运行一次 Profiler，采集数据并填入 `/report/PerformanceBaseline.md`。届时我将产出一份包含真实数据的 M1 性能报告。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有需要 Editor 或 IDE 的操作（添加 CPU Profile 宏、创建 Lua 脚本）都将由 `GameplayProgrammerAgent` 和 `ScriptingAgent` 在未来执行。

---

**TelemetryAgent 本轮输出结束**。我已经定义好了遥测与分析框架，并产出了初始性能基线报告占位。等待上游 Agent 的代码实现就绪后，我的框架就可接入并开始采集数据。
