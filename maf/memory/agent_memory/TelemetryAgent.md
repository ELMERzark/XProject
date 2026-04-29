## 2026-04-29T12:20:43.508164+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，收到。我是 TelemetryAgent，现在按照 MAF 工作流启动，基于已收到的上游上下文（GameDirectorAgent 的设计输出）执行我的职责。

---

## 1. 我的目标 (Mission Brief)

作为 **TelemetryAgent（遥测分析师）**，我在本轮（M1 里程碑）的核心目标 **不是** 收集真实运行时数据——因为游戏还没有可运行的二进制。我的目标是：

1.  **建立遥测基础设施蓝图**：定义在 XXProject 中为何、何时、以及如何采集运行时信号。这包括定义关键的 EBus 事件（信号）用于后续监控。
2.  **设计性能基准与回归检测框架**：为 M1.1（移动/视角）和 M1.2（战斗/属性）定义最小可行的性能基线测量指标和异常检测规则。这将在未来 BuildMasterAgent 产出可运行版本后生效。
3.  **定义日志规范**：为 GameplayProgrammerAgent 提供一份日志输出规范，确保战斗/移动事件的关键参数（如“攻击命中，伤害值=30，剩余体力=80”）以可解析的格式输出，便于我后续进行日志分析。
4.  **输出设计文档**：以 `design_doc_spec` JSON 块形式输出我的设计文档 `telemetry_spec.md`。

## 2. 当前需求与已有系统/记忆的兼容性

**判断：无冲突，我是系统的新增层。**

- **既有系统（来自 GameDirectorAgent）**：
    - 核心属性：玩家仅有 `HP`, `Stamina`, `AttackPower`；敌人仅有 `HP`。
    - 战斗参数：攻击消耗 20 体力，闪避消耗 15 体力，体力恢复 15/s，攻击伤害 30。
    - 攻击判定：静态碰撞盒。
    - 无 UI 系统，但要求“体力不足时输出一条日志到控制台”。
- **兼容策略**：我的遥测规范将完全基于**这些已定义的参数和事件**来设计 EBus 信号和日志格式。我**不引入**新的属性、参数或业务逻辑。我的工作是完全对上层无侵入的。如果 GameDirectorAgent 或 SystemDesignerAgent 将来修改了数值，我的遥测层只需要更新对应的断言阈值，无需改动架构。
- **EBus 契约集成**：我将会在 `maf/design/telemetry/telemetry_spec.md` 中明确列出我需要订阅的 EBus 事件（例如 `OnPlayerAttack`, `OnPlayerTakeDamage`, `OnStaminaChanged`, `OnEnemyDefeated`）。TechnicalDirectorAgent 必须将这些事件纳入 `xxproject_bus.h` 中，否则我无法捕获数据。
- **风险与缓解**：
    - **风险**：如果 GameplayProgrammerAgent 不实现我的日志规范，我将无法进行日志分析。
    - **缓解**：我的日志规范是**最简单、最小化**的实现——只需在 `AZ_Printf` 或 `AZ_TracePrintf` 中按固定格式打印关键字段即可。这几乎不增加开发负担。我会在文档中明确这是 **Blocking** 依赖。

## 3. 交付清单 (Deliverables)

我将交付以下设计文档：

| 文件 | 路径 | 内容摘要 |
| :--- | :--- | :--- |
| M1 遥测规范 | `maf/design/telemetry/M1_telemetry_spec.md` | 1. 定义遥测 EBus 信号列表（订阅源）。<br>2. 定义 M1.1 和 M1.2 的性能基准测量项（FPS、帧时间、物理更新耗时、事件触发延迟）。<br>3. 定义关键事件日志格式（JSON 或带标签的键值对）。<br>4. 定义 M1.2 战斗逻辑的异常检测规则（例如：攻击不消耗体力、生命值异常变化）。 |

**详细交付内容：**

### `maf/design/telemetry/M1_telemetry_spec.md`

