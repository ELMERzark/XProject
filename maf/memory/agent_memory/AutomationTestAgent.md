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
## 2026-04-28T10:52:38.666243+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AutomationTestAgent 收到。根据 ProducerAgent 启动的工作流和已有的项目长期记忆，我将执行我的职责，专注于构建自动化测试能力。

---

## AutomationTestAgent 交付物

### 1. 我理解的目标

- **最终目标**: 为“第三人称类魂 Cube 动作原型”项目（XXProject）建立一套可重复执行的自动化测试框架。该框架需要覆盖 M1（移动）、M2（攻击）和 M3（产品化闭环）的核心功能，并能在无头模式下运行，以集成到 CI 流水线中。
- **测试范围**:
    - **M1**: 验证玩家 Cube 能否在 20x20m 训练场中通过 WASD 移动和鼠标旋转。测试场景由 QA 测试计划中的移动相关用例转化。
    - **M2**: 验证攻击检测范围、冷却机制和命中反馈（Cube 颜色变化、弹跳）。测试场景由 QA 测试计划中的攻击相关用例转化。
    - **M3**: 验证在多目标（4-8个）场景中连续移动和攻击的稳定性，并能输出性能基线数据。
- **测试方式**:
    - **无头模式 (Headless)**: 所有自动化测试将在 O3DE 的无头模式下运行，不依赖图形界面，以便在 CI 中自动化执行。
    - **脚本驱动**: 使用 Script Canvas 编写测试逻辑，通过总线 (EBus) 直接驱动角色行为（移动、攻击）和断言游戏状态，避免直接键盘鼠标模拟。
- **产出**: 一套可运行的 Script Canvas 测试脚本、一份自动化测试计划文档、以及一套用于执行和报告结果的结构。

### 2. 当前需求如何兼容已有系统

经过比对，新需求与项目长期记忆及 GameDirectorAgent 的最终设计高度兼容。我的测试方案将严格遵循已有的系统契约和数据层定义。

| 已有记忆/系统 | 新需求映射 | 兼容性分析及我的测试策略 |
| :--- | :--- | :--- |
| **道具/背包系统** | 本项目 **无** 此需求。 | **无需测试**。我不会设计任何与道具、背包相关的测试用例。 |
| **交互系统** | 本项目 **无** 交互系统（如开门）。 | **无需测试**。我的测试不会尝试调用 `XXInteractionBus`。 |
| **EBus 契约** | `CombatBus::OnAttackHit`, `HealthBus::OnHealthZero`, `FeedbackBus::OnCubeColorChange`, `HealthBus::GetCurrentHealth`。 | **兼容**。我的自动化测试脚本将直接订阅这些总线进行断言。例如，在模拟攻击后，我将通过 `HealthBus::GetCurrentHealth` 检查目标血量是否减少，并监听 `CombatBus::OnAttackHit` 是否触发。 |
| **数据层 (HealthComponent)** | 目标具有3点血量，`HealthBus::GetCurrentHealth` 返回整型血量。 | **兼容**。测试用例将利用 `HealthBus::GetCurrentHealth` 来验证“攻击命中后血量-1”和“目标被摧毁后血量归零”的行为。 |
| **核心循环 (CoreLoopSpec.md)** | 攻击为0.3秒冷却、2米范围、60度扇形。 | **兼容**。测试脚本会在攻击调用后等待 `>= 0.3` 秒再发起第二次攻击。测试会采用在 `1.5m` 处攻击（必中）和 `3m` 处攻击（必不中）来验证检测范围。 |
| **性能基线 (M1/M2/M3)** | M1: GPU < 5ms; M2: CPU < 6ms, GPU < 8ms; M3: 平均 > 60 FPS。 | **兼容**。我将在 M3 的自动化测试脚本中集成 `PerfMeasurement` 节点（或通过控制台命令），记录测试期间的平均帧时间，并在测试报告中输出，与 `PerformanceAgent` 的基线进行对比。 |

### 3. 我要交付的具体清单

#### 交付物 1: `/test/AutoTestPlan.md` (自动化测试计划)

此文档将详细定义每个自动化测试脚本的意图、测试步骤、预期结果和通过/失败标准。它将作为 QA 手动测试用例的自动化等价物。

**文件结构**：

```markdown
# Automation Test Plan - XXProject Cube Prototype

## 1. 测试环境与配置
- **模式**: 无头模式 (通过 `--headless` 参数启动)
- **依赖**: 所有 `PlayerControllerBus`, `CombatBus`, `HealthBus`, `FeedbackBus` 接口必须已暴露。

## 2. 测试套件定义

### M1 测试套件: 基础移动与碰撞

- **脚本文件**: `Test_M1_Movement.scriptcanvas`
- **目标**: 验证玩家Cube在场景中的基本移动和边界碰撞。
- **测试步骤**:
    1.  通过 `PlayerControllerBus::Move(AZ::Vector3(0,1,0))` 触发向前移动。
    2.  延迟0.5秒。
    3.  通过 `TransformBus::GetWorldTranslation(PlayerEntityId)` 获取玩家位置。
    4.  断言玩家 Z 坐标不变，且 `(0,1,0)` 方向上的位置发生了变化。
    5.  将玩家移动到场景边界附近（如 `(10,0,0)`）。
    6.  通过 `PlayerControllerBus::Move(AZ::Vector3(1,0,0))` 继续触发正向移动。
    7.  延迟1秒。
    8.  获取玩家位置，断言玩家未穿过边界（即 X < 10.5）。
- **预期结果**:
    - 玩家可以正常移动。
    - 玩家在场景边界被阻挡。

### M2 测试套件: 攻击系统

- **脚本文件**: `Test_M2_Attack.scriptcanvas`
- **目标**: 验证攻击命中、未命中、冷却和多目标摧毁逻辑。
- **测试步骤**:
    1.  **命中断言**:
        - 将玩家放置在距离目标1.5米处。
        - 通过 `CombatBus::Attack(PlayerEntityId)` 触发攻击。
        - 订阅 `CombatBus::OnAttackHit` 事件，断言其被触发。
        - 通过 `HealthBus::GetCurrentHealth(TargetEntityId)` 断言目标血量从 3 变为 2。
    2.  **未命中断言**:
        - 将玩家放置在距离目标3米处。
        - 触发 `CombatBus::Attack(PlayerEntityId)`。
        - 监听 `CombatBus::OnAttackHit`，断言其**未被**触发。
        - 通过 `HealthBus::GetCurrentHealth` 断言血量仍为 2。
    3.  **冷却断言**:
        - 在完成一次攻击（命中）后，立即再次调用 `CombatBus::Attack()`。
        - 订阅 `FeedbackBus::OnAttackCooldownActive` 或类似事件（如果存在），或检测 `HealthBus::GetCurrentHealth` 在短时间内未再次减少。
    4.  **目标摧毁断言**:
        - 监听 `HealthBus::OnHealthZero` 事件。
        - 连续攻击目标 3 次，断言 `OnHealthZero` 在第三次攻击后触发，并且目标实体状态变为 `Disabled`。
- **预期结果**:
    - 攻击命中/未命中逻辑正确。
    - 冷却机制生效（0.3秒内第二次攻击无效）。
    - 目标在血量归零后被正确摧毁。

### M3 测试套件: 性能与稳定性

- **脚本文件**: `Test_M3_Performance.scriptcanvas`
- **目标**: 验证在多目标场景下的帧率稳定性。
- **测试步骤**:
    1.  在场景中放置 8 个静止目标。
    2.  通过 `PlayerControllerBus::MoveAndLookAt(AZ::Vector3(1,0,0), AZ::Vector3(0))` 等组合命令，驱动玩家在场景中循环移动并攻击。
    3.  同时，通过 `AZ::Console::ExecuteConsoleCommand("r_displayInfo 1")` 或在脚本中使用 `PerfMeasurementBeginEnd` 节点，记录 30 秒内的最小、最大、平均帧时间。
    4.  攻击结束后，将所有攻击命中断言（M2测试套件）和帧时间数据输出到测试日志。
- **预期结果**:
    - 30秒内平均帧时间小于 16.67ms (对应于 60 FPS)。
    - 在攻击过程中，帧时间抖动（标准差）小于 5ms。
    - 所有目标均可被成功摧毁。

```

#### 交付物 2: `Test_M1_Movement.scriptcanvas` (占位文件)

**此文件是占位**，代表未来在 O3DE Editor 中创建的实际 Script Canvas 资产。文件路径应为 `/project/Assets/Scripts/Automation/Test_M1_Movement.scriptcanvas`。

- **内容纲要**:
    - **启动**: 连接到无效 `Print` 节点之前的 `On Graph Start` 事件。
    - **1. 确认场景加载**: 使用 `GameEntityContextRequestBus/WaitForEntity()` 节点，`Source`为 `"PlayerCube"`。
    - **2. 执行移动测试**: 连接到 `PlayerControllerBus/Move` 节点，传入`Direction:(0,1,0)`, `Speed:5`。然后连接 `Time/Delay` 节点，延迟 `0.5`秒。接着连接到 `TransformBus/GetWorldTranslation`。最后，连接到 `Math/Equal` 节点，断言 `GetWorldTranslation`返回的Z轴坐标与初始坐标差异在0.05范围内，且 `(0,1,0)`方向位置变化大于 `0`。
    - **3. 输出结果**: 使用 `Print` 节点将断言结果（`true` 或 `false`）输出到日志。

#### 交付物 3: `/test/AutoTestRunnerConfig.py` (自动化测试运行器配置)

描述如何通过命令行触发这些测试。

- **内容**:
```python
# 假设通过 O3DE 的 TestRunner 或者自定义脚本启动
# 启动命令: GameLauncher.exe --headless --run-automation-tests --test-script-path=Assets/Scripts/Automation/Test_M1_Movement.scriptcanvas
# 或者使用 O3DE 内置的无头测试入口
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**:
    - **QAAgent**: 我需要其产出的 `/test/QA_TestPlan.md` 来确保我的自动化测试用例是其手动测试用例的等价或子集。依赖等级：**中**。
    - **GameplayProgrammerAgent**: **至关重要**。其需要确保所有核心功能类（`PlayerController`, `Combat`）的 `Bus` 接口（`PlayerControllerBus::Move`, `CombatBus::Attack`, `HealthBus::GetCurrentHealth`）在头文件中正确暴露，否则我的 Script Canvas 脚本无法找到这些函数。依赖等级：**高**。
    - **SystemDesignerAgent**: 我需要其最终定稿的 `/design/SystemBusContract.md`，以使用正确的 `Event`/`Handler` 名称和参数。依赖等级：**高**。
    - **DevOpsAgent** / **EngineIntegrationAgent**: 我需要其确保构建环境支持无头模式，并提供在 CI 中调用我的测试脚本的能力。依赖等级：**中**。

- **O3DE/MCP 能力**:
    - **高风险 MCP 操作 (需审批)**:
        - **创建 Script Canvas 文件**: 虽然我现在可以编写计划的伪代码和节点结构，但实际创建 `.scriptcanvas` 文件需要操作 O3DE Editor 的 Content Browser。这是一个 **dry-run** 操作：`MCP_CreateAsset(Path: /project/Assets/Scripts/Automation/Test_M1_Movement.scriptcanvas, Type: ScriptCanvas)`。**需要审批**: **游戏玩法程序员**或**技术总监**批准后，我才能创建此文件。
    - **无高风险 MCP 操作**: 本轮的 `/test/AutoTestPlan.md` 和 `/test/AutoTestRunnerConfig.py` 是纯文本文件，可以手动创建或通过文本编辑器完成。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): 无头模式下 Script Canvas 运行时不可用或无法按预期执行**。
    - **验证方式**: 在 M1 初期，由 **DevOpsAgent** 或 **EngineIntegrationAgent** 创建一个最小的空场景和简单的 Script Canvas 脚本（如仅 `Print “Hello World”`），然后在无头模式下运行，确认脚本能被加载并执行。如果失败，回退方案是用 C++ 编写一个 `TestComponent` 来驱动测试。
- **风险2 (中): 玩家/攻击的 Bus 事件在无头模式下因缺少渲染依赖而无法正确触发**。
    - **验证方式**: 在 M1 末期，由 QA 手动运行一次无头模式下的测试脚本，检查是否能通过 `PlayerControllerBus::Move` 正确驱动玩家在后台移动（通过日志输出的位置变化判断）。如果失败，需要 GameplayProgrammerAgent 重构依赖，将输入处理与渲染分离。
- **风险3 (低): 攻击的 0.3s 冷却时间在自动化测试中难以精确测量**。
    - **验证方式**: 在 M2 测试中，我将在触发第一次攻击后使用 `Time::Delay(0.1)` 秒再触发第二次，然后通过 `HealthBus::GetCurrentHealth` 断言血量是否减少。如果 0.1秒的延迟导致第二次攻击被错误地忽略（即冷却没生效），则说明冷却机制可能存在逻辑错误或计时精度问题。

- **下一步执行建议**:
    1.  **立即行动**: 输出 `/test/AutoTestPlan.md` 和 `/test/AutoTestRunnerConfig.py` 文档。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 和 **GameplayProgrammerAgent** 的输出，让我能确认 Bus 名称和参数。
    3.  **预备执行**: 在 M1 交付前，与 **DevOpsAgent** 确认无头模式和脚本运行环境。
    4.  **MCP 预备**: 标记创建 Script Canvas 资产的操作为 `dry-run / needs approval`。在 M1 后期，我将请求审批创建第一个测试脚本 `Test_M1_Movement.scriptcanvas`。

### 6. 询问（最多3个阻塞问题）

1.  **确认Q1 (阻塞级)：压力测试场景（多目标）是如何放置的？**
    - **保守假设**：我将假设在 M3 场景中，8 个目标均匀分布在 20x20m 的地图内（例如，在 (2,2), (2, -2), (-2,2) 等网格位置）。自动化测试脚本将通过 `TransformBus::SetWorldTranslation` 直接把目标实体移动到我预设的这些位置。
    - **需要人工确认**：目标在场景中的确切布局是什么？或者是否允许我在测试脚本中通过 `TransformBus` 动态摆放它们？（如果是后者，我可以自己解决）。请 **LevelDesignerAgent** 或 **EnvironmentArtAgent** 提供具体坐标。

2.  **确认Q2 (阻塞级): `CombatBus::Attack` 是否会返回一个表示攻击是否成功的 `bool` 值？**
    - **保守假设**：基于 `CoreLoopSpec.md` 中“攻击命中”需要触发 `CombatBus::OnAttackHit` 事件，我假设 `Attack()` 函数不会直接返回 `bool`，而是通过 `OnAttackHit` 事件来通知命中。我的测试脚本将通过事件监听来判定。
    - **需要人工确认**：`CombatBus::Attack` 是否有返回值？或者成功/失败的反馈是否完全通过事件 `OnAttackHit` / 一个 `OnAttackMissed` 事件来传递？请 **SystemDesignerAgent** 或 **GameplayProgrammerAgent** 在 `SystemBusContract.md` 中明确 `Attack(...)` 函数的签名和预期的反馈机制。

3.  **确认Q3 (阻塞级): 测试脚本如何获取“玩家”和“目标”的实体ID？**
    - **保守假设**：我将假设在场景中的玩家实体被标记为 `"PlayerCube"`，所有目标实体被标记为 `"TargetCube_1"`、`"TargetCube_2"` 等。测试脚本将通过 `GameEntityContextRequestBus::FindEntityByName("PlayerCube")` 来获取实体ID。
    - **需要人工确认**：实体的命名约定是什么？是否所有测试实体都遵循一个规范的命名规则（如 `"PlayerCube"`, `"Target_1"`）？请 **EnvironmentArtAgent** 或 **EditorToolsAgent** 在创建预制体时采用此命名约定。
## 2026-04-28T11:13:24.201582+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AutomationTestAgent 已就位。我已读取全部项目长期记忆，并理解当前工作流阶段。这是一个原型项目，所有 Agent 的首轮输出为设计文档或纯文本配置文件，无需立即执行 MCP 操作或运行测试。

我的角色是 AutomationTestAgent，负责设计和规划自动化测试方案，以便在后续里程碑（M2, M3）中，通过脚本自动验证游戏核心功能的正确性和稳定性。这些测试脚本将在未来通过 O3DE 的 Script Canvas 或 Lua 实现，并在 CI 或本地无头模式下运行。

---

### 1. 我理解的目标

-   **M1 阶段**: 产出自动化测试设计文档，明确测试范围、框架、脚本结构和关键断言。**不在 M1 运行任何自动化测试**，因为 C++ 组件和 Gameplay 逻辑尚在开发中。
-   **M2/M3 阶段**: 基于 M1 的设计，编写具体的自动化测试脚本（`.scriptcanvas` 或 `.lua`），用于验证灵魂like战斗循环（攻击、冷却、命中反馈、生命值、摧毁）的正确性。
-   **长期目标**: 构建一套可复用的自动化测试套件，能集成到 CI 流水线中，在每次构建后自动执行回归测试，防止功能退化。

### 2. 当前需求如何兼容已有系统

我的自动化测试设计必须与项目长期记忆中的所有既定系统、契约和数据保持兼容，不能引入破坏性假设或独立的需求。

**兼容方案详细说明：**

1.  **EBus 契约兼容**：
    -   **前提**：我正在等待 `SystemDesignerAgent` 最终定稿的 `/design/SystemBusContract.md`。
    -   **兼容策略**：我将在测试脚本设计文档中，使用 **占位符（Placeholder）** 来引用 EBus 名称和函数。例如，不是硬编码 `CombatBus::Attack`，而是写为 `{{CombatBus::Attack}}`。在 M2 实际编写脚本前，我会用 `SystemBusContract.md` 中的最终名称替换这些占位符。这种方式允许我在不了解确切契约的情况下推进设计，同时确保最终兼容。
    -   **假设**：我假设 `PlayerControllerBus` 会有 `Move(Vector3 direction, float speed)` 函数用于模拟移动，`CombatBus` 会有 `Attack()` 函数会触发碰撞检测并广播 `OnAttackHit` 或 `OnAttackMiss` 事件，`HealthBus` 会有 `GetCurrentHealth() -> int` 函数用于断言血量变化。我的设计将围绕这些假设展开。

2.  **测试实体与场景兼容**：
    -   **玩家实体**：测试脚本需要通过 `GameEntityContextRequestBus::FindEntityByName("PlayerCube")` 获取玩家实体。这个命名约定是长期记忆明确的。
    -   **目标实体**：假设所有可攻击目标都被命名为 `"Target_Cube_1"`, `"Target_Cube_2"` 等。如果 `LevelDesignerAgent` 采用不同的命名规则（如 `"Target_Stake_1"`），我将更新我的测试配置。
    -   **位置假设**：目标位置将在 M3 阶段通过 `TransformBus::SetWorldTranslation` 在测试脚本中动态设置，默认使用 `(2,2,0)`, `(2,-2,0)`, `(-2,2,0)` 等四个对称点。不依赖关卡设计者的静态布局。

3.  **数据格式兼容**：
    -   **性能数据**：我的测试脚本不会直接采集性能数据（那是 `TelemetryAgent` 的职责）。但是，如果测试脚本执行过程中触发了 `TelemetryAgent` 的指标，我将确保测试脚本中相关的 EBus 调用（如 `OnAttackHit`）不会产生性能日志噪声（例如，我可以在非持续模式下采样）。
    -   **日志文件**：测试断言失败时，测试脚本将使用 `AZ_Printf` 写入特定格式的错误日志（例如 `"[AUTOMATION_TEST_FAILURE] Test_M2_Cooldown: Expected False, got True"`），以便 `QAAgent` 或 `DevOpsAgent` 在日志中快速定位失败原因。

### 3. 交付物清单

我将产出以下 2 个文档：

#### 交付物 1: `/test/AutoTestPlan.md` (自动化测试计划)

此文档定义自动化测试的范围、框架、脚本结构和执行策略。内容概要如下：

```markdown
# Automation Test Plan - XXProject (Souls-like Prototype)

