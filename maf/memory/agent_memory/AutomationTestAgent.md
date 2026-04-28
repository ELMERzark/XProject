## 2026-04-28T09:29:21.943094+00:00 / 我要做一个第三人称动作原型

### specialist-execution

好的，AutomationTestAgent 已接收任务。作为自动化测试工程师，我将为“第三人称动作原型”创建可重复的自动化测试方案，确保在 M1、M2、M3 里程碑交付时，所有核心功能都能通过自动化手段验证其正确性和稳定性。

---

## 1. 我理解的目标

为“第三人称动作原型”的**三个里程碑（M1、M2、M3）** 分别设计和实现自动化测试脚本，确保：
- **M1（核心骨架）** ：验证角色能在场景中移动、奔跑、跳跃，且 Spring Arm 摄像机跟随正常。
- **M2（游戏性实现）**：验证攻击碰撞检测能命中目标，目标血量能正确扣除，命中反馈（粒子、音效、屏幕震动）能被触发。
- **M3（可交付闭环）**：验证整个测试关卡可加载，所有 Prefab 摆放正确，无阻塞性崩溃，并输出性能基线数据。

测试方式以**无头模式（Headless）模拟输入 + Script Canvas / Lua 脚本验证**为主，必要时编写简单的 C++ 测试组件以支持更精确的状态检测。

---

## 2. 当前需求如何兼容已有系统

这是项目的首个任务，**项目持久记忆中无任何历史数据**。因此，当前需求不构成任何冲突。我将在后续测试方案中主动遵守并依赖已设计或将要产生的系统：

- **数据契约**：我会引用 GameDirectorAgent 定义的 `CoreLoopSpec.md` 中的移动参数（速度、跳跃高度等）、攻击参数（伤害10点、扇形范围2m/60度等）、受击反馈规则（闪白0.1秒、屏幕震动幅度0.05等）作为测试断言的依据。
- **EBus 契约**：我会依赖 SystemDesignerAgent 设计的 `PlayerControllerBus`、`CombatBus`、`HealthBus`、`FeedbackBus` 等总线的具体 Event/Handler 定义。测试脚本将通过 `Bus.Connect` 监听事件或通过 `Bus.Broadcast` 触发事件来模拟输入和检查状态。
- **命名规范**：我会遵守 CreativeDirectorAgent 设定的命名规范（`Player_`、`Env_`、`Target_` 前缀），以确保我的测试代码路径与产出物一致。
- **输入映射**：我会使用 GameplayDesignerAgent 定义的 `InputAbilityMap.md` 中的按键绑定（例如 `WASD` 移动，`Space` 跳跃，`Mouse0` 攻击），在测试脚本中模拟这些按键事件。

**兼容性风险**：如果上述 Agent 的设计文档尚未产出，我的测试设计将处于依赖等待状态。此时我将做保守假设（使用 O3DE 默认映射：`W/S/A/D` 对应 `MoveForward/Back/Left/Right`，`Space` 对应 `Jump`，`Left Mouse Button` 对应 `Attack`），并在后续设计产出后调整脚本。

---

## 3. 我的交付清单

我将产出 `/test/AutoTestPlan.md`（测试计划文档）以及对应的 `/Assets/Scripts/Test_*.scriptcanvas` 或 `/Assets/Scripts/Test_*.lua`（可执行的测试脚本）。

### 交付物 1：`/test/AutoTestPlan.md` - 自动化测试计划

该文档将详细定义每个里程碑需要验证的测试用例、测试方法、环境要求和通过标准。

#### M1 测试用例（核心骨架）

| 测试 ID | 测试名称 | 操作步骤（模拟输入） | 预期结果（断言） | 测试类型 |
| :--- | :--- | :--- | :--- | :--- |
| M1-AT-01 | 角色向前移动 | 模拟按下 `W` 键 2 秒 | 角色位置 Z 不变，X/Y 坐标增加（方向取决于摄像机朝向），速度接近 4.0 m/s（行走）或 7.0 m/s（奔跑） | 功能性 |
| M1-AT-02 | 角色跳跃 | 模拟按下 `Space` 键一次 | 角色位置 Z 坐标瞬间增加（跳跃初速度 6.0 m/s），然后下降回到地面 | 功能性 |
| M1-AT-03 | 摄像机跟随 | 模拟 `WASD` 移动 3 秒 | 摄像机位置与角色位置保持固定偏移，无抖动或卡顿 | 稳定性 |
| M1-AT-04 | 碰撞检测 | 模拟角色移向场景边界墙 | 角色在碰撞边界处停止，不应穿透墙体 | 功能性 |
| M1-AT-05 | 无头帧率基线 | 在空场景静置 5 秒 | 平均帧率 > 30 FPS（目标平台能接受的低限） | 性能 |