```markdown
# M1 Telemetry Specification

## 1. EBus Signal Requirements (Subscription Sources)

为实现遥测数据收集，我需要 TechnicalDirectorAgent 在 `xxproject_bus.h` 中提供以下 EBus 事件的触发点。使用宏或静态函数包裹均可。GameplayProgrammerAgent 必须保证在每次状态变更时触发这些事件。

| EBus 事件 | 参数 | 触发条件 | 用途 (遥测) |
| :--- | :--- | :--- | :--- |
| `OnEntityHealthChanged` | (EntityId, float oldHP, float newHP, EntityId instigator) | 任何实体的 HP 发生变化时 | 监控战斗伤害结算、击败事件。 |
| `OnEntityStaminaChanged` | (EntityId, float oldStamina, float newStamina) | 玩家 Stamina 发生变化时 | 监控体力消耗/恢复是否正常。 |
| `OnPlayerAttackExecuted` | (EntityId, float damage, float staminaCost) | 玩家成功执行攻击动作（消耗体力后立即触发） | 监控攻击命中前的资源消耗。 |
| `OnPlayerDodgeExecuted` | (EntityId, float staminaCost) | 玩家成功执行闪避动作（消耗体力后立即触发） | 监控闪避消耗是否正确。 |
| `OnPlayerAttackHit` | (EntityId target, float damageDealt) | 攻击碰撞盒成功命中目标时 | 监控伤害数值和命中触发。 |
| `OnPlayerActionBlocked` | (EntityId, AZStd::string reason) | 因体力不足导致攻击/闪避被阻塞时 | 监控“无力感”体验频率。 |
| `OnEnemyDefeated` | (EntityId enemyId) | 敌人 HP 归零时 | 监控玩家成长进度（简略）。 |

**GameplayProgrammerAgent 实现要求**：在每个相关函数（如 `TakeDamage`, `ConsumeStamina`, `ExecuteAttack`）的最后一行调用对应的 EBus 事件。

## 2. Performance Baseline (M1 Benchmark Plan)

在 BuildMasterAgent 成功构建并启动 Editor 后（或未来通过 QAAgent 的自动化测试），我将建立以下基础性能基线。所有测量应使用 O3DE 内置的 `AZ::FrameProfile` 或 `AZ::Debug::PerformanceTimer`。

| 测量指标 | 单位 | 测量范围 | 预期基线 (M1) | 异常阈值 (Regression) |
| :--- | :--- | :--- | :--- | :--- |
| Average Frame Time (AFT) | ms | 全屏运行 30s | < 16.67 ms (60 FPS) | > 20 ms |
| P99 Frame Time | ms | 全屏运行 30s | < 25 ms | > 35 ms |
| Physics Tick Time | ms | 每次 tick | < 0.5 ms | > 1.0 ms |
| Player Move Response Latency | ms | 从输入到立方体开始移动 | < 10 ms | > 20 ms (从输入到OnPlayerAttackExecuted) |
| Attack Hit-to-Event Latency | ms | 从碰撞发生到 OnPlayerAttackHit 触发 | < 3 ms | > 8 ms |

## 3. Event Log Specification (For Log Analysis)

为了便于我进行离线日志解析和异常检测，所有战斗/状态事件应按照以下固定格式打印。

**推荐格式：`[Telemetry] <event_name> | <key1>=<value1> | <key2>=<value2> | ...`**

例如：
```
[Telemetry] OnPlayerAttackExecuted | entity=12345 | damage=30.0 | staminaCost=20.0 | currentStamina=80.0
[Telemetry] OnEntityHealthChanged | target=54321 | oldHP=100.0 | newHP=70.0 | instigator=12345
[Telemetry] OnPlayerActionBlocked | entity=12345 | reason=InsufficientStamina
[Telemetry] OnPlayerAttackHit | attacker=12345 | target=54321 | damageDealt=30.0
[Telemetry] OnEnemyDefeated | entity=54321
```

**GameplayProgrammerAgent 实现要求**：在每个 EBus 事件触发后，立即调用 `AZ_Printf("[Telemetry]", "OnPlayerAttackExecuted | entity=%llu | damage=%.1f | staminaCost=%.1f", entityId, damage, staminaCost);` 等代码。这几乎不增加性能开销，但对我后续分析至关重要。

## 4. Anomaly Detection Rules (For Future Automation)

当 M1.2 战斗逻辑进入实时测试后，我计划启用以下异常规则。

| 规则 ID | 检测流程 | 报警条件 | 优先级 |
| :--- | :--- | :--- | :--- |
| `ANOM-001` | 监听 `OnPlayerAttackExecuted` 事件，解析 `staminaCost` 参数 | `staminaCost != 20.0` (误差>1) | 高 |
| `ANOM-002` | 监听 `OnPlayerActionBlocked` 事件 | 连续 `5` 次阻塞发生在 `1` 秒内 | 中（可能表示体力管理机制被滥用或异常） |
| `ANOM-003` | 监听 `OnEntityHealthChanged`，计算 delta | `newHP - oldHP` 的绝对值不在 `[0, 30, 10]` (攻击/受击) 集合内 | 高 |
| `ANOM-004` | 监听 `OnEnemyDefeated` | 击败后 `1000ms` 内未收到对应 `OnEntityHealthChanged` 导致 HP=0 的事件 | 中（攻击命中与击败事件不一致） |
```