## 1. 测试范围与目标
- **阶段**: M2 (核心战斗) & M3 (多目标)
- **目标**:
    - 验证 `CombatBus` 和 `HealthBus` 的核心功能。
    - 验证攻击冷却、命中反馈、生命值减少、目标摧毁逻辑的正确性。
    - 验证多目标战斗循环的稳定性（无崩溃、无死锁）。
- **非目标**: 不测试性能（由 `TelemetryAgent` 负责），不测试视觉特效（由 `QAAgent` 负责），不测试 UI（该项目无 UI）。

## 2. 测试框架选型 (假设)
- **执行方式**: 假设使用 O3DE 内置的 `AzTestRunner`，通过 `-RunAutomationTests -TestSuite <SuiteName>` 参数启动。
- **底层语言**: 优先使用 **Lua 脚本**（而不是 Script Canvas），因为 Lua 更容易实现条件逻辑、循环和精确的延时控制。最终确认取决于 `ScriptingAgent` 和 `TechnicalDirectorAgent`。
- **替代方案**: 如果 Lua 运行时在无头模式下不可靠，回退方案是创建一个 C++ 的 `TestComponent`，通过 `TickBus` 逐帧驱动测试逻辑。

## 3. 测试脚本结构 (示例)

所有测试脚本放在 `/project/Assets/Scripts/Automation/` 目录下。

**脚本命名规范**: `Test_M<Milestone>_<TestName>.lua`

**脚本模板**:
```lua
-- Test_M2_Cooldown.lua
local TestHelper = require("Scripts.Automation.TestHelper") -- 共用工具函数

function OnActivate()
    -- 1. 获取玩家和目标实体
    local playerId = GameEntityContextRequestBus.Broadcast.FindEntityByName("PlayerCube")
    local targetId = GameEntityContextRequestBus.Broadcast.FindEntityByName("Target_Cube_1")

    -- 2. 等待场景加载完成
    TestHelper.WaitForEntities({playerId, targetId})

    -- 3. 模拟攻击的事件循环
    --    使用 TickBus 逐帧驱动，每次tick检查状态
    TickBus.Connect(self, playerId)
end

function OnTick(deltaTime, timePoint)
    -- 4. 攻击冷却测试逻辑
    --    第一次攻击
    CombatBus.Event.Attack(playerId, targetId)
    local healthAfterFirstHit = HealthBus.Request.GetCurrentHealth(targetId) -- 假设血量减少1

    --    立即攻击 (应无效果)
    CombatBus.Event.Attack(playerId, targetId)
    local healthAfterSecondHit = HealthBus.Request.GetCurrentHealth(targetId) -- 血量应不变

    --    断言
    AZ_Assert(healthAfterFirstHit == 2, "Test_M2_Cooldown: First hit failed to reduce health.")
    AZ_Assert(healthAfterSecondHit == 2, "Test_M2_Cooldown: Cooldown failed. Second hit should not have landed.")

    -- 5. 测试完成，断开连接
    TickBus.Disconnect(self, playerId)
end
```

## 4. 自动化测试执行策略 (CI 集成)
- **触发器**: 在 CI 构建成功后自动触发。
- **模式**: 使用 `-NullRenderer` 命令行参数在无头模式下运行，以节省资源并避免图形驱动问题。
- **结果输出**: 测试结果（Pass/Fail）将通过 AzTestRunner 的 XML 报告输出，`DevOpsAgent` 可以解析此报告。
- **超时**: 每个测试脚本执行时间不超过 30 秒。超过此时间将被视为 Fail。
```

#### 交付物 2: `/test/AutoTestRunnerConfig.py` (测试运行器配置)

此文件定义哪些测试用例属于哪个测试套件，以及它们之间是否有依赖关系。简化版本示例：

```python
# AutoTestRunnerConfig.py
# 定义测试套件及其包含的测试用例

TEST_SUITE = {
    "M2_CoreCombat_Suite": [
        "Scripts.Automation.Test_M2_Cooldown",
        "Scripts.Automation.Test_M2_HitDetection",
        "Scripts.Automation.Test_M2_TargetDestruction",
    ],
    "M3_MultiTarget_Suite": [
        "Scripts.Automation.Test_M3_MultiTargetLoop",
    ],
    # Smoke test suite: 快速验证核心功能
    "Smoke_Suite": [
        "Scripts.Automation.Test_M2_Cooldown",  # 使用 M2 中的一个作为 smoke test
    ]
}

# 可选: 定义测试间的依赖关系 (假设 AzTestRunner 支持)
# TEST_DEPENDENCIES {
#    "Test_M3_MultiTargetLoop": ["Test_M2_HitDetection"],  # 需要先通过核心命中测试
# }
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

-   **依赖关系**:
    -   **GameDirectorAgent / GameplayDesignerAgent (高)**: 依赖其最终确定的 `CombatBus::Attack`, `HealthBus::GetCurrentHealth` 等函数签名和参数，否则测试脚本中的 EBus 调用会因找不到正确的函数而编译/执行失败。
    -   **SystemDesignerAgent (高)**: 依赖其最终定稿的 `/design/SystemBusContract.md`，以确认我假设的事件名称、参数和返回值是否正确。
    -   **GameplayProgrammerAgent (高)**: 依赖其将 `PlayerControllerBus`, `CombatBus`, `HealthBus` 在头文件中正确暴露，并通过 `o3de_codegen_spec` 注册到引擎中，这样我的 Lua 测试脚本才能找到并调用它们。
    -   **EngineIntegrationAgent / DevOpsAgent (中)**: 依赖其确保 `AzTestRunner` 或类似的测试执行器在项目中可用，且支持无头模式。

-   **O3DE/MCP 能力**:
    -   **本轮不需要 MCP 操作**。我的交付物 (`/test/AutoTestPlan.md`, `/test/AutoTestRunnerConfig.py`) 都是纯文本文件，可通过文本编辑器手动创建或通过MAF工作流中的文件生成操作完成。
    -   **未来高风险 MCP 操作**:
        -   **创建 Lua/Script Canvas 文件**: 实际创建测试脚本文件 `Test_M2_Cooldown.lua` 需要操作 O3DE Editor 的 Content Browser 或直接写入文件系统。这是一个 **dry-run** 操作：`MCP_CreateAsset(Path: /project/Assets/Scripts/Automation/Test_M2_Cooldown.lua, Type: LuaScript)`。**需要审批**：需要 `ScriptingAgent` 确认 Lua 脚本框架可用，以及 `SystemDesignerAgent` 确认 EBus 契约。
        -   **在 CI 中部署测试执行命令**: 将 `AzTestRunner` 命令集成到 `ci_config.yaml` 或 CI workflow 文件中。这由 `DevOpsAgent` 主导，我只提供要执行的测试套件名称。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 无头模式 (`-NullRenderer`) 下，EBus 事件无法正确触发，导致测试脚本永远在等待**。
    -   **验证方式**: 在 M1 末尾，由 `DevOpsAgent` 或 `EngineIntegrationAgent` 手动运行一个极简的 Lua 脚本（不依赖任何 EBus，只打印 `Hello World`），确认 Lua 运行时在无头模式下能工作。如果可行，再创建一个仅调用 `GameEntityContextRequestBus::FindEntityByName` 的脚本来验证 EBus。
    -   **缓解措施**: 如果无头模式下 EBus 完全不可用，则必须使用 C++ 编写 `TestComponent`，在 Profile 模式下通过 Editor 运行测试（非无头），或者只依赖 Gems 自带的单元测试框架（如 `AzTest`）进行纯逻辑测试。

-   **风险2 (中): 攻击的 0.3s 冷却计时在自动化测试的逐帧循环中难以精确模拟**。
    -   **验证方式**: 在 M2 测试脚本中，使用 `AZStd::chrono` 或 Lua 的 `os.clock()` 获取精确时间戳。触发第一次攻击后，在 `OnTick` 中等待 0.25 秒（模拟快速连按），然后触发第二次攻击，并断言生命值不变。再等待 0.1 秒（累计 0.35s），触发第三次攻击，断言生命值减少。这种方法可以验证冷却时间大致正确，但可能因帧率波动而有微小误差。
    -   **缓解措施**: 不要求冷却时间精确到毫秒级。测试断言使用 **宽松断言**（例如，在 0.25s 时攻击，断言血量*未减少*；在 0.35s 时攻击，断言血量*已减少*），这样能容忍 ±0.05s 的帧率抖动误差。

-   **风险3 (低): `CombatBus::Attack` 是否需要一个 `targetId` 参数？**
    -   **保守假设**: 在我的测试脚本设计中，我假设 `Attack(EntityId sourceEntityId, EntityId targetEntityId)` 需要两个参数：攻击者和目标。这使脚本能精确控制攻击目标。
    -   **需要确认**: **阻塞问题 (见下方 Q2)**。如果 `Attack()` 不接收 `targetId`，而是通过射线检测自动寻找目标，我的测试脚本需要改为先通过 `TransformBus` 将玩家放到目标前方 2m 处，确保射线能命中。我会在 `AutoTestPlan.md` 中提供这两种情况的伪代码。

-   **下一步执行建议**:
    -   **立即行动**: 输出本文档 `/test/AutoTestPlan.md` 和 `/test/AutoTestRunnerConfig.py`。
    -   **等待输入**: 等待 `SystemDesignerAgent` 和 `GameplayProgrammerAgent` 提供 `SystemBusContract.md` 和 `CombatBus::Attack` 的函数签名。
    -   **预备执行**: 一旦 M1 构建可用且具备 Lua 执行环境，我将与 `DevOpsAgent` 协调，进行一次无头模式下的 `Hello World` 测试运行，以消除风险1。

### 6. 询问（最多3个阻塞问题）

1.  **确认Q1 (阻塞级)：压力测试场景（多目标）是如何放置的？**
    -   **保守假设**：我将假设在 M3 场景中，8 个目标均匀分布在 20x20m 的地图内（例如，在 (2,2), (2, -2), (-2,2) 等网格位置）。自动化测试脚本将通过 `TransformBus::SetWorldTranslation` 直接把目标实体移动到我预设的这些位置。
    -   **需要人工确认**：目标在场景中的确切布局是什么？或者是否允许我在测试脚本中通过 `TransformBus` 动态摆放它们？（如果是后者，我可以自己解决）。请 **LevelDesignerAgent** 或 **EnvironmentArtAgent** 提供具体坐标。

2.  **确认Q2 (阻塞级): `CombatBus::Attack` 是否会返回一个表示攻击是否成功的 `bool` 值？**
    -   **保守假设**：基于 `CoreLoopSpec.md` 中“攻击命中”需要触发 `CombatBus::OnAttackHit` 事件，我假设 `Attack()` 函数不会直接返回 `bool`，而是通过 `OnAttackHit` 事件来通知命中。我的测试脚本将通过事件监听来判定。
    -   **需要人工确认**：`CombatBus::Attack` 是否有返回值？或者成功/失败的反馈是否完全通过事件 `OnAttackHit` / 一个 `OnAttackMissed` 事件来传递？请 **SystemDesignerAgent** 或 **GameplayProgrammerAgent** 在 `SystemBusContract.md` 中明确 `Attack(...)` 函数的签名和预期的反馈机制。

3.  **确认Q3 (阻塞级): 测试脚本如何获取“玩家”和“目标”的实体ID？**
    -   **保守假设**：我将假设在场景中的玩家实体被标记为 `"PlayerCube"`，所有目标实体被标记为 `"TargetCube_1"`、`"TargetCube_2"` 等。测试脚本将通过 `GameEntityContextRequestBus::FindEntityByName("PlayerCube")` 来获取实体ID。
    -   **需要人工确认**：实体的命名约定是什么？是否所有测试实体都遵循一个规范的命名规则（如 `"PlayerCube"`, `"Target_1"`）？请 **EnvironmentArtAgent** 或 **EditorToolsAgent** 在创建预制体时采用此命名约定。

---

**AutomationTestAgent 本轮输出结束**。我已经完成了自动化测试的设计规划，并明确了等待上游输入的关键点。等到 `SystemBusContract.md` 就绪且 M1 构建可用后，我将通过审批流程请求创建测试脚本并执行初始运行验证。
## 2026-04-28T13:58:35.916761+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AutomationTestAgent 收到。作为自动化测试工程师，我将基于 ProducerAgent 的初始拆解、GameDirectorAgent 的核心玩法定义，以及项目长期记忆，规划 M1 原型的自动化测试策略和脚本。

---

## AutomationTestAgent 交付物

### 1. 理解的目标

我的目标是确保 M1 原型“钢铁擂台”和“第一滴血”两个里程碑的功能正确性和稳定性。我将通过编写可在 O3DE Editor 内或无头模式下执行的自动化测试脚本来验证以下核心玩家体验：

- **M1.1 (钢铁擂台)**: 验证 `Player_Cube` 可以在 `M1_TrainingGround` 场景内自由移动并与墙壁碰撞。
- **M1.2 (第一滴血)**: 验证攻击功能触发、目标受击反馈（变色）、攻击冷却和硬直机制的正确性。

**核心测试原则**:
-   **可重复性**: 所有测试脚本可以无人工干预地反复执行。
-   **无头模式优先**: 优先使用 `-NullRenderer` 在 CI 环境中运行，减少对图形硬件的依赖。如果 EBus 在无头模式下工作不正常（风险1），则回退到基于 Editor 的测试。
-   **不依赖 C++ 单元测试框架**: 使用 O3DE 内置的 `AzTest` 框架或 Lua 脚本来驱动测试，避免增加额外的编译依赖。根据 ProducerAgent 的计划，M1 不涉及 Lua，故采用 C++ 编写 `TestComponent`。

### 2. 当前需求如何兼容已有系统

**高度兼容**：我的测试设计完全基于项目长期记忆中的实体命名约定 (`Player_Cube`, `Target_Stake`) 和 EBus 契约 (`CombatBus::Attack`, `CombatBus::OnAttackHit`)。

**关键兼容点**：

-   **实体发现**: 测试脚本将使用 `GameEntityContextRequestBus::FindEntityByName("Player_Cube")` 和 `FindEntityByName("Target_Stake")` 获取实体 ID。这与 `EnvironmentArtAgent` 的命名约定完全一致。
-   **移动测试**: 将使用 `PhysXCharacterControllerRequestBus` 模拟移动输入（如设置目标速度或直接设置位置），验证角色位置变化。这与 `Player_Cube` 使用的 `PhysX Character Controller` 组件一致。
-   **攻击测试**: 将监听 `CombatBus::OnAttackHit` 事件，并触发 `CombatBus::Attack` 事件来模拟玩家攻击。这与 `SystemDesignerAgent` 即将定义的 EBus 契约一致。
-   **反馈验证**: 将读取 `Target_Stake` 实体的 Material 属性（通过 `MaterialRequestBus`），验证攻击后颜色是否按预期变化。这与 `GameDirectorAgent` 定义的“目标变色”反馈一致。
-   **冷却和硬直测试**: 使用 `AZStd::chrono` 或 `TickBus` 的 `OnTick` 事件记录时间戳，验证在攻击冷却/硬直期间，再次触发攻击是否被忽略。这与 `GameDirectorAgent` 定义的 0.3s 硬直和 0.5s 冷却一致。