#### M2 测试用例（游戏性实现）

| 测试 ID | 测试名称 | 操作步骤（模拟输入） | 预期结果（断言） | 测试类型 |
| :--- | :--- | :--- | :--- | :--- |
| M2-AT-01 | 攻击命中目标 | 模拟角色面向目标，按下 `Attack` 按键1次 | 目标血量减少 10 点（可通过 `HealthBus` 或 `HealthComponent` 的当前血量查询接口验证） | 功能性 |
| M2-AT-02 | 攻击未命中（距离） | 模拟角色距目标 3 米（超出攻击范围 2 米），按下 `Attack` | 目标血量不变 | 功能性 |
| M2-AT-03 | 攻击未命中（角度） | 模拟角色背对目标，按下 `Attack` | 目标血量不变 | 功能性 |
| M2-AT-04 | 攻击命中反馈 | 模拟角色攻击命中目标 | `FeedbackBus::OnHitPlayFX` 事件被广播，检查屏幕震动参数是否匹配（幅度 0.05，频率 1.0） | 逻辑正确性 |
| M2-AT-05 | 目标死亡 | 连续攻击目标 10 次（每次 10 点伤害，目标默认 100 点血量） | 目标消失/销毁，`HealthBus::OnEntityDeath` 事件被广播 | 完整性 |

#### M3 测试用例（可交付闭环）

| 测试 ID | 测试名称 | 操作步骤（模拟输入） | 预期结果（断言） | 测试类型 |
| :--- | :--- | :--- | :--- | :--- |
| M3-AT-01 | 关卡加载完整性 | 在无头模式下加载测试关卡 | 关卡加载无错误 log，所有 Prefab 实例化成功（可通过 `EditorScript` 验证 `LevelPrefab` 的 `Spawned Count`） | 稳定性 |
| M3-AT-02 | 长时间运行稳定性 | 模拟角色循环移动+攻击 120 秒 | 无崩溃、无内存泄漏、平均帧率稳定 | 稳定性/压力 |
| M3-AT-03 | 集成回归 | 顺序执行 M1-AT-01 和 M2-AT-01 | 两个测试均能单独通过，无相互干扰 | 回归 |

### 交付物 2：`Test_PlayerMovement.scriptcanvas`（示例脚本）

本主脚本将使用 O3DE 的 Script Canvas 实现 M1 的一个基本测试（角色向前移动）。它使用以下节点：
- `On Graph Start` -> `Entity Input Request Bus` (模拟按键) -> `Wait (Seconds)` (等待 2 秒) -> `Transform Bus` (获取位置) -> `Compare` (检查 Z 不变，X/Y 变化) -> `Script Debug` (输出结果)。

将来可扩展为 `Test_Combat.scriptcanvas` 和 `Test_LevelLoad.scriptcanvas`。

---

## 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

### 依赖的其他 Agent

| 依赖的 Agent | 依赖的具体内容 | 说明 |
| :--- | :--- | :--- |
| **GameDirectorAgent** | `/design/CoreLoopSpec.md` | 我需要其定义的攻击规则（角度、半径、伤害）、移动参数（速度、跳跃高度）作为断言数值。 |
| **SystemDesignerAgent** | `/design/SystemBusContract.md` | 我需要明确的 `HealthBus::OnHit`、`FeedbackBus::OnHitPlayFX`、`PlayerControllerBus::Move` 等总线的 `Event`/`Handler` 名称和参数类型，才能在测试脚本中监听或触发它们。 |
| **GameplayDesignerAgent** | `/design/InputAbilityMap.md` | 我需要知道具体的按键映射（例如 `MOVE_FORWARD` 绑定到哪个物理键码），以正确模拟输入。 |
| **GameplayProgrammerAgent** | `PlayerControllerComponent.cpp` / `CombatComponent.cpp` | 我需要其确保这些组件在头文件中暴露了必要的 `IFooBus` 接口，以便在脚本中调用。 |
| **PerformanceAgent** | `/report/PerformanceBaseline.md` | 我将在 M1 测试中生成初始性能基线，并与 PerformanceAgent 的基线进行对比验证。 |

### 依赖的 O3DE/MCP 能力

- **脚本系统支持**：需要确认目标构建是否启用了 Lua 或 Script Canvas 支持（默认应开启）。
- **无头模式**：需要确认测试环境支持 O3DE 的无头模式（`--headless` 或类似命令行参数），以便在 CI 中自动执行测试而不需要显式。 —— **dry-run**：我将先产出 Script Canvas 脚本和测试计划，但运行前需要审批，确保无头模式配置正确。
- **模拟输入组件**：需要验证 `System/NativeInput` 或 `VirtualFileSystem` 是否支持在无头模式下注入按键事件。如果不行，我将改为通过 `PlayerControllerBus` 直接调用来模拟输入（通过 `Bus.Broadcast` 发送移动命令）。