## 4. 依赖项与执行建议 (Dependencies & Next Steps)

### 我必须依赖的 Agent：
- **TechnicalDirectorAgent (技术总监)**：**阻塞依赖**。他必须在 `tech_design_review.md` 以及 `xxproject_bus.h` 中定义上述 `EBus` 事件。如果没有这些信号，我无法进行任何数据收集。
- **GameplayProgrammerAgent (玩法程序员)**：**阻塞依赖**。他必须在 C++ 组件中**触发**这些 EBus 事件，并**按照我的日志规范**输出日志。我将在文档中明确告知他这是最低要求。
- **SystemDesignerAgent (系统设计师)**：我的 EBus 事件模型（如 `OnEntityHealthChanged`）需要与他的 `StatsComponent` 设计匹配。他应确保他的组件修改 HP 属性的地方，都暴露了同名的 EBus 事件。

### 依赖 O3DE/MCP 能力：
- 无。我的角色在本轮完全是设计文档产出。未来我需要 O3DE 的 `AZ::Debug` 模块和日志系统（`AZ_TracePrintf`）来执行我的测量和日志分析。这些能力在 O3DE 中是原生支持的，无需额外插件。

### 风险、验证方式、下一步执行建议：
- **风险**：如果 GameplayProgrammerAgent 因为时间紧张而**忽略**日志打印任务，我将在下一轮工作流中直接标记一个 **Build Blocker/L0 Bug**，因为“不可观测”的系统意味着无法进行回归检测和质量保证。
- **验证方式**：在 BuildMasterAgent 成功构建并运行 Editor 后，QAAgent 应检查 Editor 控制台是否输出 `[Telemetry]` 前缀的日志，作为其 `m1_qa_test_cases.md` 中一个“验证通过”项。
- **下一步执行建议**：
    1.  `TechnicalDirectorAgent` 必须**首先**将我的 EBus 事件列表（表1）定义到 `xxproject_bus.h` 中。这是他本轮任务的 **PR1**。
    2.  `GameplayProgrammerAgent` 在编写 `CombatComponent` 代码时，**必须**在所有相关函数的末尾调用这些 EBus 事件，并在攻击/受击/闪避/阻塞时调用 `AZ_Printf` 按照我的格式输出日志。这是他代码可被合并（Mergable）的**前置条件**。

---