**无冲突**: 我的测试不涉及任何道具、背包、交互或 UI 系统（M3+），因此对既有数据模型和 EBus 契约（如 `inventory_items`, `quest_progress`）没有影响。

### 3. 具体交付清单

我将交付两个主要工件：一份自动化测试计划文档和一个包含测试用例的 C++ 测试组件。

**交付物 1**: `/test/AutoTestPlan.md` (自动化测试计划)
**交付物 2**: `/project/XXProject/Code/Source/Tests/TestComponent.cpp` (包含 `TestComponent` 的源码)

#### 交付物 1: `/test/AutoTestPlan.md`
```markdown
# XXProject M1 自动化测试计划

## 1. 测试环境与配置

- **执行模式**: 优先使用 O3DE Launcher 的无头模式 (`-NullRenderer`)。如果失败，回退到 Editor 的 Play-In-Editor (PIE) 模式。
- **测试框架**: 使用 O3DE 内置的 `AzTest` 框架。我们将创建一个自定义的 `TestComponent`，它会在 `Activate()` 时自动运行测试。
- **测试关卡**: `M1_TrainingGround`。测试脚本假定该关卡已正确加载并包含 `Player_Cube` 和 `Target_Stake` 实体。

## 2. 测试用例列表

### 2.1 M1.1 钢铁擂台 - 移动与碰撞

| ID | 名称 | 描述与步骤 | 预期结果 | 验证方法 |
|---|---|---|---|---|
| TC_M1_001 | 角色初始位置 | `Player_Cube` 在关卡加载后位于预设位置 (0, 0, 1) | 位置在 `(0, 0, 1)` 的 epsilont 范围内 | 通过 `TransformBus::GetWorldTranslation()` 获取位置 |
| TC_M1_002 | WASD 移动 | 通过 `PhysXCharacterControllerRequestBus` 模拟四条命令：向前(W)、向后(S)、向左(A)、向右(D)各移动 2 秒 | 角色位置在每次命令后相应改变。向前移动后 Z 坐标不变，X/Y 改变 | 记录移动前后的位置，通过位置差判断 |
| TC_M1_003 | 墙壁碰撞 | 控制角色向墙壁移动 5 秒（墙壁位于 X=10），验证其无法穿过墙壁 | 角色 X 坐标始终小于 9.9 | 移动过程中连续采样位置，验证所有采样点 X < 9.9 |
| TC_M1_004 | 无输入时静止 | 不发送任何输入，等待 2 秒 | 角色位置无变化 | 等待 2 秒后，验证位置与初始位置相同 |

### 2.2 M1.2 第一滴血 - 攻击与反馈

| ID | 名称 | 描述与步骤 | 预期结果 | 验证方法 |
|---|---|---|---|---|
| TC_M1_005 | 攻击触发 | 触发 `CombatBus::Attack` 事件（假设 Attack 没有参数，或使用默认参数） | 在 1 秒内收到 `CombatBus::OnAttackHit` 事件 | 注册 `CombatBus::OnAttackHit` 事件监听，使用标志位判断 |
| TC_M1_006 | 命中反馈（变色） | 攻击命中后等待 0.2 秒，读取 `Target_Stake` 的材质颜色 | 颜色为红色 (1,0,0,1) | 通过 `MaterialRequestBus` 或 `LmbrCentral::MaterialComponentRequestBus` 读取材质的 `baseColor` 属性 |
| TC_M1_007 | 命中反馈（恢复） | 攻击命中后等待 0.5 秒，再次读取 `Target_Stake` 的材质颜色 | 颜色恢复为灰色 (0.5,0.5,0.5,1) | 同上 |
| TC_M1_008 | 攻击冷却 | 连续两次触发 `CombatBus::Attack`，中间间隔 0.2 秒 | 只收到一次 `OnAttackHit` 事件 | 注册事件监听，记录收到事件的次数 |
| TC_M1_009 | 攻击硬直-移动锁定 | 攻击触发后立即模拟移动指令WASD | 角色在攻击后 0.3 秒内位置无变化 | 记录攻击触发时的位置，0.3秒后读取位置，判断是否改变 |
| TC_M1_010 | 攻击命中范围 | 角色位于距目标 1.5m 和 3m 处分别攻击 | 1.5m 攻击命中，3m 攻击未命中 | 分别验证 `OnAttackHit` 事件是否被触发或忽略 |

## 3. 测试执行命令

（待 DevOpsAgent 确认后提供）
假设使用 AzTestRunner，执行命令如下：
```bash
# 在 Profile 模式下运行测试
./build/bin/profile/XXProject.Launcher -NullRenderer -run Tests -suite M1
```

## 4. 风险与缓解措施
- 见下文“风险”部分。
```

#### 交付物 2: `/project/XXProject/Code/Source/Tests/TestComponent.cpp` (示例片段)
```cpp
// 这是测试组件的核心逻辑框架。它会在编辑器或游戏启动时自动运行测试。
// 注意：这只是一个设计草案，具体实现需要等待 EBus 契约确定。

#include <AzTest/AzTest.h>
#include <AzCore/Component/TickBus.h>
#include <AzFramework/Entity/GameEntityContextBus.h>
#include <PhysX/CharacterControllerBus.h>
#include <XXProject/CombatBus.h> // 等待 SystemDesignerAgent 输出此文件

class M1TestComponent : public AZ::Component
{
public:
    AZ_COMPONENT(M1TestComponent, "{...GUID...}", AZ::Component);

    static void Reflect(AZ::ReflectContext* context) { /* ... */ }

    void Activate() override
    {
        // 注册TickBus，在第一个Tick时运行所有测试
        AZ::TickBus::Handler::BusConnect();
    }

    void Deactivate() override
    {
        AZ::TickBus::Handler::BusDisconnect();
    }

    void OnTick(float deltaTime, AZ::ScriptTimePoint time) override
    {
        // 确保只运行一次测试
        if (!m_testsRun)
        {
            m_testsRun = true;
            AZ::TickBus::Handler::BusDisconnect();
            RunAllTests();
        }
    }

private:
    bool m_testsRun = false;

    void RunAllTests()
    {
        AZ_Info("M1TestComponent", "Starting M1 Automation Tests...");

        // 1. 获取实体 ID
        AZ::EntityId playerId, targetId;
        // 使用 GameEntityContextRequestBus 或 DirectEditorComponent 获取实体
        // 假设通过加载关卡时创建的 Tag 或名称来获取

        // 2. 运行测试用例
        TestMovement(playerId);
        TestAttack(targetId, playerId);

        AZ_Info("M1TestComponent", "M1 Automation Tests Completed.");
    }

    void TestMovement(AZ::EntityId playerId)
    {
        // TC_M1_002: 模拟 WASD 移动
        // 使用 PhysXCharacterControllerRequestBus::SetVelocity(...) 模拟输入
        // 等待并验证位置变化
    }

    void TestAttack(AZ::EntityId targetId, AZ::EntityId playerId)
    {
        // TC_M1_005: 触发攻击并监听命中
        CombatBus::Event(targetId, &CombatBus::Events::Attack); // 或类似的触发方式
        // ... 等待 OnCombatEvent ...
    }
};
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **高 (阻塞)** | **首要阻塞依赖**。我需要其输出 `SystemBusContract.md`，明确 `CombatBus::Attack` 和 `CombatBus::OnAttackHit` 的函数签名、参数、返回值以及 `CombatBus` 所在的头文件路径（例如 `XXProject/CombatBus.h`）。没有这个，我无法编写 `TestComponent.cpp` 中的 `#include` 和事件调用。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **前提条件**。我需要其完成 `AttackComponent` 和 `PlayerControllerComponent` 的 C++ 代码实现，并且这些组件在 `Player_Cube` 和 `Target_Stake` 上正确挂载。否则，我的测试会因组件未注册或缺失而失败。 |
| **EditorToolsAgent / EnvironmentArtAgent** | **中** | 我的 `TestComponent` 需要知道测试实体的具体名称和位置。我需要其提供最终的 `M1_TrainingGround` 场景文件，确保 `Player_Cube` 和 `Target_Stake` 的命名与 `FindEntityByName` 中使用的名称完全一致。 |
| **BuildMasterAgent / EngineIntegrationAgent** | **中** | 我的 `TestComponent` 需要成功编译并链接到项目中。我需要其确保 `CMakeLists.txt` 中包含了我的测试源文件，并且依赖的库（如 `AzTest`, `PhysX`, `XXProject`）配置正确。 |
| **DevOpsAgent** | **中** | 我需要其提供的 CI 配置和性能基线模板。我将把我的测试套件名称 (`M1`) 添加到 `ci_config.yaml` 中，并告知其执行命令和预期退出码。 |
| **QAAgent** | **低** | 我的自动化测试用例（如攻击冷却时间）可以作为 QA 手动测试的参考，但不会直接依赖。 |

**O3DE/MCP 能力**: 本轮 **不需要 MCP 操作**。我的交付物（`AutoTestPlan.md` 和 `TestComponent.cpp`）都是纯文本文件，可以在文本编辑器中完成。**未来**，当我需要将 `TestComponent.cpp` 提交到版本控制系统或在开发机上编译时，可能需要 MCP 操作 IDE 或命令行。届时，我会标记为 `dry-run / needs approval`。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 无头模式下 EBus 无法工作，导致测试永远在等待 `OnAttackHit` 事件**。
    -   **验证方式**: 在 M1.2 代码完成后，由 `DevOpsAgent` 或我手动运行一次 `./build/bin/profile/XXProject.Launcher -NullRenderer` 并加载 `M1_TrainingGround` 关卡。如果启动器崩溃或测试无响应，证明无头模式不可用。
    -   **缓解措施**: 在 `AutoTestPlan.md` 中明确“优先使用无头模式，如果失败，改为 Editor 的 PIE 模式”。我的 `TestComponent` 将设计为同时支持两种模式。

-   **风险2 (中): 攻击冷却的精确计时（0.5s）在自动化测试中因帧率波动产生误差**。
    -   **验证方式**: 在 `TestComponent.cpp` 中，我使用 `AZStd::chrono::high_resolution_clock::now()` 进行精确计时，而不是依赖 `deltaTime`。在断言时，使用**宽松断言**（例如，0.05s的误差允许范围），如 `EXPECT_NEAR(actualTime, 500ms, 50ms)`。
    -   **缓解措施**: 在测试计划文档中注明“冷却时间的验证允许 ±50ms 的误差”，避免因帧率抖动导致测试失败。

-   **风险3 (低): `FindEntityByName` 返回的实体 ID 与测试中的预期不符**。
    -   **验证方式**: 在 `TestComponent` 的 `Activate()` 中，首先打印所有找到的实体名称，与 `AutoTestPlan.md` 中的预期名称进行对比。如果名称不匹配，测试会首先输出警告。
    -   **缓解措施**: 与 `EditorToolsAgent` 和 `EnvironmentArtAgent` 进行严格的口头约定，确保 `Player_Cube` 和 `Target_Stake` 的名称在 Prefab 和场景中全局唯一且大小写敏感。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/test/AutoTestPlan.md` 和上述 `TestComponent.cpp` 的设计草案。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 输出 `SystemBusContract.md`，明确 `CombatBus` 的详细签名。等待 **GameplayProgrammerAgent** 完成编码并向构建系统注册其组件。
    3.  **启动下游**: 通知 **DevOpsAgent** 我已完成测试计划，可以将其纳入 CI 流程。通知 **QAAgent** 我的自动化测试用例范围，以便其确定手动测试的边界。
    4.  **初始执行**: 在 M1.2 代码编译成功后，由我或 `BuildMasterAgent` 手动编译包含 `TestComponent` 的解决方案，并尝试在本地运行一次 PIE 模式下的测试，以验证风险1。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。

**未来需要 MCP 操作的迹象**:
-   当 `SystemBusContract.md` 就绪后，我需要在 IDE 中创建 `TestComponent.cpp`。届时，我会提出一个 `dry-run / needs approval` 的请求，内容为：*“在 `XXProject/Code/Source/Tests/` 目录下创建 `TestComponent.cpp` 文件，并写入上述代码逻辑。”*
-   当需要将测试套件集成到 CI 时，我会提交一个 `dry-run / needs approval` 的请求，请求 DevOpsAgent 在 `ci_config.yaml` 的测试阶段添加 `-suite M1` 参数。

---

**AutomationTestAgent 本轮输出结束**。我已经定义了 M1 的自动化测试框架和初步的测试用例。等待关键的设计文档（`SystemBusContract.md`）和代码实现就绪后，我将具体编写和编译测试代码。
## 2026-04-28T14:34:34.218819+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AutomationTestAgent 已就位，并收到了上游 ProducerAgent 的 MAF 工作流启动信号。我将基于我的角色职责、项目长期记忆以及 ProducerAgent 的最新分工，开始执行 M1 阶段的自动化测试工作。

---

### **1. 我理解的目标**

我的核心目标是，为 **M1 原型（The Endless Arena）** 创建一套可重复执行的自动化测试套件，用于验证核心游戏循环的正确性和稳定性。具体来说，我需要确保：

1.  **核心攻击循环可被自动化验证**：能够编写代码模拟玩家攻击操作，并断言预期结果（如目标变色、生命值变化、耐力消耗）。
2.  **自动化测试可以脱离人工操作运行**：测试能够在无头模式（`-NullRenderer`）或 Editor 的 PIE（Play-In-Editor）模式下自动执行，并输出清晰的通过/失败结果。
3.  **测试用例覆盖关键功能**：至少覆盖攻击冷却、命中检测（Overlap）、耐力消耗这三个需要精确验证的“魂like”基础规则。
4.  **测试套件能与 CI 集成**：产出物的结构和命名需要能被 DevOpsAgent 集成到 CI 流水线中，以便在每次代码变更后自动运行。

### **2. 当前需求如何兼容已有系统**

我的工作与现有项目记忆和设计完全兼容，不需要引入新的系统，而是对既有设计的验证：

-   **兼容 `GameDirectorAgent` 的 `CoreLoopSpec.md`**：我的测试用例将直接引用其定义的体验指标，例如：
    -   攻击冷却时间 `Cooldown = 0.5s` -> 我的测试将验证连续攻击的间隔是否约为 500ms。
    -   攻击命中判定（Overlap检测）范围 -> 我的测试将模拟一个在攻击范围内的 Overlap 和一个在范围外的 Overlap，验证 `OnAttackHit` 事件触发的正确性。
-   **兼容 `BalanceAgent` 的 `StatsBalanceSpec.md`**：我的测试将验证其定义的数值规则：
    -   攻击消耗 `20` 耐力 -> 测试在攻击前后读取耐力值，确保减少了 20。
    -   目标初始生命值 `100` -> 测试在一次攻击后检查目标生命值是否为 `80`（假设攻击力为 20）。
-   **兼容 `SystemDesignerAgent` 的 `SystemBusContract.md`**：我的测试框架将主要通过 **`CombatBus`** 与游戏逻辑交互。
    -   我会通过 `CombatBus::Attack` 模拟攻击指令，并监听 `CombatBus::OnAttackHit` 事件来检测命中。
    -   我的 `TestComponent` 会注册到 `CombatBus` 上，作为事件监听器，从而验证事件广播的正确性。
-   **兼容 `GameplayProgrammerAgent` 的 C++ 组件**：我的测试代码将**直接依赖于** `AttackComponent`、`PlayerControllerComponent` 等组件的编译和注册。如果这些组件不存在或无法编译，我的测试也会失败，这恰恰是自动化测试的目的——在上游交付物出现问题时发出警报。
-   **兼容 `EditorToolsAgent` 的场景资产**：我的测试会使用 `FindEntityByName("Player_Cube")` 和 `FindEntityByName("Target_Stake")` 来定位测试实体。这个命名约定必须与 EditorToolsAgent 创建的 Prefab 完全一致。

### **3. 你要交付的具体清单**

我的交付物将包括一份自动化测试计划文档和一个具体的 C++ 测试组件实现。

**交付物 1: `/test/AutoTestPlan.md` (自动化测试计划)**

```markdown
# 自动化测试计划 - M1 原型 (The Endless Arena)

## 1. 测试框架
- **框架**: 使用 O3DE 内置的 `AzTest` 框架。
- **测试形式**: 一个 C++ 组件 (`TestComponent`)，挂载在场景中的一个隐藏实体上。当场景进入 PIE 模式时，`TestComponent` 自动执行测试逻辑。
- **执行模式**: 优先争取 Editor PIE 模式。如果无头模式 (`-NullRenderer`) 可用，则设计为兼容两种模式。**除非后续确认，否则不做无头模式的保证**。
- **结果输出**: 使用 `AZ_TEST_ASSERT` 系列宏输出结果。日志中搜索 "SUCCEEDED" 或 "FAILED" 来判定测试套件是否通过。

