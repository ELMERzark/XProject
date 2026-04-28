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