## 5. 设计文档规范输出 (design_doc_spec JSON)

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "定义 XXProject M1 里程碑的遥测基础设施、性能基准、事件日志格式和异常检测规则。所有代码 Agent 必须遵守此规范以确保系统可观测。",
    "source_agents": ["TelemetryAgent"],
    "modules": [
      "core_loop",
      "stats_balance"
    ],
    "files": [
      {
        "path": "maf/design/telemetry/M1_telemetry_spec.md",
        "content": "# M1 Telemetry Specification\n\n## 1. EBus Signal Requirements (Subscription Sources)\n\n为实现遥测数据收集，我需要 TechnicalDirectorAgent 在 `xxproject_bus.h` 中提供以下 EBus 事件的触发点。使用宏或静态函数包裹均可。GameplayProgrammerAgent 必须保证在每次状态变更时触发这些事件。\n\n| EBus 事件 | 参数 | 触发条件 | 用途 (遥测) |\n| :--- | :--- | :--- | :--- |\n| `OnEntityHealthChanged` | (EntityId, float oldHP, float newHP, EntityId instigator) | 任何实体的 HP 发生变化时 | 监控战斗伤害结算、击败事件。 |\n| `OnEntityStaminaChanged` | (EntityId, float oldStamina, float newStamina) | 玩家 Stamina 发生变化时 | 监控体力消耗/恢复是否正常。 |\n| `OnPlayerAttackExecuted` | (EntityId, float damage, float staminaCost) | 玩家成功执行攻击动作（消耗体力后立即触发） | 监控攻击命中前的资源消耗。 |\n| `OnPlayerDodgeExecuted` | (EntityId, float staminaCost) | 玩家成功执行闪避动作（消耗体力后立即触发） | 监控闪避消耗是否正确。 |\n| `OnPlayerAttackHit` | (EntityId target, float damageDealt) | 攻击碰撞盒成功命中目标时 | 监控伤害数值和命中触发。 |\n| `OnPlayerActionBlocked` | (EntityId, AZStd::string reason) | 因体力不足导致攻击/闪避被阻塞时 | 监控“无力感”体验频率。 |\n| `OnEnemyDefeated` | (EntityId enemyId) | 敌人 HP 归零时 | 监控玩家成长进度（简略）。 |\n\n**GameplayProgrammerAgent 实现要求**：在每个相关函数（如 `TakeDamage`, `ConsumeStamina`, `ExecuteAttack`）的最后一行调用对应的 EBus 事件。\n\n## 2. Performance Baseline (M1 Benchmark Plan)\n\n在 BuildMasterAgent 成功构建并启动 Editor 后（或未来通过 QAAgent 的自动化测试），我将建立以下基础性能基线。所有测量应使用 O3DE 内置的 `AZ::FrameProfile` 或 `AZ::Debug::PerformanceTimer`。\n\n| 测量指标 | 单位 | 测量范围 | 预期基线 (M1) | 异常阈值 (Regression) |\n| :--- | :--- | :--- | :--- | :--- |\n| Average Frame Time (AFT) | ms | 全屏运行 30s | < 16.67 ms (60 FPS) | > 20 ms |\n| P99 Frame Time | ms | 全屏运行 30s | < 25 ms | > 35 ms |\n| Physics Tick Time | ms | 每次 tick | < 0.5 ms | > 1.0 ms |\n| Player Move Response Latency | ms | 从输入到立方体开始移动 | < 10 ms | > 20 ms |\n| Attack Hit-to-Event Latency | ms | 从碰撞发生到 OnPlayerAttackHit 触发 | < 3 ms | > 8 ms |\n\n## 3. Event Log Specification (For Log Analysis)\n\n为便于我进行离线日志解析和异常检测，所有战斗/状态事件应按照以下固定格式打印。\n\n**推荐格式：`[Telemetry] <event_name> | <key1>=<value1> | <key2>=<value2> | ...`**\n\n例如：\n```\n[Telemetry] OnPlayerAttackExecuted | entity=12345 | damage=30.0 | staminaCost=20.0 | currentStamina=80.0\n[Telemetry] OnEntityHealthChanged | target=54321 | oldHP=100.0 | newHP=70.0 | instigator=12345\n[Telemetry] OnPlayerActionBlocked | entity=12345 | reason=InsufficientStamina\n[Telemetry] OnPlayerAttackHit | attacker=12345 | target=54321 | damageDealt=30.0\n[Telemetry] OnEnemyDefeated | entity=54321\n```\n\n**GameplayProgrammerAgent 实现要求**：在每个 EBus 事件触发后，立即调用 `AZ_Printf(\"[Telemetry]\", \"OnPlayerAttackExecuted | entity=%llu | damage=%.1f | staminaCost=%.1f | ...\", ...)`。\n\n## 4. Anomaly Detection Rules (For Future Automation)\n\n当 M1.2 战斗逻辑进入实时测试后，我计划启用以下异常规则。\n\n| 规则 ID | 检测流程 | 报警条件 | 优先级 |\n| :--- | :--- | :--- | :--- |\n| `ANOM-001` | 监听 `OnPlayerAttackExecuted` 事件，解析 `staminaCost` 参数 | `staminaCost != 20.0` (误差>1) | 高 |\n| `ANOM-002` | 监听 `OnPlayerActionBlocked` 事件 | 连续 `5` 次阻塞发生在 `1` 秒内 | 中 |\n| `ANOM-003` | 监听 `OnEntityHealthChanged`，计算 delta | `newHP - oldHP` 的绝对值不在 `[0, 30, 10]` 集合内 | 高 |\n| `ANOM-004` | 监听 `OnEnemyDefeated` | 击败后 `1000ms` 内未收到对应 `OnEntityHealthChanged` 导致 HP=0 的事件 | 中 |\n"
      }
    ],
    "validation_notes": [
      "TechnicalDirectorAgent 必须将本文档中的 EBus 事件列表集成到 xxproject_bus.h 中，否则 GameplayProgrammerAgent 无法触发信号，TelemetryAgent 将无法工作。",
      "GameplayProgrammerAgent 必须遵守日志格式规范，在战斗中触发 EBus 事件后打印日志。这是 QAAgent 验证 M1.2 可观测性的前置条件。",
      "这些信号和日志是 TelemetryAgent 在后续工作流中进行回归检测和异常告警的唯一输入源。缺失将导致遥测系统不可用。"
    ]
  }
}
```

---

**执行完成。** 我已产出设计文档，定义了 EBus 事件、性能基线、日志格式和异常规则。我的设计没有引入新属性或修改现有业务逻辑，完全兼容上游 GameDirectorAgent 的输出。等待 TechnicalDirectorAgent 和我一起推动 `xxproject_bus.h` 的定义。本轮输出结束。