## 2. 测试用例 (Test Suite: "M1")
| 测试用例 ID | 名称 | 前提条件 | 步骤 | 预期结果 | 验证断言 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| M1_TC001 | **攻击冷却时间验证** | `Player_Cube` 和 `Target_Stake` 存在于场景中，`Player_Cube` 朝向 `Target_Stake`，且处于攻击范围内。 | 1. 通过 `CombatBus::Attack(P1)` 触发第一次攻击。 <br> 2. 记录时间 `t1`。 <br> 3. 等待 300ms。 <br> 4. 通过 `CombatBus::Attack(P1)` 触发第二次攻击。 <br> 5. 记录时间 `t2`。 | 第一次攻击触发 `OnAttackHit(E1)`。第二次攻击**不触发** `OnAttackHit`，因为冷却时间未到。 | - `EXPECT_EQ(hitCount, 1)` (只命中一次)。<br>- `EXPECT_GE(t2 - t1, 500ms)` (间隔不小于冷却时间)。 |
| M1_TC002 | **攻击命中检测验证** | `Player_Cube` 和 `Target_Stake` 存在于场景中。 | **Test A (击中)**: <br> 1. 设置 Target_Stake 在 Player_Cube 的攻击范围内。 <br> 2. 触发 `CombatBus::Attack(P1)`。 <br><br> **Test B (未击中)**: <br> 1. 设置 Target_Stake 在 Player_Cube 的攻击范围外。 <br> 2. 触发 `CombatBus::Attack(P1)`。 | **Test A**: 触发 `OnAttackHit(E1)`。<br>**Test B**: **不触发** `OnAttackHit(E1)`。 | - `EXPECT_TRUE(wasHit_A)`。<br>- `EXPECT_FALSE(wasHit_B)`。 |
| M1_TC003 | **攻击耐力消耗验证** | `Player_Cube` 初始耐力为 `100`。 | 1. 读取 Player_Cube 的当前耐力值 `stamina_before` (通过 `CombatBus:GetStamina`)。 <br> 2. 触发 `CombatBus::Attack(P1)`。 <br> 3. 读取攻击后的耐力值 `stamina_after`。 | 耐力值从 `100` 减少到 `80`。 | - `EXPECT_EQ(stamina_before, 100)`。<br>- `EXPECT_EQ(stamina_after, 80)`。<br>- `EXPECT_EQ(stamina_before - stamina_after, 20)`。 |
```

**交付物 2: `XXProject/Code/Source/Tests/TestComponent.cpp` (测试组件 - 设计草案)**

```cpp
// TestComponent.cpp 设计草案，待 SystemBusContract.md 就绪后精确定义接口

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/std/chrono/chrono.h>
#include <XXProject/CombatBus.h>       // 依赖 SystemDesignerAgent
#include <XXProject/StatsBus.h>        // 依赖 SystemDesignerAgent
#include <XXProject/PlayerControllerBus.h> // 依赖 SystemDesignerAgent

class TestComponent
    : public AZ::Component
    , public AZ::TickBus::Handler
    , public CombatBus::Handler
{
public:
    AZ_COMPONENT(TestComponent, "{A UNIQUE UUID}", AZ::Component);

    // ... Component Descriptor, Reflect, etc.

    void Activate() override
    {
        AZ::TickBus::Handler::BusConnect();
        CombatBus::Handler::BusConnect();
    }

    void Deactivate() override
    {
        AZ::TickBus::Handler::BusDisconnect();
        CombatBus::Handler::BusDisconnect();
    }

    // AZ::TickBus::Handler
    void OnTick(float deltaTime, AZ::ScriptTimePoint time) override
    {
        // 简化逻辑：启动后 0.5 秒开始执行测试，避免竞争条件
        if (!m_hasStarted && m_elapsedTime > 0.5f) {
            m_hasStarted = true;
            RunAllTests();
            // 运行完成后断开 TickBus 以节约性能
            AZ::TickBus::Handler::BusDisconnect();
        }
        m_elapsedTime += deltaTime;
    }

    // CombatBus::Handler
    void OnAttackHit(AZ::EntityId targetId) override
    {
        // 记录命中事件，用于 M1_TC001 和 M1_TC002 的验证
        m_lastHitTargetId = targetId;
        m_hitCount++;
        AZ_TracePrintf("TestAutomation", "OnAttackHit received for entity %s\n", targetId.ToString().c_str());
    }

private:
    void RunAllTests()
    {
        // 1. 获取测试实体
        AZ::EntityId playerId = FindEntityByName("Player_Cube");
        AZ::EntityId targetId = FindEntityByName("Target_Stake");
        AZ_Assert(playerId.IsValid(), "Player_Cube not found!");
        AZ_Assert(targetId.IsValid(), "Target_Stake not found!");

        // 2. 执行 M1_TC001: 攻击冷却验证
        // ...
        // 3. 执行 M1_TC002: 攻击命中检测验证
        // ...
        // 4. 执行 M1_TC003: 攻击耐力消耗验证
        // ...

        AZ_TracePrintf("TestAutomation", "--- ALL M1 TESTS COMPLETED ---\n");
    }

    // ... 辅助方法: FindEntityByName, 对实体设置位置等
    AZStd::chrono::system_clock::time_point m_startTime;
    int m_hitCount = 0;
    AZ::EntityId m_lastHitTargetId;
    float m_elapsedTime = 0.0f;
    bool m_hasStarted = false;
};
```

### **4. 依赖哪些其他 Agent 或 O3DE/MCP 能力**

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **高 (阻塞)** | **核心依赖**。我需要其输出 **`SystemBusContract.md`** 的最终版本，以明确定义 `CombatBus::Attack`, `CombatBus::OnAttackHit`, `CombatBus::GetStamina` 等函数的签名、参数类型、返回值以及所属头文件。没有这个，我无法编写正确的 `#include` 和 EBus 调用代码。|
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心依赖**。我需要其完成 `AttackComponent`, `PlayerControllerComponent` 的 C++ 代码实现，并确保 `CombatBus` 事件、组件注册等都已就位。否则我的 `TestComponent` 会因为找不到符号而编译失败。|
| **EditorToolsAgent / EnvironmentArtAgent** | **中** | 我的测试依赖于 `Player_Cube` 和 `Target_Stake` 这两个实体的确切名称和位置。我需要他们提供最终的场景文件或 Prefab，确保命名与我的 `FindEntityByName` 一致。|
| **BuildMasterAgent / EngineIntegrationAgent** | **中** | 我的 `TestComponent.cpp` 需要被成功编译进项目。我需要他们确保 `CMakeLists.txt` 中包含我的测试源文件，并正确链接了 `AzTest` 和必要的 XXProject 库。|
| **DevOpsAgent** | **中** | 我需要其在我的测试就绪后，将其测试套件名称（`M1`）和执行命令（`Editor.exe -BatchMode -RunAutomationSuite M1`）加入到 `ci_config.yaml` 中，并处理测试结果。|

**O3DE/MCP 能力**: 本轮 **不需要 MCP 操作**。我的交付物（`AutoTestPlan.md` 和 `TestComponent.cpp` 草案）都只是纯文本文件。**未来**，当我需要将 `TestComponent.cpp` 的最终版本提交到版本控制系统，并请求 `BuildMasterAgent` 将其包含在构建中时，我将提出一个 **dry-run / needs approval** 请求。

### **5. 风险、验证方式、下一步执行建议**

- **风险1 (高): 无头模式 (`-NullRenderer`) 或 Editor `-BatchMode` 下，**`**CombatBus**`** 事件可能无法正确触发**。
    - **验证方式**: 在 `GameplayProgrammerAgent` 完成编码后，由 `DevOpsAgent` 或我手动在本地执行一次 `.\build\bin\profile\Editor.exe -BatchMode -RunAutomationSuite M1`。如果测试无响应或超时，则证明确实存在此问题。
    - **缓解措施**: 如之前 ProducerAgent 所假设，我们保守地认为**仅在 Editor PIE 模式下运行自动化测试**。CI 命令将改为使用 `-BatchMode` 启动 Editor 并加载场景，然后通过脚本模拟按键进入 PIE 模式。或者，`GameplayProgrammerAgent` 需要确保 `CombatBus` 事件在无渲染器模式下也能正常工作。

- **风险2 (中): 攻击冷却的精确计时 (0.5s) 会因为帧率波动产生误差，导致 `M1_TC001` 假阳性失败**。
    - **验证方式**: 在 `TestComponent` 中，使用 `AZStd::chrono::high_resolution_clock` 进行高精度计时，并在断言中使用 `EXPECT_NEAR` 宏，允许 ±50ms 的误差范围（即 `EXPECT_GE(t2 - t1, 450ms)`）。
    - **缓解措施**: 在 `AutoTestPlan.md` 中明确标注允许的误差范围，避免因性能波动导致的误判。

- **风险3 (低): `FindEntityByName("Player_Cube")` 可能找不到实体，因为命名空间或大小写不匹配**。
    - **验证方式**: 在 `TestComponent` 的 `Activate()` 函数中，增加日志输出，打印出场景中所有找到的实体的名字。通过与预期名称对比，可以快速定位命名冲突。
    - **缓解措施**: 在项目文档的显眼位置（如 `EditorToolsAgent` 的结算文档中）创建一个“关键命名表”，明确要求 `Player_Cube` 和 `Target_Stake` 的名称在全局唯一且大小写敏感，并要求 `EditorToolsAgent` 和 `AutomationTestAgent` 共同确认此表。

- **下一步执行建议**:
    1.  **立即行动**: 输出以上 **`AutoTestPlan.md`** 和 **`TestComponent.cpp` 设计草案**。
    2.  **等待输入**: **等待** `SystemDesignerAgent` 输出最终的 `SystemBusContract.md`，这是开始编写精确的 EBus 调用代码的**前提条件**。**等待** `GameplayProgrammerAgent` 完成核心组件的编码。
    3.  **启动下游**: 将我的测试计划和测试组件设计草案通知给 **DevOpsAgent** 和 **QAAgent**，让他们提前了解自动化测试的覆盖范围和输出格式。
    4.  **初始执行**: 在 M1.1 交付（编译通过）后，立即提出一个 `dry-run / needs approval` 请求，请求在 IDE 中创建 `TestComponent.cpp` 的最终版本，并将其集成到构建系统中。然后请求 `DevOpsAgent` 或 `BuildMasterAgent` 进行一次试编译。

### **6. 是否需要 MCP 操作及对应权限**

-   **本轮**: **不需要 MCP 操作**。所有交付物均为纯文本文件。
-   **未来 (M1.1 交付后)**:
    -   **操作**: 创建 `XXProject/Code/Source/Tests/TestComponent.cpp` 文件，并写入最终的、包含精确 EBus 调用的测试代码。
    -   **操作**: 修改 `XXProject/Code/CMakeLists.txt`，在 `target_sources` 中添加 `Source/Tests/TestComponent.cpp`，并添加 `AzTest` 到 `target_link_libraries`。
    -   **审批等级**: **高风险，需要审批**。这些操作将直接修改项目的核心构建文件，可能会导致编译失败。因此，我会在提交前明确标记为 **dry-run / needs approval**，并附上详细的文件路径和代码内容。

---

**AutomationTestAgent 本轮输出结束。** 我已为 M1 原型定义了自动化测试的框架和初步用例，并明确了所有前置依赖。我将保持等待，直到 `SystemBusContract.md` 和 `GameplayProgrammerAgent` 的核心代码就绪。
## 2026-04-28T16:09:49.768365+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AutomationTestAgent 已就位。基于 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标，以及既有项目记忆中的 M1 自动化测试框架，我正式开始 M1.5 原型的自动化测试规划。

---

### 1. 我理解的目标

**核心目标**：在 M1.5 阶段，构建并执行一套自动化测试套件，用于验证“第三人称 Soulslike 战斗原型”的核心交互流程。该测试套件必须能够**自动执行**，并输出可靠的通过/失败结果，以支持 CI/CD 流水线和里程碑验收。

**具体验收标准**：
-   **测试框架就绪**：基于已有的 `TestComponent` 设计，在 XXProject 中创建一个新的自动化测试组件 `SoulsTestComponent`，并成功编译进项目。
-   **核心用例覆盖**：至少覆盖以下关键路径的自动化测试：
    1.  **基本移动测试**：验证 `Player_Cube` 能在 `Soulslike_Arena` 场景中响应输入，并发生位置移动。
    2.  **攻击测试**：验证玩家按下攻击键后，`CombatBus` 事件被触发，目标 (`Target_Stake`) 收到命中事件并改变颜色。
    3.  **耐力管理测试**：验证攻击/闪避消耗耐力，且耐力在闲置时恢复。
    4.  **闪避（无碰撞+无敌帧）测试**：验证闪避过程中，玩家穿过目标实体，且不触发 `OnCollision` 事件 (或收到特殊的 `OnEvaded` 事件)。
-   **CI 集成**：自动化测试套件 `M1_5_SmokeTest` 必须能够通过 CI 流水线 (`DevOpsAgent` 的 `ci_config.yaml`) 触发，并输出标准化的结果报告。

### 2. 当前需求如何兼容已有系统

**核心原则**：**最大限度地复用 M1 的自动化测试框架**。我不会重写测试框架，而是在既有 `TestComponent` 的骨架上进行扩展，以支持 Soulslike 的新特性。

#### 2.1 与既有 `TestComponent` 的兼容

-   **复用框架**：我将直接使用 `TestComponent` 的 `Activate()`、`Deactivate()` 和 EBus 监听机制。测试框架的调度逻辑（如通过宏 `EXPECT_TRUE`, `EXPECT_EQ` 进行断言）完全不变。
-   **扩展测试组**：在 `TestComponent` 中添加新的测试组（例如 `SMOKE_TEST_GROUP_SOULSLIKE_MOVEMENT`），而不是创建独立的、重名的测试组件。
-   **新增测试函数**：
    -   `TestBasicMovement`：监听输入事件（假设为 `InputBus::OnAction`），然后检查 `Player_Cube` 的位置变化。
    -   `TestAttackAndHit`：模拟攻击输入，断言 `CombatBus::OnAttackHit` 被触发。
    -   `TestStaminaConsumption`：调触发攻击或闪避，然后查询 `SoulsCombatBus` 或直接读取 `StaminaComponent` 的耐力值。
    -   `TestDodgeInvincibility`：触发闪避，设置一个定时器在无敌帧期间尝试触发碰撞，断言碰撞事件被忽略或触发 `Evaded` 事件。

#### 2.2 与 `SoulsCombatBus` 的兼容

-   **监听新事件**：测试组件将注册并监听新的 `SoulsCombatBus` 事件：
    -   `PlayerEvaded`：闪避成功时触发。测试用例将利用此事件来验证闪避动画和无敌帧窗口是否正确。
    -   `StaminaChanged`：耐力值变化时触发。测试用例通过此事件来断言耐力消耗和恢复的速率。
-   **模拟输入**：测试组件将直接调用 `SoulsCombatBus::EvadeRequest(...)` 或通过 `InputBus` 模拟按键输入来触发动作。这避免了直接依赖输入管理器，使测试更可控。

#### 2.3 与 `PlayerData` / `SoulsPlayerData` 的兼容

-   **读取属性**：测试组件将通过 EBus 请求读取 `SoulsPlayerData`，以验证耐力值、攻击伤害等属性是否符合 `BalanceAgent` 的设计。
-   **验证状态机**：测试组件将检查 `PlayerControllerComponent` 公开的标志位（如 `isAttacking`, `isDodging`），以验证状态机逻辑的正确性。

#### 2.4 与 `level_world` 模块的兼容

-   **实体命名**：测试组件依赖场景中存在的两个关键实体：`Player_Cube` (沿用命名) 和 `Target_Stake`。**我要求 `LevelDesignerAgent` 在创建 `Soulslike_Arena.prefab` 时，必须使用这两个确切的实体名称，且大小写敏感。** 这是自动化测试的硬性前提。
-   **场景加载**：测试将假设在测试启动前，`Soulslike_Arena.prefab` 已经被加载到 Editor 的 PIE 模式中。我将在测试用例的 `Activate()` 函数中，通过 `FindEntityByName` 获取实体指针。

#### 2.5 与 `stats_balance` 模块的兼容

-   **依赖数值**：我的测试用例（如耐力消耗、无敌帧长度）将依赖于 `BalanceAgent` 定义的配置值。我将在测试文档中创建一个“预期数值表”，并明确标注其来源为 `BalanceAgent`。如果 `BalanceAgent` 的输出有变化，我的测试用例需要同步更新。
-   **硬编码占位**：在 `BalanceAgent` 给出最终数值前，我将使用 `ProducerAgent` 初始计划中的占位值（如耐力 100, 闪避消耗 25）。一旦 `BalanceAgent` 的输出就绪，我会立即更新测试逻辑。

### 3. 交付清单

我的核心交付物是一份更新的自动化测试计划和一个新的测试组件设计。

**交付物 1: `/doc/test/AutoTestPlan_M1.5.md`**