---

## 5. 风险、验证方式、下一步执行建议

### 风险与验证方式

| 风险 | 影响 | 验证方式 | 缓解措施 |
| :--- | :--- | :--- | :--- |
| **无头模式下无法正确模拟输入** | M1-AT-01 等测试无法执行 | 在 M1 交付前，先手动验证一次无头模式下是否能通过 Bus 调用移动玩家。 | 转向纯 Bus 调用的测试方案：用 `PlayerControllerBus::Move(Direction, Speed)` 代替真正的按键模拟。 |
| **测试脚本因组件接口未暴露而无法编译/运行** | 阻塞 M2/M3 自动化测试 | 在 GameplayProgrammer 提交 C++ 代码后，手动检查头文件中 Bus 接口是否正确定义。 | 要求在组件头文件中提供 `virtual AZ::ComponentBus* GetFooBus() override` 实现，并明确标注 `Event` 宏。 |
| **长时间运行测试（M3-AT-02）导致测试平台资源耗尽** | CI 管道挂起或无结果 | 先在小规模执行（10秒），再逐步扩展到120秒。 | 设置测试超时（如 130秒），超过时间自动中止并标记失败。 |

### 下一步执行建议

1.  **立即行动**：我将输出 `/test/AutoTestPlan.md` 文档，并草拟 `Test_PlayerMovement.scriptcanvas` 的节点伪代码。
2.  **等待输入**：我需要等待 **SystemDesignerAgent** 和 **GameplayDesignerAgent** 的产出，才能最终确定测试脚本中使用的 Bus 事件名称和按键映射。
3.  **验证依赖**：在 M1 交付前，我将请求 **TechnicalDirectorAgent** 或 **DevOpsAgent** 确认无头模式和环境配置（测试机是否有显卡、渲染管线如何配置等）。
4.  **不需要直接 MCP 操作 Editor 来干高风险事**：我的测试脚本（Script Canvas 或 Lua）不需要在当前阶段直接运行。它们将在 M1/M2/M3 交付后由 DevOpsAgent 或手动触发执行。如果需要运行，我会产出明确的 `run_test.py` 脚本，但需要审批。

---

## 6. 询问（最多3个阻塞问题）

根据询问深度限制（basic, 最多3个阻塞问题），我提出以下问题：

1.  **确认Q1（阻塞级）**：**无头模式下如何模拟用户输入（按键）？**
    - **保守假设**：我将假定在无头模式下不能再使用 `NativeInput` 模拟物理按键，而是改为通过 **`PlayerControllerBus::Move` / `CombatBus::Attack` 等原生 Bus 广播** 来直接驱动角色行为。我需要确认所有核心玩家能力是否都有对应的 Bus 接口暴露。
    - **需要人工确认**：无头模式是否支持模拟物理按键？还是必须用 Bus 调用？如果必须用 Bus，请 SystemDesignerAgent 确保 `PlayerControllerBus`、`CombatBus` 中已包含 `Move()`, `Jump()`, `Attack()` 等事件。

2.  **确认Q2（阻塞级）**：**测试脚本（Script Canvas / Lua）能否在无头模式下执行并获取结果？**
    - **保守假设**：我假设 O3DE 的 Lua 或 Script Canvas 运行时在无头模式下可以正常加载并执行，`ScriptDebug` 节点可以输出结果到日志或控制台。如果不行，测试只能通过 C++ Test Component 来编写。
    - **需要人工确认**：O3DE 的无头模式是否支持挂载 `LuaComponent` 或 `ScriptCanvasComponent` 并触发 `OnStart`？是否支持 `AZ::Console` 输出？

3.  **确认Q3（阻塞级）**：**目标（Target）的血量值能否在测试脚本中直接查询？**
    - **保守假设**：我假设 `HealthComponent` 会暴露一个 `HealthBus::GetCurrentHealth` 的事件或属性，可以在 Script Canvas 或 Lua 中直接读取。
    - **需要人工确认**：是否已设计并实现了 `HealthBus` 的 `OnHit` 和 `GetCurrentHealth` 接口？如果没有，是否允许在测试脚本中通过简单的外部变量或临时组件来观察血量变化（例如绑定 `DebugString` 到目标的血量值）？

---

**结束输出**。我已经明确了我的职责和交付物，并提出了阻塞性问题。一旦收到上述确认，我将更新 `AutoTestPlan.md` 并开始编写测试脚本。
