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
| Player Move Response Latency | ms | 从输入到立方体开始移动 | < 10 ms | > 20 ms |
| Attack Hit-to-Event Latency | ms | 从碰撞发生到 OnPlayerAttackHit 触发 | < 3 ms | > 8 ms |

## 3. Event Log Specification (For Log Analysis)

为便于我进行离线日志解析和异常检测，所有战斗/状态事件应按照以下固定格式打印。

**推荐格式：`[Telemetry] <event_name> | <key1>=<value1> | <key2>=<value2> | ...`**

例如：
```
[Telemetry] OnPlayerAttackExecuted | entity=12345 | damage=30.0 | staminaCost=20.0 | currentStamina=80.0
[Telemetry] OnEntityHealthChanged | target=54321 | oldHP=100.0 | newHP=70.0 | instigator=12345
[Telemetry] OnPlayerActionBlocked | entity=12345 | reason=InsufficientStamina
[Telemetry] OnPlayerAttackHit | attacker=12345 | target=54321 | damageDealt=30.0
[Telemetry] OnEnemyDefeated | entity=54321
```

**GameplayProgrammerAgent 实现要求**：在每个 EBus 事件触发后，立即调用 `AZ_Printf("[Telemetry]", "OnPlayerAttackExecuted | entity=%llu | damage=%.1f | staminaCost=%.1f | ...", ...)`。

## 4. Anomaly Detection Rules (For Future Automation)

当 M1.2 战斗逻辑进入实时测试后，我计划启用以下异常规则。

| 规则 ID | 检测流程 | 报警条件 | 优先级 |
| :--- | :--- | :--- | :--- |
| `ANOM-001` | 监听 `OnPlayerAttackExecuted` 事件，解析 `staminaCost` 参数 | `staminaCost != 20.0` (误差>1) | 高 |
| `ANOM-002` | 监听 `OnPlayerActionBlocked` 事件 | 连续 `5` 次阻塞发生在 `1` 秒内 | 中 |
| `ANOM-003` | 监听 `OnEntityHealthChanged`，计算 delta | `newHP - oldHP` 的绝对值不在 `[0, 30, 10]` 集合内 | 高 |
| `ANOM-004` | 监听 `OnEnemyDefeated` | 击败后 `1000ms` 内未收到对应 `OnEntityHealthChanged` 导致 HP=0 的事件 | 中 |