```markdown
# M1.5 Soulslike 原型自动化测试计划

## 1. 测试套件定义

| 套件名称 | 触发时机 | 预期运行时间 | 验证目标 |
| :--- | :--- | :--- | :--- |
| `M1_5_SmokeTest` |  CI 构建后 (Post-Build) | < 60 秒 | 核心循环、基本控制、耐力管理、闪避。 |
| `M1_5_Regression` (未来 M2 延伸) |  M2 合并后 | < 5 分钟 | 确保 M1 的功能未被 M2 新代码破坏。 |

## 2. 测试用例 (M1_5_SmokeTest)

### 2.1 移动测试 (`M1_5_TC001`)
- **前置条件**: `Soulslike_Arena.prefab` 已加载，`Player_Cube` 存在在原点。
- **操作**: 模拟向前移动输入 (例如 `InputBus::OnAction("MoveForward", 1.0f)`)。
- **预期结果**: 0.5 秒后，`Player_Cube` 的 `WorldTransform` 中的 `Translation.z` (假设为 Z-Up) 增加超过 0.5 米。
- **断言**: `EXPECT_GT(newPosition.z, 0.5f)` 或等效的 `EXPECT_TRUE(newPosition.GetDistance(origin) > 0.5f)`。
- **风险/说明**: 该测试假设输入系统已就绪。如果输入未绑定，测试失败。

### 2.2 攻击测试 (`M1_5_TC002`)
- **前置条件**: `Player_Cube` 位于 `Target_Stake` 前方 2 米内。
- **操作**: 模拟攻击输入 (例如 `CombatBus::AttackRequest(AttackType::Light)` )。
- **预期结果**: `CombatBus::OnAttackHit` 事件在 0.5 秒内被触发，且目标实体为 `Target_Stake`。`Target_Stake` 的材质颜色短暂变化。
- **断言**: `EXPECT_TRUE(attackHitReceived)`。`EXPECT_EQ(hitTargetName, "Target_Stake")`。
- **依赖**: 需要 `GameplayProgrammerAgent` 暴露 `OnAttackHit` 事件的详细信息。

### 2.3 闪避测试 (`M1_5_TC003`)
- **前置条件**: `Player_Cube` 与 `Target_Stake` 的物理触发体积重叠。
- **操作**: 模拟闪避输入 (例如 `SoulsCombatBus::EvadeRequest(Vector3::Forward, 0.3f)` )。
- **预期结果**: 
    - **A**: `SoulsCombatBus::PlayerEvaded` 事件被触发。
    - **B**: 闪避过程中 (0.3秒内)，玩家的 `WorldTranslation` 发生变化，且与 `Target_Stake` 的 `AABB` 没有重叠。
- **断言**: `EXPECT_TRUE(evadedEventReceived)`。`EXPECT_FALSE(physicsVolumeOverlapFlags)` 或 `EXPECT_TRUE(entityAABB->isDisjoint(*targetAABB))`。
- **依赖**: `GameplayProgrammerAgent` 必须实现无碰撞闪避逻辑。

### 2.4 耐力管理测试 (`M1_5_TC004`)
- **前置条件**: `Player_Cube` 初始耐力 = 100。
- **操作**: 
    - 执行 2 次连续的 `AttackRequest` (每次消耗 15 耐力)。
    - 等待 1 秒 (耐力恢复中)。
    - 执行第 3 次 `AttackRequest`。
- **预期结果**: 
    - 前两次攻击成功 (消耗耐力)。
    - 第 3 次攻击失败 (因为耐力不足，或攻击被取消)。具体表现为 `CombatBus::OnAttackHit` 事件未触发。
    - 1 秒后，耐力恢复到初始值的 70% 以上 (基于恢复速率 20/秒)。
- **断言**: `EXPECT_TRUE(attackHitCount == 3)` **并且** `EXPECT_FLOAT_GT( staminaAfter1Sec, 70.0f)`。 
    - **注意**: 由于 `balanceAgent` 的数值可能不同，此测试用例需要参数化。可以定义常量: `MAX_STAMINA=100`， `ATTACK_COST=15`， `REGEN_RATE=20`。
- **依赖**: 需要 `SoulsCombatBus::StaminaChanged` 事件或一个公开的 `GetStamina()` 方法。

## 3. 测试环境与工具
- **测试执行**: 通过 `Editor.exe -BatchMode -RunAutomationSuite M1_5_SmokeTest` 触发。
- **日志输出**: 所有断言失败信息将输出到 `user/log/XXProject.log`。
- **报告输出**: Pytest 风格的 JUnit XML 报告，以支持 CI 集成。
```

**交付物 2: `SoulsTestComponent.h/.cpp` 设计草案 (关键代码片段)**

```cpp
// SoulsTestComponent.h

#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/EBus/EBus.h>
#include <AzCore/UnitTest/MockComponent.h>
#include <XXProject/CombatBus.h> // 复用 M1 的 CombatBus
#include <XXProject/SoulsCombatBus.h> // 新增的 Souls 总线

namespace XXProject::Test
{
    class SoulsTestComponent
        : public AZ::Component
        , private AZ::TickBus::Handler
        , private CombatBus::Handler      // 监听攻击事件
        , private SoulsCombatBus::Handler // 监听闪避、耐力事件
    {
    public:
        AZ_COMPONENT(SoulsTestComponent, "{NEW-GUID-001}", AZ::Component);

        static void Reflect(AZ::ReflectContext* context);

        // AZ::Component
        void Activate() override;
        void Deactivate() override;

        // 公共接口，用于被自动化测试框架调用
        void RunTestSuite(const char* suiteName);

    private:
        // AZ::TickBus
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        // CombatBus
        void OnAttackHit(AZ::EntityId targetEntityId) override;

        // SoulsCombatBus
        void OnPlayerEvaded(const AZ::Vector3& direction) override;
        void OnStaminaChanged(float newStamina, float maxStamina) override;

        // 测试用例实现
        void TestBasicMovement();
        void TestAttackAndHit();
        void TestDodgeInvincibility();
        void TestStaminaManagement();

        // 内部状态
        AZ::EntityId m_playerEntityId;
        AZ::EntityId m_targetEntityId;
        bool m_attackHitReceived = false;
        bool m_evadedEventReceived = false;
        float m_stamina = 100.0f;
        float m_maxStamina = 100.0f;
        AZStd::chrono::system_clock::time_point m_testStartTime;
        int m_attackCount = 0;
    };
}
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 我必须依赖其实现 `SoulsCharacterController`、`StaminaComponent` 和 `ComboAttackComponent`，特别是 `SoulsCombatBus` 的 EBus 事件。没有这些，我的 `SoulsTestComponent` 会因为缺少要监听的 EBus 事件或无法模拟输入而完全无法工作。 |
| **SystemDesignerAgent** | **高 (阻塞)** | 需要其最终确认 `SoulsCombatBus` 的契约（事件签名、数据结构）。我的测试组件代码必须与其定义完全一致。 |
| **GameplayDesignerAgent** | **中** | 需要其确认核心交互流程（例如，攻击前摇时间、闪避无敌帧长度）。这将决定我测试用例中的 `sleep` 或 `OnTick` 次数。 |
| **LevelDesignerAgent / EditorToolsAgent** | **中** | 需要其创建的 `Soulslike_Arena.prefab` 中包含 **`Player_Cube`** 和 **`Target_Stake`** 实体。缺少实体或命名不一致将导致 `FindEntityByName` 失败。 |
| **DevOpsAgent** | **中** | 需要其将我的测试套件名称 (`M1_5_SmokeTest`) 和执行命令 (`Editor.exe -BatchMode -RunAutomationSuite M1_5_SmokeTest`) 加入 `ci_config.yaml`，并配置超时、结果收集。 |
| **BuildMasterAgent / EngineIntegrationAgent** | **中** | 我的 `SoulsTestComponent.cpp` 需要被成功编译。需要其在 `CMakeLists.txt` 中添加我的新源文件。 |
| **BalanceAgent** | **低** | 我的测试用例中的数值断言（如耐力消耗、无敌帧时长）将直接引用其数值。如果数值变化，测试需要同步更新。我可以在其数值未定前，使用占位值。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物是纯文本设计文档。未来（M1.5.1 交付后），当我需要向版本控制系统提交 `SoulsTestComponent.cpp` 文件并请求 `BuildMasterAgent` 将其加入构建时，我将提出一个 `dry-run / needs approval` 请求。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 无头模式 (`-BatchMode`) 下 `OnAttackHit` 事件不触发**。 这是 O3DE 自动化测试中常见的问题。`CombatBus` 事件的调度可能依赖于渲染线程。
    -   **验证方式**: 在 `DevOpsAgent` 搭建好 CI 环境后，由我或 `DevOpsAgent` 手动执行一次 `Editor.exe -BatchMode -RunAutomationSuite M1_5_SmokeTest`。如果测试卡住或一直等待 `OnAttackHit`事件，则证明确实存在此问题。
    -   **缓解措施**: **降级方案**。如果 `-BatchMode` 确实无法工作，我将与 `DevOpsAgent` 协商，改用 **`PS4/PS5/Xbox` 等目标平台的 `Editor.exe` 模式** (即带窗口的 Editor，但以自动化脚本驱动)，或者采用 **`Launcher.exe` + 游戏内自动化脚本** 的方式。最坏情况下，对于 CI，我将仅运行**非阻塞的编译测试**，而将运行时测试降级为手动运行，直到 `TechnicalDirectorAgent` 确认正确的运行方案。

-   **风险2 (中): `FindEntityByName` 因引擎加载顺序或实体名称冲突而失败**。
    -   **验证方式**: 在 M1.5.2 集成时，由我手动运行一次 PIE 模式的测试，在 `Activate` 函数输出 `AZ_TracePrintf`，查看是否能成功获取实体指针。
    -   **缓解措施**: 
        1.  **明确契约**：在 `AutoTestPlan_M1.5.md` 中明确要求 `LevelDesignerAgent` 使用确切的实体名称 `Player_Cube` 和 `Target_Stake`。
        2.  **优雅失败**：在 `SoulsTestComponent::Activate()` 中，如果 `FindEntityByName` 返回 nullptr，则直接报告一个明确的信息（例如 `AZ_TracePrintf("Test", "Entity not found: Player_Cube. Test suspended.")`），并提早退出 `Activate()`，而不是崩溃。

-   **风险3 (低): 测试执行时间过长，导致 CI 超时**。
    -   **验证方式**: 在 `AutoTestPlan_M1.5.md` 中预估了 60 秒，但实际可能会更长。
    -   **缓解措施**: 在 `Activate()` 中设置一个计时器，超过 120 秒后强制终止测试并报告失败。同时，通知 `DevOpsAgent` 在 CI 配置中将 `timeout_seconds` 设置为 180 秒。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/test/AutoTestPlan_M1.5.md`。
    2.  **等待输入**: 
        - 等待 **S**ystemDesignerAgent 输出 `SystemBusContract.md` (特别是 `SoulsCombatBus` 部分)。
        - 等待 **GameplayProgrammerAgent** 初步编码完成，以便我的测试组件有可编译的代码。
    3.  **启动下游**: 将我的 `AutoTestPlan_M1.5.md` 通知给 **DevOpsAgent**、**GameplayProgrammerAgent** 和 **LevelDesignerAgent**，让他们提前了解自动化测试的覆盖范围和依赖要求。
    4.  **初始执行**: 在 M1.5.1 交付（编译通过）后，立即提交一个 `dry-run / needs approval` 请求，请求在 `XXProject/Code/Source/Tests/` 下创建 `SoulsTestComponent.h/cpp` 的最终版本。

### 6. 是否需要 MCP 操作及对应权限

-   **本轮**: **不需要 MCP 操作**。所有交付物均为纯文本设计文档。
-   **未来 (M1.5.1 交付后)**:
    -   **操作**: 创建 `XXProject/Code/Source/Tests/SoulsTestComponent.h` 和 `SoulsTestComponent.cpp` 文件。
    -   **操作**: 修改 `XXProject/Code/CMakeLists.txt`，在 `target_sources` 中添加 `Source/Tests/SoulsTestComponent.cpp`。
    -   **审批等级**: **高风险，需要审批**。这些操作将直接修改项目的核心构建文件，可能会导致编译失败。我会在提交前明确标记为 **dry-run / needs approval**，并附上详细的文件路径和代码内容。

---

**AutomationTestAgent 本轮输出结束。** 我已为 M1.5 Soulslike 原型定义了清晰、与既有系统兼容的自动化测试计划。我已识别出所有阻塞性依赖，特别是 `GameplayProgrammerAgent` 和 `SystemDesignerAgent` 的接口定义。我将等待他们的工作就绪，以继续后续的编码和集成工作。
## 2026-04-29T02:02:22.494770+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AutomationTestAgent 已启动。我已收到上游 ProducerAgent 的动态模块计划以及 GameDirectorAgent 的输出，现在基于我的职责，针对 M1.x 阶段的自动化测试工作进行定义。

---

## 1. 我理解的目标

我的核心职责是确保 M1.x 阶段产出的原型可以通过自动化手段验证其核心行为符合预期，并为后续迭代建立可重复的回归检查能力。

- **目标 1 (核心循环自动化验证)**: 编写并运行一个 `M1_0_SmokeTest` 测试套件，验证在编译后的 Editor 或 GameLauncher 中，核心 C++ 组件可以成功启动（`Activate()` 不崩溃），并且关键 EBus 接口（如 `SoulsCombatBus`）可以正确注册与触发。这是 M1.0 阶段编译后的首次可用性信号。
- **目标 2 (功能行为断言)**: 在 M1.1 阶段，针对 WASD 移动、耐力消耗/回复、攻击击中检测、闪避无敌帧这四个核心行为，创建自动化测试案例，验证其逻辑正确性（例如：耐力为 0 时，攻击事件不触发）。
- **目标 3 (CI 集成准备)**: 确保我的测试套件可以被纳入 `DevOpsAgent` 的 CI 流水线中，并且能够在 `-BatchMode` 或 `-NullRenderer` 模式下稳定运行，不产生误报。

## 2. 当前需求如何兼容已有系统

**结论: 完全兼容，无冲突。**

我已审查了上游所有输出和项目长期记忆。我的测试设计完全基于项目记忆中的 `SoulsCombatBus`、`SoulsPlayerDataBus` 和 `SoulsCharacterController` 组件架构，且明确规避了 M1.x 阶段不包含的模块。

- **道具和背包 (Inventory/Items)**: M1.x 阶段**不涉及**这些模块。我的自动化测试不会包含任何与物品获取、使用或背包相关的测试用例。我的测试脚本只针对 `Player_Cube` 实体上的 `SoulsCharacterControllerComponent` 和 `StaminaComponent`。**兼容性检查通过**。
- **交互 (Interaction)**: M1.x 阶段唯一交互是攻击击中 `Target_Stake`。我的测试会通过程序化方式（如 `PhysicsSystemRequestBus` 的射线检测或手动设置 `OnCollide` 事件监听）来验证这一行为，而不是通过 `InteractBus`。这与项目记忆中的“简单 `OnCollide` 事件”一致。**兼容性检查通过**。
- **数据 (SoulsPlayerData)**: M1.x 阶段只使用 `SoulsPlayerData` 的最小数据子集（耐力值、生命值、状态标志位）。我的测试可以完全通过 `SoulsPlayerDataBus`（如果定义了）或 `StaminaComponent` 暴露的 `GetCurrentStamina()` 方法来断言数值变化。**兼容性检查通过**。
- **EBus 契约**: `SystemDesignerAgent` 将输出 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的接口定义。我的测试组件（`SoulsTestComponent`）将作为这些 EBus 的监听者，订阅 `OnAttackHit`、`OnStaminaChanged`、`OnEvade` 等事件，并在测试用例中验证事件的触发参数（如耐力消耗数值）是否符合预期。**兼容性检查通过**。
- **与 GameDirectorAgent 对齐**: 我的测试中的数值断言（如耐力消耗值、闪避无敌帧时长）会直接引用 `GameDirectorAgent` 在 `M1_Experience_Goals.md` 中定义的体验目标。例如，如果 `GameDirectorAgent` 要求“闪避消耗 20 耐力”，我的测试会断言 `OnStaminaChanged` 事件携带的 `delta == -20`。

## 3. 交付清单

我的交付物包括一个测试计划文档、一个 C++ 测试组件，以及一个 CI 配置文件。

1.  **`/doc/test/AutoTestPlan_M1.x.md`**
    - **内容**: 为 M1.0、M1.1、M1.2 每个里程碑定义的、具体的、可自动化的测试用例清单。
    - **关键条目示例**:
        - **TC-M1.0-001 (组件激活)**: 在 Editor PIE 模式下，通过 `AZ::Entity::FindEntityByName("Player_Cube")` 获取实体指针，断言其 `StaminaComponent` 和 `SoulsCharacterControllerComponent` 的 `GetComponentId()` 不为 0。
        - **TC-M1.1-001 (移动 - WASD)**: 模拟按下 `W` 键 2 秒，通过 `AzFramework::InputChannel` 发送事件，断言 `Player_Cube` 的 `WorldTransformComponent::GetTranslation()` 的 Z 坐标不变（不飞起），且 X/Y 坐标有显著变化（大于某阈值）。
        - **TC-M1.1-002 (耐力消耗 - 攻击)**: 模拟点击鼠标左键，通过 `SoulsCombatBus::AttackMelee()` 触发攻击，断言 `OnStaminaChanged` 事件被触发，且参数 `delta` 为负值（消耗耐力）。
        - **TC-M1.1-003 (耐力耗尽 - 攻击阻塞)**: 将耐力值直接设置为 `0`，然后调用 `SoulsCombatBus::AttackMelee()`，断言攻击事件被阻塞，没有 `OnAttackExecuted` 事件发出。
        - **TC-M1.2-001 (击中反馈)**: 攻击 `Target_Stake` 后，断言 `OnTargetHit` 事件被触发，且 `Target_Stake` 实体的材质颜色变为灰色。
    - **链接**: 此文档会引用 `BalanceAgent` 的最终耐力数值（目前使用占位值）。

2.  **`XXProject/Code/Source/Tests/SoulsTestComponent.h` 和 `.cpp`** (需 MCP 创建)
    - **内容**: 一个继承自 `AZ::Component` 的 C++ 测试组件，包含：
        - **成员变量**: `soulsCharacterControllerBusId_`, `staminaComponentBusId_`, `playerEntityId_`, `targetEntityId_`。
        - **事件处理**: `OnStaminaChanged(float currentStamina, float maxStamina, float delta)`、`OnAttackHit(AttackResult result)` 等，用于记录事件触发情况。
        - **断言方法**: `AssertStaminaDrained()`、`AssertTargetHit()` 等。
        - **设置方法**: `SetupTestEnvironment()` (通过 `FindEntityByName` 获取实体 ID，并连接 EBus)。
    - **命名规范**: 严格遵循项目记忆 `NamingConvention.md` 中的 `M1_TrainingGround`、`Player_Cube`、`Target_Stake`。

3.  **`XXProject/ci/ci_config.yaml` 更新** (需 MCP 修改)
    - **内容**: 添加一个 `test` 阶段的执行步骤：
        ```yaml
        - name: M1_0_AutomationSmokeTest
          command: Editor.exe -BatchMode -NullRenderer -RunAutomationSuite M1_0_SmokeTest
          timeout_seconds: 60
          artifacts:
            - path: user/log/automation_report.log
        ```

## 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 必须其先实现 `SoulsCharacterController` 和 `StaminaComponent` 的 C++ 代码，我的 `SoulsTestComponent` 才能编译通过并正确订阅 EBus 事件。没有这些组件，就没有测试目标。 |
| **SystemDesignerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 必须其先输出 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的接口定义（.h 文件），我的测试组件才能包含这些头文件并实现事件处理函数。 |
| **GameDirectorAgent** | **中** | 我的测试用例中的数值断言（如耐力消耗值 `== -20`）将直接引用其 `M1_Experience_Goals.md` 中的体验目标。如果其目标在 M1.1 阶段调整，我的测试也需要同步更新。 |
| **DevOpsAgent** | **高 (阻塞)** | 需要其将我的测试套件和执行命令集成到 CI 流水线中，并配置 `-BatchMode` / `-NullRenderer` 的运行环境。没有 CI 集成，自动化测试无法在每次构建后自动运行。 |
| **EngineIntegrationAgent** | **中** | 需要其在 `XXProject/Code/CMakeLists.txt` 中添加我的新源文件 (`SoulsTestComponent.cpp`)，确保测试组件可以被编译进 Editor 或 Test Runner。 |
| **LevelDesignerAgent** | **低** | 需要其在 `M1.5_TrainingGround` 场景中放置的 `Player_Cube` 和 `Target_Stake` 实体与我测试中的名称完全一致（`Player_Cube`, `Target_Stake`）。如果实体名称变更，我的测试会因 `FindEntityByName` 失败而跳过。 |
| **PerformanceAgent** | **低** | 我的测试日志（`automation_report.log`）可以被其解析，用于验证测试期间是否有性能相关的断言失败（如帧时间过长导致超时）。 |
| **O3DE/MCP 能力** | **需要，高风险** | 详见第 6 节。 |

## 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `-BatchMode` 或 `-NullRenderer` 模式下，核心 EBus 事件（如 `SoulsCombatBus::OnAttackHit`）不触发**。这是 O3DE 自动化测试中最常见的问题，因为某些事件依赖于渲染线程或物理模拟的初始帧。
    -   **验证方式**: 在 `DevOpsAgent` 搭建好 CI 环境后，我或 `DevOpsAgent` 手动执行一次 `Editor.exe -BatchMode -NullRenderer -RunAutomationSuite M1_0_SmokeTest`。如果测试执行结束后，`automation_report.log` 中未发现 `SoulsCombatBus::OnAttackHit` 触发记录，则证明确实存在此问题。
    -   **缓解措施**: 
        1.  **降级方案 1**: 将测试运行模式从 `-BatchMode -NullRenderer` 改为 `Editor.exe -Windowed -RunAutomationSuite M1_0_SmokeTest`（带窗口的 Editor 模式）。这可以保证渲染和物理线程完全工作。
        2.  **降级方案 2**: 如果即使带窗口模式也不行，则将 PIE 模式下的手动测试作为主要验证方式，CI 中仅保留**编译测试**，不运行运行时测试，直到 `TechnicalDirectorAgent` 确认正确的运行方案。

-   **风险2 (中): `FindEntityByName("Player_Cube")` 因场景加载顺序或实体名称冲突而返回 `nullptr`**。
    -   **验证方式**: 在 M1.1 集成后，我手动在 PIE 模式下运行一次测试，并在 `Activate` 函数中输出一条 `AZ_TracePrintf("Test", "Player Entity ID: %s", entityId.ToString().c_str())`。
    -   **缓解措施**:
        1.  **明确契约**: 在 `AutoTestPlan_M1.x.md` 中明确要求 `LevelDesignerAgent` 使用确切的实体名称 `Player_Cube` 和 `Target_Stake`。
        2.  **优雅失败**: 在 `SoulsTestComponent::Activate()` 中，如果 `FindEntityByName` 返回 `nullptr`，则直接报告一个明确的信息（例如 `AZ_TracePrintf("Test", "Entity not found: Player_Cube. Test suspended.")`），并提早退出 `Activate()`，而不是崩溃。

-   **风险3 (低): 测试执行时间过长，导致 CI 超时**。
    -   **验证方式**: 在 `AutoTestPlan_M1.x.md` 中预估了 60 秒，但实际在 Debug 模式下可能更长。
    -   **缓解措施**: 在 `Activate()` 中设置一个计时器，超过 120 秒后强制终止测试并报告失败。同时，通知 `DevOpsAgent` 在 CI 配置中将 `timeout_seconds` 设置为 180 秒。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/test/AutoTestPlan_M1.x.md`（核心交付物）。
    2.  **等待输入**: 
        - **高优先级**: 等待 `SystemDesignerAgent` 输出 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的接口定义文档。
        - **高优先级**: 等待 `GameplayProgrammerAgent` 输出 C++ 组件代码的初步设计和 CMake 配置。
    3.  **启动下游**: 将我的 `AutoTestPlan_M1.x.md` 通知给 `DevOpsAgent` 和 `GameplayProgrammerAgent`，让他们提前了解自动化测试的覆盖范围和依赖要求。具体来说：
        - 告知 `DevOpsAgent`：CI 中的 `-BatchMode` 测试需要依赖其配置，且存在风险1。
        - 告知 `GameplayProgrammerAgent`：我的测试组件 `SoulsTestComponent` 会监听 `OnStaminaChanged` 事件，请确保该事件在所有模式下（包括 `-BatchMode`）均发出。
    4.  **初始执行**: 在 `SystemDesignerAgent` 和 `GameplayProgrammerAgent` 的交付物就绪后，我会提交一个 `dry-run / needs approval` 请求，请求在 `XXProject/Code/Source/Tests/` 下创建 `SoulsTestComponent` 的最终版本。

## 6. 是否需要 MCP 操作及对应权限

**需要，高风险，需要审批。**

本轮工作流中，我需要提交一个 `dry-run / needs approval` 请求，以创建我的核心测试组件源代码。

-   **操作 1 (高风险)**: 创建文件 `XXProject/Code/Source/Tests/SoulsTestComponent.h`。
    -   **操作类型**: 文件系统创建。
    -   **内容**: 包含 `SoulsTestComponent` 类的声明，包括 `Activate()` / `Deactivate()` 方法，以及 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的监听器实现占位符。
    -   **审批理由**: 这是一个新的源代码文件，需要被纳入 CMake 构建系统。如果其包含的头文件（如 `SoulsCombatBus.h`）尚未定义，或者其语法不符合 O3DE 的 `AZ::Component` 规范，将直接导致编译失败。**我必须等待 `SystemDesignerAgent` 和 `GameplayProgrammerAgent` 的代码就绪后，才能创建此文件。**

-   **操作 2 (高风险)**: 修改文件 `XXProject/Code/CMakeLists.txt`。
    -   **操作类型**: 文件系统修改 (追加内容)。
    -   **内容**: 在 `target_sources` 列表中添加 `Source/Tests/SoulsTestComponent.cpp`。
    -   **审批理由**: 修改 `CMakeLists.txt` 是高风险操作，可能导致整个项目无法编译。我必须确保我的修改不会与其他 Agent（特别是 `EngineIntegrationAgent`）的修改冲突。我将在请求中提供完整的 diff。

-   **操作 3 (低风险)**: 创建文件 `XXProject/report/Automation_Test_M1.0_Results.md`（占位）。
    -   **操作类型**: 文件系统创建。
    -   **内容**: 一个空白的占位报告文件，用于在 M1.1 集成后填充测试结果。
    -   **审批理由**: 仅用于记录，无风险。

**重要**: 我不会在本轮工作流中直接执行这些 MCP 操作。我将仅在后续步骤中，当所有前置依赖都满足时，才提出这个 `dry-run / needs approval` 请求。

---

**AutomationTestAgent 本轮输出结束。** 我已为 M1.x 原型定义了清晰的自动化测试计划，并识别出所有阻塞性依赖（`SystemDesignerAgent` 和 `GameplayProgrammerAgent` 的代码输出）。我将等待他们的工作就绪，以继续后续的编码和集成工作。
## 2026-04-29T05:43:53.905483+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AutomationTestAgent已启动。我已收到你的原型任务、上游ProducerAgent的计划、GameDirectorAgent的体验目标，以及动态模块规划。我将根据我的职责，为M1阶段（特别是M1.2里程碑）制定自动化测试计划，并确保其与既有系统完全兼容。

---

## M1阶段 AutomationTestAgent 执行计划

### 1. 我理解的目标

作为AutomationTestAgent，我的核心职责是编写并运行自动化测试，验证核心游戏循环的正确性，为M1.2里程碑的“测试通过”提供保障。

根据上游输入，我的具体目标是：

**核心目标：为M1.2里程碑设计并实现一套C++自动化测试组件，该组件能在`-BatchMode`下运行，验证移动、攻击、闪避、资源管理等核心玩法的关键路径，并确保EBus事件的正确触发。**

这意味着：
-   **验证核心循环**: 测试`Player_Cube`能否在`M1_1_TrainingGround`场景中正确移动、攻击和闪避。
-   **验证EBus通信**: 测试`SoulsCombatBus`（`OnAttackHit`）和`SoulsPlayerDataBus`（`OnHealthChanged`, `OnStaminaChanged`）事件是否在预期场景下正确触发。
-   **验证资源管理**: 测试耐力消耗、恢复、生命值变化等核心数据流的正确性。
-   **验证状态机**: 测试玩家角色状态（`Idle`, `Running`, `Attacking`, `Dodging`）的正确转换。
-   **确保可重复性**: 测试必须在自动化CI环境中可重复执行，输出明确的“通过/失败”结果。
-   **不阻塞开发**: 我的测试组件是独立的C++文件，不依赖任何UI、美术资产或复杂场景配置。

### 2. 当前需求如何兼容已有系统

我的自动化测试计划与既有系统和上游计划高度兼容，无冲突。

-   **兼容EBus契约（高优先级）**: 我的测试组件`SoulsTestComponent`将直接监听`SoulsCombatBus`和`SoulsPlayerDataBus`。这直接验证了`SystemDesignerAgent`定义的EBus接口和`GameplayProgrammerAgent`的实现是否正确。
    -   **具体实现**: 在`SoulsTestComponent::Activate()`中，我将使用`SoulsCombatBus::Handler::BusConnect()`和`SoulsPlayerDataBus::Handler::BusConnect()`。
    -   **兼容风险**: 如果`GameplayProgrammerAgent`没有在正确的时机广播事件（例如`OnStaminaChanged`在耐力消耗后没有广播），我的测试会立即失败，这是一个**阻塞性**的验证。

-   **兼容状态机与组件**: 我的测试将依赖`SoulsCharacterController`、`StaminaComponent`和`DamageComponent`的公共接口。测试脚本将通过发送模拟输入（如`Input::SetActionState`）来驱动状态机变化，并检查随后的状态和资源变化。
    -   **具体实现**: 在测试的`OnTick`中，我将模拟按下空格键，等待几帧，然后通过`GetCurrentState()`或监听`OnDodgeStart`事件来验证角色是否进入`Dodging`状态。
    -   **兼容风险**: 如果`SoulsCharacterController`没有暴露一个可访问的`SetMovementInput`或类似的输入接口（在无头模式下），我无法通过代码驱动玩家行为。这是一个**高优先级**的依赖，需要`GameplayProgrammerAgent`提供一个面向测试的公共方法或使用`AZ::Input`接口。

-   **兼容极简美术与场景**: 我的测试场景只需要`Player_Cube`和`Target_Stake`两个实体，这与`LevelDesignerAgent`的`M1_1_TrainingGround.prefab`设计完全一致。测试不关心美术表现，只关心数据和事件流。
    -   **具体实现**: 我在测试初始化时通过`FindEntityByName("Player_Cube")`获取玩家实体，`FindEntityByName("Target_Stake")`获取目标。
    -   **兼容风险**: 如果`LevelDesignerAgent`使用了不同的命名（例如`PlayerCube`而不是`Player_Cube`），我的测试将无法找到实体。

-   **兼容道具/背包/交互/数据（无冲突）**: M1阶段不涉及道具、背包、交互或任务系统。我的测试计划不涉及这些系统，因此完全兼容。

### 3. 我要交付的具体清单

我将交付以下文档和代码计划：

**交付物 1：`/doc/test/AutoTestPlan_M1.x.md`**

-   **内容结构**:
    1.  **测试目标**:
        -   M1.1集成后，所有核心自动化测试通过。
        -   CI构建中，`-BatchMode`下的自动化测试步骤不失败。
    2.  **测试环境要求**:
        -   可执行文件：`XXProject.GameLauncher`（在`-BatchMode`下运行）。
        -   场景：`/Levels/M1_1_TrainingGround/M1_1_TrainingGround.prefab`（必须在`-BatchMode`下可加载）。
        -   实体：`Player_Cube`（类型`AZ::Entity`，带有`SoulsCharacterController`组件）; `Target_Stake`（类型`AZ::Entity`，带有`TagComponent`和碰撞形状）。
    3.  **测试用例清单**:
        -   **TC01: 移动测试**: 模拟WASD输入，验证Player_Cube的位置在`Tick`后发生变化（验证速度向量非零）。**通过条件**: 位置变化 > 0.001f（在特定时间内）。
        -   **TC02: 攻击命中测试**: 将Player_Cube放置在距`Target_Stake` 2米处，模拟鼠标左键点击。**通过条件**: 在攻击活跃帧期间，`SoulsCombatBus::OnAttackHit`事件被触发，且目标参数为`Target_Stake`的`EntityId`。
        -   **TC03: 闪避测试**: 模拟空格键输入。**通过条件 1**: `SoulsPlayerDataBus::OnStaminaChanged`事件在闪避开始时触发，且`newStamina`值 = `oldStamina - 15`（闪避消耗）。**通过条件 2**: 角色状态从`Idle`变为`Dodging`，并在约400ms后恢复为`Idle`。
        -   **TC04: 耐力恢复测试**: 进行两次闪避，然后等待。**通过条件**: 在最后一次消耗后约1.5s，`OnStaminaChanged`事件再次触发，且`newStamina` > `oldStamina`（开始恢复）。
        -   **TC05: 生命值不变测试（空场景）**: 在只有`Player_Cube`和`Target_Stake`的场景中，攻击`Target_Stake`（不涉及玩家扣血）。**通过条件**: `SoulsPlayerDataBus::OnHealthChanged`事件**不**被触发。这验证了玩家不会无故受伤。
        -   **TC06: 闪避无敌帧测试（高级）**: （M1.2阶段，可选）模拟一个“伤害事件”在闪避的特定帧施加到Player_Cube。**通过条件**: 如果在无敌帧窗口内施加伤害，`OnHealthChanged`不触发；如果在无敌帧窗口外，`OnHealthChanged`触发。这需要`GameplayProgrammerAgent`提供一个测试用的伤害接口（例如`DamageComponent::ApplyDamageToEntity`）。
        -   **TC07: 从Idle状态直接攻击测试**: 确保从Idle状态按下攻击键，角色能进入Attacking状态。
    4.  **测试组件实现说明 (SoulsTestComponent)**:
        -   **路径**: `XXProject/Code/Source/Tests/SoulsTestComponent.h` 和 `.cpp`
        -   **核心逻辑**: 继承自`AZ::Component`，并实现`AZ::TickBus::Handler`。在`OnTick`中驱动测试流程（发送模拟输入、检查状态、记录结果）。
        -   **依赖**: 需要`GameplayProgrammerAgent`提供一个**模拟输入**的接口（例如通过`AZ::Input::RequestAction`或直接调用`SoulsCharacterController`的`SetMovementInput`方法）。我将假设存在一个名为`SoulsInputHandler`的组件，或者`SoulsCharacterController`本身公开了`ReceiveInput(const Vector3& moveDir, bool attack, bool dodge)`。
        -   **测试结果输出**: 使用`AZ_TracePrintf("Test", "[AUTO_TEST TC01] PASSED/FAILED: ...")`格式输出到日志。CI脚本会解析这些日志行来判断测试是否通过。
    5.  **测试执行时间预估**: 全部测试完成约需60秒（包含场景加载、测试执行、等待时间）。

**交付物 2：`/doc/test/M1.0_SmokeTest_Guide.md`**

-   **内容**: 一个简短的指南，描述如何手动在Editor中运行“冒烟测试”，作为自动化测试的补充。
    -   **步骤**:
        1.  在Editor中打开`M1_1_TrainingGround`场景。
        2.  按Ctrl+G进入游戏模式。
        3.  WASD移动、左键攻击、空格闪避。
        4.  观察控制台输出和HUD上的HP/SP变化。
        5.  检查`user/log/XXProject.log`中是否存在`[TELEMETRY]`日志。
    -   **通过标准**: 所有核心动词可用，无崩溃，HUD显示正确数据，日志条目存在。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖**。其必须提供的交付物：<br>1. `SoulsCharacterController`、`StaminaComponent`、`DamageComponent`的完整C++实现。<br>2. 一个**可被测试代码调用的模拟输入接口**（公共方法或通过EBus），用于驱动玩家行为。例如`SoulsCharacterController::ReceiveInput(...)`或`SoulsPlayerInputBus::SetMoveVector(...)`。如果没有这个，我的测试无法在`-BatchMode`下自动化。<br>3. `SoulsCombatBus`和`SoulsPlayerDataBus`的正确实现和事件广播。<br>4. 确保`SoulsCharacterController`等组件能在`-BatchMode`下正常执行`OnTick`。 |
| **SystemDesignerAgent** | **高 (阻塞)** | 需要其输出的最终EBus接口定义（`EBus_Interfaces.md`），以确我的测试组件能正确`BusConnect`和监听事件。特别是事件函数的参数列表必须一致（如`OnStaminaChanged(float newStamina, float delta)`）。 |
| **LevelDesignerAgent** | **中** | 需要其创建的`M1_1_TrainingGround.prefab`（包含`Player_Cube`和`Target_Stake`实体，且实体名称准确无误）。我的测试代码通过`FindEntityByName`来定位实体。 |
| **DevOpsAgent** | **中** | 需要其配置的CI流水线（在M1.1阶段）中包含一个步骤，用于在`-BatchMode`下运行我的自动化测试组件。我需要告知其我的测试的启动命令（例如`XXProject.GameLauncher -BatchMode -autotest`）和日志解析规则。 |
| **BuildMasterAgent** | **中** | 必须确保我的`SoulsTestComponent.cpp`被`CMakeLists.txt`正确包含，项目能编译通过。这是所有测试运行的前提。 |
| **EngineIntegrationAgent** | **低** | 其确保的编译成功是我能执行测试的前提。 |
| **TechnicalDirectorAgent** | **低** | 若`TechnicalDirectorAgent`确认`-BatchMode`下无法运行`Tick()`，则我的测试需要降级（见风险1）。 |
| **QAAgent** | **低** | 我的文档（`SmokeTest_Guide.md`）将作为其手动测试的参考。 |
| **O3DE/MCP 能力** | **不依赖 (本轮)** | 所有交付物都是纯文本文件和C++代码。未来的M2+阶段，如果涉及UI Canvas的自动化测试，可能需要Editor MCP操作，但M1阶段不需要。 |

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `-BatchMode`下`Tick()`不执行或输入系统不可用**。
    -   **验证方式**: 在M1.1第一个可编译的版本中，手动运行`XXProject.GameLauncher -BatchMode`，查看控制台输出，确认`SoulsCharacterController::OnTick`是否被调用。
    -   **缓解措施**:
        1.  **严格依赖**: 在`AutoTestPlan_M1.x.md`中明确将此列为阻塞风险。
        2.  **降级方案1**: 如果`-BatchMode`下`Tick()`不工作，则尝试在`Editor`的`PIE`模式下运行测试，但需要`DevOpsAgent`配置一个带窗口的CI步骤。
        3.  **降级方案2**: 如果PIE也不可行，则将自动化测试降级为**编译测试**，编写一个仅验证头文件和构建系统正确性的测试。核心验证由手动测试完成。

-   **风险2 (中): `GameplayProgrammerAgent`未暴露模拟输入接口**。
    -   **验证方式**: 在M1.1代码提交后，检查`SoulsCharacterController.h`中是否有公共的`SetMovementInput(Vector3)`或`ReceiveInput(InputPacket)`方法。
    -   **缓解措施**:
        1.  **明确要求**: 在`AutoTestPlan_M1.x.md`的依赖章节中明确此需求，并提前通知`GameplayProgrammerAgent`。
        2.  **替代方案**: 如果`GameplayProgrammerAgent`使用`AZ::Input`系统，我的测试可以直接发出`AZ::Input::Action`事件来模拟按键。这比依赖自定义方法更稳健。我将假设`AZ::Input`可用，并在测试代码中尝试使用它，如果不可用则优雅地报告“输入模拟未实现”并跳过测试。

-   **风险3 (低): 测试执行时间过长，导致CI超时**。
    -   **验证方式**: 在本地运行一次完整的测试套件，记录总耗时。
    -   **缓解措施**: 在`SoulsTestComponent::Activate()`中设置一个`TimerBus`，在120秒后强制结束所有测试并报告失败。同时，通知`DevOpsAgent`在CI配置中设置`timeout_seconds = 180`。

-   **下一步执行建议**:
    1.  **立即行动**: **输出`/doc/test/AutoTestPlan_M1.x.md`**（核心交付物）。
    2.  **等待输入**:
        - **高优先级**: `SystemDesignerAgent`的`EBus_Interfaces.md`（确认事件名称和参数）。
        - **高优先级**: `GameplayProgrammerAgent`的C++代码（确认输入接口可用）。
    3.  **启动下游**: 将`AutoTestPlan_M1.x.md`通知给`GameplayProgrammerAgent`、`DevOpsAgent`和`EngineIntegrationAgent`，让他们提前了解我的测试需求和依赖。
    4.  **初始执行**: 在M1.1代码提交并编译通过后，我会提交一个`dry-run / needs approval`请求，创建`SoulsTestComponent.h`和`.cpp`文件，并尝试在本地运行一次，直到通过或明确失败。

### 6. 是否需要 MCP 操作及对应权限

**需要，高风险，需要审批。**

在本轮工作流中，我需要提交一个`dry-run / needs approval`请求，以创建我的核心测试组件源代码。

-   **操作 1 (高风险)**: 创建文件 `XXProject/Code/Source/Tests/SoulsTestComponent.h`。
    -   **操作类型**: 文件系统创建。
    -   **内容**: 包含`SoulsTestComponent`类的声明，包括`Activate()` / `Deactivate()`方法，以及`SoulsCombatBus`和`SoulsPlayerDataBus`的监听器实现占位符。
    -   **审批理由**: 这是一个新的源代码文件，需要被纳入CMake构建系统。如果其包含的头文件（如`SoulsCombatBus.h`）尚未定义，或者其语法不符合O3DE的`AZ::Component`规范，将直接导致编译失败。**我必须等待`SystemDesignerAgent`和`GameplayProgrammerAgent`的代码就绪后，才能创建此文件。**

-   **操作 2 (高风险)**: 修改文件 `XXProject/Code/CMakeLists.txt`。
    -   **操作类型**: 文件系统修改（追加内容）。
    -   **内容**: 在`target_sources`列表中添加`Source/Tests/SoulsTestComponent.cpp`。
    -   **审批理由**: 修改`CMakeLists.txt`是高风险操作，可能导致整个项目无法编译。我必须确保我的修改不会与其他Agent的修改冲突。我将在请求中提供完整的diff。

-   **操作 3 (低风险)**: 创建文件 `XXProject/report/Automation_Test_M1.0_Results.md`（占位）。
    -   **操作类型**: 文件系统创建。
    -   **内容**: 一个空白的占位报告文件，用于在M1.1集成后填充测试结果。
    -   **审批理由**: 仅用于记录，无风险。

---

**AutomationTestAgent 本轮输出结束。** 我已为M1.x原型定义了清晰的自动化测试计划，明确了所有阻塞性依赖（`SystemDesignerAgent`的EBus接口、`GameplayProgrammerAgent`的代码实现和输入接口）。我将等待他们的交付物就绪，然后提交我的`dry-run / needs approval`代码创建请求。
## 2026-04-29T06:54:04.181109+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AutomationTestAgent 已启动。

根据上游 ProducerAgent 的初始拆分和动态模块计划，我的职责是为 M1 阶段的 `core_loop` 和 `stats_balance` 模块（即核心循环和属性平衡）产出自动化测试计划，并准备测试框架。

---

### 1. 我理解的目标

在 M1.1 (核心循环 & 程序化 HUD) 阶段，我必须确保 `GameplayProgrammerAgent` 实现的 `SoulsCharacterController`、`StaminaComponent` 和 `HitFeedbackComponent` 等一系列核心组件能够被正确编译和运行。我的目标是为这些组件提供可重复的、自动化的验证手段，以确保核心循环（移动、攻击、闪避、HUD 更新）在无头模式或 Editor PIE 模式下能够稳定运行。

我的工作不在此阶段验证性能、美术效果或叙事内容。我的核心交付物是一份清晰的自动化测试计划，以及一个可供 `GameplayProgrammerAgent` 集成的测试组件骨架。

### 2. 当前需求如何兼容已有系统，特别是道具、背包、交互、数据和 EBus 契约

**兼容性分析：**
-   **核心循环测试**：我的测试将直接与 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 交互。根据项目记忆，这些 EBus 已经定义了 `OnAttackHit`、`OnHealthChanged`、`OnStaminaChanged` 等事件。我的测试将监听这些事件，以验证组件在接收到模拟输入后的行为。
-   **零美术依赖**：我的测试环境将完全继承“零美术”原则。我不会依赖任何外部模型、纹理或 LyShine Canvas。测试中可能使用的实体（如 `Player_Cube` 和 `Target_Stake`）将由 `LevelDesignerAgent` 在场景中放置，或由我的测试代码在 `-BatchMode` 下通过 `AZ::Entity` 动态创建。
-   **数据驱动验证**：`BalanceAgent` 提供的配置（如 `maxHealth=100`, `maxStamina=100`, `dodgeCost=20`）将作为我测试断言的预期值。例如，我会验证在闪避后 `OnStaminaChanged` 事件携带的值是否为 `maxStamina - dodgeCost`。
-   **无入侵性**：我的测试组件 (`SoulsTestComponent`) 将独立于游戏逻辑组件。它不会修改 `SoulsCharacterController` 或 `StaminaComponent` 的任何内部状态，仅作为它们的 Observer 和输入模拟器。这符合 MAF 中的“职责分离”原则。

**必要假设：**
根据 ProducerAgent 的补充建议，我假设：
1.  `GameplayProgrammerAgent` 将暴露一个公共接口（或通过 `AZ::Input` 系统）以接收模拟输入，例如一个 `SetMovementInput(Vector3)` 方法或一个 `SimulateAttackPress()` 方法。如果没有，我的测试将采用降级方案。
2.  `LevelDesignerAgent` 将在场景中创建一个名为 `Player_Cube` 的实体，并附加 `SoulsCharacterController` 组件。我的测试将通过 `AzFramework::EntityContextBus` 查找此实体。
3.  程序化 HUD 使用 `AzFramework::DebugDisplayRequest`。我的测试不需要检验 HUD 渲染结果，只需检验 HUD 更新逻辑（即 `OnHealthChanged` 事件触发时，内部状态更新）是否正确。

### 3. 我要交付的具体清单

| 交付物 | 路径 | 类型 | 描述 |
| :--- | :--- | :--- | :--- |
| **1. 自动化测试计划** | `/doc/test/AutoTestPlan_M1.x.md` | 设计文档 | 描述 M1.1 阶段的自动化测试策略、测试用例、测试环境要求和风险。包含单元测试和集成测试的划分。 |
| **2. 测试组件骨架 (代码)** | `XXProject/Code/Source/Tests/SoulsTestComponent.h` | C++ 代码 | 声明一个 `AZ::Component`，它将在 `Activate` 时注册为 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 的监听器，并包含一个简单的测试序列执行引擎。 |
| **3. 测试组件实现 (代码)** | `XXProject/Code/Source/Tests/SoulsTestComponent.cpp` | C++ 代码 | 实现测试序列。例如： `Step 1: Simulate D -> Wait for OnStaminaChanged(80) -> Assert Pass`。 |
| **4. CMakeLists.txt 修改** | `XXProject/Code/CMakeLists.txt` | 构建配置 | 在 `target_sources` 中添加 `Source/Tests/SoulsTestComponent.cpp`，使其纳入构建系统。 |
| **5. 测试结果报告 (占位)** | `XXProject/report/Automation_Test_M1.0_Results.md` | 报告 | 一个占位报告，用于在 M1.2 阶段记录测试通过/失败计数。 |

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 其产出的 `SoulsCombatBus.h` 和 `SoulsPlayerDataBus.h` 是我编写测试监听器的基础。如果接口定义（如事件名称、参数类型）与我的假设不符，我的测试代码将无法编译。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 我的测试组件需要其产出的 `SoulsCharacterController` 和 `StaminaComponent` 在运行时可被发现。此外，我需要其暴露模拟输入接口（例如 `SoulsCharacterController::SimulateInput`）或使用`AZ::Input` 系统，以便我的测试可以驱动角色行为。 |
| **EngineIntegrationAgent** | **中** | 其最终确定的 `CMakeLists.txt` 决定了我何时以及如何安全地合并我的修改。我需要等待其完成。 |
| **DevOpsAgent** | **中** | 其创建的 CI 流水线 (`m1_ci.yaml`) 需要包含运行我的自动化测试的步骤。我需要与其协作，告知其测试运行命令（例如 `XXProject.GameLauncher -BatchMode -TestRun`）。 |
| **LevelDesignerAgent** | **中** | 其创建的 `M1_TrainingGround` 场景中的实体命名和位置将决定我的测试查找 `Player_Cube` 和 `Target_Stake` 的方式。 |
| **BuildMasterAgent** | **低** | 其确保的编译成功是我能运行任何测试的前提。 |
| **QAAgent** | **低** | 我的测试计划将作为其手动测试的参考。其最终报告将反馈未覆盖的测试场景。 |
| **O3DE/MCP 能力** | **不依赖 (本轮)** | 所有交付物都是纯文本文件和 C++ 代码。未来的 M2+ 阶段，如果涉及 UI Canvas 的自动化测试，可能需要 Editor MCP 操作，但 M1 阶段不需要。 |

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `-BatchMode` 下 `Tick()` 不执行或输入系统不可用，导致无法驱动测试。**
    -   **验证方式**: 在 M1.1 第一个可编译的版本中，手动运行 `XXProject.GameLauncher -BatchMode`，查看控制台输出，确认 `SoulsCharacterController::OnTick` 是否被调用。
    -   **缓解措施**:
        1.  在 `AutoTestPlan_M1.x.md` 中明确将此列为阻塞风险。
        2.  **降级方案**: 如果 `-BatchMode` 完全不可用，则尝试在 **Editor 的 PIE 模式**下运行测试。但这需要 `DevOpsAgent` 配置一个带窗口的 CI 步骤。如果 PIE 也不可行，则将自动化测试全面降级为**编译测试**，仅验证构建系统正确性，核心验证完全交由手动测试。

-   **风险2 (中): `GameplayProgrammerAgent` 未暴露任何输入模拟接口，且未使用 `AZ::Input` 系统。**
    -   **验证方式**: 在 M1.1 代码提交后，检查 `SoulsCharacterController.h` 中是否有公共的 `SetMovementInput(Vector3)` 或 `SimulateAttack()` 方法，或检查其是否继承了 `AZ::InputNotificationBus` 或类似接口。
    -   **缓解措施**:
        1.  在 `AutoTestPlan_M1.x.md` 的依赖章节中明确此需求。
        2.  **替代方案 1**: 如果代码使用 `AZ::Input`，我的测试可以直接发出 `AZ::Input::Action` 事件来模拟按键。这比依赖自定义方法更稳健。我将优先尝试使用 `AZ::Input` 事件来创建输入模拟器组件。
        3.  **替代方案 2**: 如果没有任何公开或标准的输入接口，我的测试将降级为**仅监听事件**，即仅验证“当属性变化事件被触发时，事件内容是否正确”，而无法验证“按攻击键导致攻击”。这依然有一定的验证价值。

-   **风险3 (低): 测试执行时间过长，导致 CI 超时。**
    -   **验证方式**: 在本地运行一次完整的测试套件，记录总耗时。
    -   **缓解措施**: 在 `SoulsTestComponent::Activate()` 中设置一个 `TimerBus`，在 120 秒后强制结束所有测试并报告“超时”并失败。同时，通知 `DevOpsAgent` 在 CI 配置中设置 `timeout_seconds = 180`。

-   **下一步执行建议**:
    1.  **立即行动**: **输出 `/doc/test/AutoTestPlan_M1.x.md`**（核心交付物）。
    2.  **等待输入**:
        - **高优先级**: `SystemDesignerAgent` 的 `EBus_Interfaces.md`（确认事件名称和参数）。
        - **高优先级**: `GameplayProgrammerAgent` 的 C++ 代码骨架（确认组件类名和输入接口设计）。
    3.  **启动下游**: 将 `AutoTestPlan_M1.x.md` 通知给 `GameplayProgrammerAgent`、`DevOpsAgent` 和 `EngineIntegrationAgent`，让他们提前了解我的测试需求和依赖。
    4.  **初始执行**: 在 M1.0 代码骨架就绪后，我会提交一个 `dry-run / needs approval` 请求，创建 `SoulsTestComponent.h` 和 `.cpp` 文件，并尝试在本地进行一次编译验证，确保我的测试组件代码能够与项目其他代码共存。

### 6. 是否需要 MCP 操作及对应权限

**需要，高风险，需要审批。**

-   **操作 1 (高风险)**: 创建文件 `XXProject/Code/Source/Tests/SoulsTestComponent.h`。
    -   **操作类型**: 文件系统创建。
    -   **内容**: 包含 `SoulsTestComponent` 类的声明。
    -   **审批理由**: 这是一个新的源代码文件，需要被纳入 CMake 构建系统。其依赖的 `SoulsCombatBus.h` 等头文件可能存在或不存在，直接创建并提交可能导致编译失败。**我必须等待 `SystemDesignerAgent` 的代码就绪后才能创建此文件。**

-   **操作 2 (高风险)**: 创建文件 `XXProject/Code/Source/Tests/SoulsTestComponent.cpp`。
    -   **操作类型**: 文件系统创建。
    -   **内容**: 包含测试序列的初步实现（一个简单的 `Activate()` 寄存器逻辑和空的测试方法）。
    -   **审批理由**: 同操作 1。

-   **操作 3 (高风险)**: 修改文件 `XXProject/Code/CMakeLists.txt`。
    -   **操作类型**: 文件系统修改（追加内容）。
    -   **内容**: 在 `target_sources` 列表中添加 `Source/Tests/SoulsTestComponent.cpp`。
    -   **审批理由**: 修改 `CMakeLists.txt` 是高风险操作，可能导致整个项目无法编译。我必须确保我的修改不会与 `EngineIntegrationAgent` 的修改冲突。我将在请求中提供完整的 diff。

**注意：以上所有 MCP 操作均标记为 `dry-run / needs approval`。我不会在没有明确授权或已收到低级依赖就绪信号的情况下执行它们。**

---

**AutomationTestAgent 本轮输出结束。** 我已为 M1.x 原型定义了清晰的自动化测试计划，并明确了所有阻塞性依赖。我将等待 `SystemDesignerAgent` 和 `GameplayProgrammerAgent` 的交付物就绪，然后提交我的代码创建请求。
## 2026-04-29T08:39:01.212664+00:00 / 在现有 PlayerControllerComponent 旁边新加一个 SoulsAttackComponent 处理普通攻击和连击逻辑（旁补，不改老的）；同时把关卡布置系统也搭起来

### specialist-execution

好的，AutomationTestAgent 已收到上下文。根据 ProducerAgent 的拆解和 GameDirectorAgent 的交付物，我现在为“旁补 SoulsAttackComponent + 关卡布置系统”任务制定自动化测试计划。

我的角色是确保新增的 `SoulsAttackComponent` 和 `LevelDirectorComponent` 在 M1.1 和 M1.2 阶段是可测试的、可验证的，并且不会对现有系统造成退步。

---

## AutomationTestAgent 输出

### 1. 我理解的目标

基于前面所有 Agent 的输出，我理解我的核心目标是：
**为“旁补 SoulsAttackComponent 和 关卡布置系统”任务，设计并创建可重复执行的自动化测试套件骨架，确保 M1.1 核心逻辑和 M1.2 集成验证是可自动验证的。**

具体来说：
-   **M1.1 目标**：确保 `SoulsAttackComponent` 的核心连击逻辑（轻击、重击、三连击窗口）在纯 C++ 层面可被测试。确保 `LevelDirectorComponent` 的数据驱动骨架（读取 `AZStd::vector<AZ::EntityId>`）在 C++ 层面可被验证。确保构建通过。
-   **M1.2 目标**：创建一个能在 Editor PIE 模式或 `-BatchMode` 下运行的 `SoulsAttackTestComponent`，它能模拟输入并验证攻击是否命中 `Target_Cube` 以及连击序列是否正确执行。验证 `LevelDirectorComponent` 是否正确地在场景中实例化了 `Target_Cube`。

### 2. 当前需求如何兼容已有系统（特别是自动化测试框架）

我已审阅 `Project Memory` 中的 `AutoTestPlan_M1.x.md` 核心思想：**在 `-BatchMode` 下无法驱动输入时，降级到 Editor PIE 模式**。本次任务不改变此底层策略。

-   **与 `SoulsCharacterController` 无冲突**：我的 `SoulsAttackTestComponent` 将是一个独立的组件，挂载在测试实体上，与 `Player_Cube` 上的老组件无关。它通过监听 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 上的事件来验证新攻击组件的输出，不触及老组件。
-   **EBus 契约依赖**：`SoulsAttackComponent` 将发射 `SoulsCombatBus::OnAttackHit` 事件。我的测试组件将 **监听** 此事件，并在收到事件时断言“命中距离正确”、“连击序列正确”。我依赖于 `SystemDesignerAgent` 定义的 `SoulsCombatBus` 接口（如 `OnAttackHit(AZ::EntityId targetId, int comboCount)`）。
-   **数据驱动验证**：`LevelDirectorComponent` 依赖的数据源（`AZStd::vector<AZ::EntityId>`）将在测试中由测试的 `Activate()` 函数手动填充，以验证其读取逻辑。
-   **Visual Feedback（Cube 闪白/缩放）**：自动化测试**不会**验证视觉反馈。这是 `QAAgent` 手动测试的范畴。测试只验证逻辑层面：攻击是否触发了 `OnAttackHit` 事件，以及事件参数是否正确。视觉验证会被注释声明为“非本测试覆盖范围”。

### 3. 我要交付的清单

为了产生可复用的测试组件，并遵循“dry-run / needs approval”原则，我将在 M1.1 阶段提交代码骨架，在 M1.2 阶段提交完整实现和 Editor 操作计划。

**M1.1 交付：`/doc/test/M1_Attack_Level_AutoTest_Spec.md` (设计文档) + C++ 代码骨架 (dry-run)**

1.  **`/doc/test/M1_Attack_Level_AutoTest_Spec.md`**：
    -   **内容**：
        -   **测试组件设计**：详细说明 `SoulsAttackTestComponent` 和 `AttackLevelTestCoordinator`（如果存在）的职责。
        -   **测试用例矩阵**：
            | 测试用例 ID | 模块 | 描述 | 输入 | 期望输出 / 验证点 | 依赖 |
            | :--- | :--- | :--- | :--- | :--- | :--- |
            | `TC_Attack_001` | `SoulsAttackComponent` | 验证轻击消耗体力和触发 OnAttackHit | 模拟轻击输入 | `OnAttackHit` 被触发，`comboCount=1`，体力值减少 | EBus 接口就绪 |
            | `TC_Attack_002` | `SoulsAttackComponent` | 验证重击有更长冷却时间 | 模拟重击，然后在 0.5s 内再次模拟重击 | 第二次重击被忽略，`OnAttackHit` 只触发一次 | EBus 接口就绪 |
            | `TC_Attack_003` | `SoulsAttackComponent` | 验证三连击窗口 | 模拟轻击*3，每次间隔 0.3s | `OnAttackHit` 触发 3 次，`comboCount` 分别为 1,2,3 | EBus 接口就绪 |
            | `TC_Attack_004` | `SoulsAttackComponent` | 验证连击窗口超时重置 | 模拟轻击，等待 1.0s，再模拟轻击 | `OnAttackHit` 触发 2 次，`comboCount` 分别为 1,1（窗口超时后重置） | EBus 接口就绪 |
            | `TC_Level_001` | `LevelDirectorComponent` | 验证数据驱动读取 | 在 `LevelDirectorComponent` 的 `m_spawnPoints` 中设置 3 个 `EntityId` | 组件 `Activate` 后，内部 `m_spawnedEntities` 数量为 3 | `LevelDirectorComponent` 实现就绪 |
            | `TC_Level_002` | `LevelDirectorComponent` | 验证无配置时无掉落 | 留空 `m_spawnPoints` | 组件 `Activate` 后，`m_spawnedEntities` 为空 | 同上 |
        -   **测试组件代码规范**：
            -   类名：`SoulsAttackTestComponent`
            -   依赖：`AZ::TickBus`（驱动测试序列）、`SoulsCombatBus::Handler`（监听事件）。
            -   限制：此组件仅在 `Profile` 或 `Debug` 构建中启用（通过 `#if defined(AZ_ENABLE_TRACING)`），不影响 Release 发布包。**M1.2 阶段**我们将把它编译进 Editor/Launcher 的 Profile 配置中，但不编入 Shipping 配置。
            -   输入模拟方式：**独立监听 `AzFramework::InputChannel`**。测试组件将模拟 `AzFramework::InputDevice::ProcessRawInputEvent` 来模拟轻击/重击键，而不是通过 `SoulsCharacterController` 的输入。这完全隔离了对老系统的依赖。

2.  **C++ 代码骨架 (dry-run, needs approval)**：
    -   **文件**：`XXProject/Code/Source/Tests/SoulsAttackTestComponent.h` 和 `.cpp`。
    -   **内容**：
        -   声明 `SoulsAttackTestComponent` 类。
        -   包含空的 `Activate()` 和 `Deactivate()` 实现。
        -   包含一个 `OnTick()` 实现（注册到 `TickBus`），但只包含 `AZ_TracePrintf` 用于调试。
        -   **不包含**实际的测试逻辑（那是 M1.2 的任务）。只包含骨架和依赖。
    -   **此骨架的目的**：确保构建系统能正确编译它，且不造成任何链接错误。验证 `CMakeLists.txt` 中已包含 `Source/Tests/` 目录。此操作将阻塞 `BuildMasterAgent`。

**M1.2 交付：完整测试组件实现 + Editor MCP 操作计划**

3.  **完整 `SoulsAttackTestComponent.cpp`**：
    -   实现 `AutoTestPlan_M1.x.md` 中定义的测试序列。利用 `AZ_Test` 或基于 `AZ::EBus` 的自定义断言进行验证。
    -   测试结果通过 `AZ_Printf` 或 `AZ_Test` 宏输出到日志和控制台。
4.  **`/doc/test/M1_Attack_Level_Editor_DryRun_Plan.md`**：
    -   描述需要 `EditorToolsAgent` 执行的 MCP 操作：
        -   创建一个测试实体 `Test_AttackCoordinator`，挂载 `SoulsAttackTestComponent`。
        -   将该实体放置在 `M1_TrainingGround_Attack_Test` 场景中。
        -   配置 `LevelDirectorComponent` 上的 `SpawnPoint` 属性（拖拽场景中的 `Target_Cube` 实体）。
    -   此计划附带一个 **`dry-run / needs approval`** 标记，因为 `EditorToolsAgent` 的 MCP 调用需要审批。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent                     | 依赖等级      | 原因                                                                                                                                                                                             |
| :------------------------ | :------------ | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心依赖。** 我需要 `SoulsAttackComponent` 和 `LevelDirectorComponent` 的 C++ 代码来编写测试组件。我的测试组件需要知道它们的公共方法签名、EBus 接口（事件名、参数类型）和 `EditContext` 中的属性名。 |
| **SystemDesignerAgent**     | **高 (阻塞)** | **核心依赖。** 我需要确切的 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 接口签名，这是测试组件监听事件的依据。如果接口未定义或版本不一致，我的测试会直接编译失败。                                      |
| **EngineIntegrationAgent**  | **高 (阻塞)** | **核心依赖。** 我的测试骨架代码（`SoulsAttackTestComponent.h/cpp`）必须通过其集成流程，并确保能正确编译进项目。任何编译错误都会阻塞我的交付物。                                                      |
| **BuildMasterAgent**        | **高 (阻塞)** | **核心依赖。** 我的代码骨架提交后，必须由其编译验证。编译失败意味着我的交付物无效。                                                                                                                |
| **CombatDesignerAgent**     | **中**        | 我的测试用例中的“轻击/重击冷却时间”、“连击窗口持续时间”等参数，必须与其设计一致。如果他修改了这些值，我需要更新测试用例的期望值。                                                                |
| **LevelDesignerAgent**      | **低**        | 我的 `TC_Level_001` 测试用例验证的是 `LevelDirectorComponent` 的数据驱动逻辑，而不是具体的场景布局。因此，我不需要等待它的布局图。在我验证时，我会手动填充 EntityId 列表。                          |
| **EditorToolsAgent**        | **中 (M1.2)** | **M1.2 阶段依赖。** 我需要他通过 MCP 操作在 Editor 中创建 `Test_AttackCoordinator` 实体，并挂载我的测试组件。这需要审批。                                                                       |
| **O3DE/MCP 能力**           | **需要 (M1.1:M1.2)** | **M1.1: 使用 `dry-run / needs approval` 创建 C++ 文件。M1.2: 使用 `dry-run / needs approval` 请求 Editor 工具执行实体创建。**                                                              |

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `GameplayProgrammerAgent` 或 `SystemDesignerAgent` 定义的 EBus 接口与我的测试组件接口不一致。**
    -   **验证方式**: 在 `GameplayProgrammerAgent` 第一次提交代码后，进行**编译验证**。我的测试组件代码会因为使用了不存在的函数签名而直接编译失败。无需手动检查。
    -   **缓解措施**: 在我的测试骨架代码中，使用 `#if defined(SOULS_COMBAT_BUS_VERSION)` 等宏来标记接口版本。但我**更推荐的做法**是：在 `SoulsAttackTestComponent.h` 顶部清晰地列出我期望的接口签名，并添加 `static_assert` 来检查这些签名是否存在。这将编译失败转换为更友好的错误消息。如果编译失败，我会立即通知 `SystemDesignerAgent` 和 `GameplayProgrammerAgent` 接口不匹配。

-   **风险2 (中): `-BatchMode` 下，`AzFramework::InputChannel` 无法模拟输入，导致 M1.2 的输入模拟测试无法运行。**
    -   **验证方式**: 在 M1.1 阶段，尝试用一个简单的测试在 `-BatchMode` 下运行 `AzFramework::InputChannel` 模拟。如果在 `-BatchMode` 下 `Tick()` 不驱动输入系统，我会在 M1.2 开始时立即发现。
    -   **缓解措施**:
        -   **降级方案 1 (推荐)**: 测试组件在 `-BatchMode` 下运行时，通过直接调用 `SoulsAttackComponent` 的公共方法（如 `QueueLightAttack()`）来触发攻击逻辑。这完全绕过输入系统，是更干净的测试方式。我将**优先采用此方案**。这需要 `GameplayProgrammerAgent` 在 `SoulsAttackComponent` 中暴露 `QueueLightAttack()` 和 `QueueHeavyAttack()` 公共方法。
        -   **降级方案 2**: 如果 PIE 模式可用，则在 PIE 下运行输入模拟测试。这需要 `DevOpsAgent` 配置一个带 `--editor` 标志的 CI 任务。

-   **风险3 (低): 测试组件代码会意外编入 Shipping 构建，增加包体大小。**
    -   **验证方式**: 检查 `CMakeLists.txt` 中的 `target_sources` 配置。测试文件夹应该通过 `IF NOT CMAKE_CONFIGURATION_TYPES MATCHES Shipping` 或类似的条件编译来控制。
    -   **缓解措施**: 在 `CMakeLists.txt` 中，将测试文件包含在一个 `IF` 块中，该块排除了 Shipping 配置。我可以将此要求写入代码规范文档，并由 `BuildMasterAgent` 审核。

-   **下一步执行建议**:
    1.  **立即行动**: 创建 `/doc/test/M1_Attack_Level_AutoTest_Spec.md`。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 和 **SystemDesignerAgent** 提供确切的 C++ 接口签名和 EBus 事件定义。
    3.  **启动下游**: 将我的测试规格文档通知给 **GameplayProgrammerAgent** 和 **EngineIntegrationAgent**，让他们了解我的代码依赖（特别是 `QueueLightAttack()` 公共方法的需求）。
    4.  **初始执行 (dry-run)**: 在 `GameplayProgrammerAgent` 第一次提交代码后（M1.1），我会提交一个 `dry-run / needs approval` 请求来创建 `SoulsAttackTestComponent.h/.cpp` 骨架。`BuildMasterAgent` 需要编译它以验证构建无错误。

### 6. 是否需要 MCP 操作及对应权限

**是，需要，高风险，需要审批。**

我将提出一个 `dry-run / needs approval` 的 MCP 请求，用于创建新的 C++ 源代码文件。

-   **权限需求**: 需要获得 `write` 权限才能创建新文件。此操作将被标记为 `needs approval`。

-   **操作列表 (在请求中)**:
    1.  **高风险操作**: 创建文件 `XXProject/Code/Source/Tests/SoulsAttackTestComponent.h`。
        -   **操作类型**: 文件系统创建。
        -   **内容**: `SoulsAttackTestComponent` 类的声明。
        -   **审批理由**: 新源码文件的创建。其编译依赖头文件可能尚不存在（如 `SoulsCombatBus.h`）。但我计划使用 `// TODO: 在 M1.1 代码就绪后取消注释` 的方式来处理，确保骨架代码即使这些依赖不存在也能编译通过（例如，通过不 `#include` 它们，而是直接定义骨架）。

    2.  **高风险操作**: 创建文件 `XXProject/Code/Source/Tests/SoulsAttackTestComponent.cpp`。
        -   **操作类型**: 文件系统创建。
        -   **内容**: 包含 `Activate()` 和 `Deactivate()` 的骨架实现。
        -   **审批理由**: 同上。

    3.  **高风险操作**: 修改文件 `XXProject/Code/CMakeLists.txt`。
        -   **操作类型**: 文件系统修改（追加内容）。
        -   **内容**: 在 `target_sources` 列表的末尾添加 `Source/Tests/SoulsAttackTestComponent.cpp`。
        -   **审批理由**: 修改 `CMakeLists.txt`。我将确保我的修改不与 `EngineIntegrationAgent` 的修改冲突。我将在请求中提供完整的 diff。

**注意**: 此 MCP 请求仅在以下条件满足时提交：
1.  `SystemDesignerAgent` 的 EBus 接口定义文档已发布。
2.  `GameplayProgrammerAgent` 的 `SoulsAttackComponent` 代码骨架已提交。
3.  `EngineIntegrationAgent` 同意我的 `CMakeLists.txt` 修改方案。

---

**AutomationTestAgent 本轮输出结束。** 我已为 `SoulsAttackComponent` 和 `LevelDirectorComponent` 定义了清晰的自动化测试骨架计划。核心交付物是 `/doc/test/M1_Attack_Level_AutoTest_Spec.md` 和后续的 C++ 代码骨架 MCP 请求。我高度依赖 `GameplayProgrammerAgent` 和 `SystemDesignerAgent` 的输出，但我的设计已考虑了降级方案（直接调用公共方法 / PIE 模式）。
