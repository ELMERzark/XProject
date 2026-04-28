## 2026-04-28T09:29:21.939348+00:00 / 我要做一个第三人称动作原型

### specialist-execution

好的，GameplayDesignerAgent 已接收任务。作为本轮工作流中负责定义玩家输入与能力映射的 Agent，我将基于 Producer 的初始拆解、GameDirector 的核心玩法规则以及 CreativeDirector 的体验调性，产出我的设计交付物。

---

### 1. 我理解的目标

为“第三人称动作原型”定义**玩家输入（Input）** 与**角色能力（Ability）** 之间的**精确映射关系**，确保玩家操作直观、反馈一致，并与 GameDirector 定义的规则深度绑定。

**具体目标**：
- 明确玩家通过键盘/鼠标可以执行哪些**原子动作**。
- 将这些动作映射到具体的**能力**（移动、奔跑、跳跃、攻击）。
- 定义能力的**启用条件**和**输入优先级**（例如，攻击时不能移动）。
- 确保所有输入都能被 O3DE 的输入系统识别，并触发对应的 EBus 事件。

### 2. 当前需求如何兼容已有系统

这是项目的首个任务，**项目持久记忆中无任何历史数据**。因此，从 GameplayDesigner 角度看，当前需求不构成冲突。

但为保障未来兼容，我将在设计中建立以下基础约定，这些约定将直接映射到 **O3DE 的输入绑定系统**和 **EBus 事件架构**上：

- **已识别的依赖项**：
    - **GameDirectorAgent 的 `CoreLoopSpec.md`**：定义了角色的状态（移动、攻击、跳跃），这些状态将成为我定义输入启用/禁用条件的直接依据。
    - **CreativeDirectorAgent 的 `GameDesignDoc.md`**：定义了“掌控感”和“即时反馈”的体验调性，这决定了输入延迟必须极低，且按键映射必须符合直觉。
    - **SystemDesignerAgent 未来产出的 `SystemBusContract.md`**：我的输入触发的能力（如 `Move()`, `Jump()`, `Attack()`）将直接调用 `PlayerControllerBus` 和 `CombatBus` 上定义的事件。
- **命名规范**：我将遵循 CreativeDirector 的建议，所有输入相关的命名使用英文，并采用 `InputMap_` 前缀，例如 `InputMap_Player`。
- **EBus 契约预留**：我将定义以下核心 EBus 事件，作为与 GameplayProgrammer 的接口契约：
    - `PlayerInputBus::OnMoveInputChanged(Vector3 Direction)`：当移动输入变化时触发。
    - `PlayerInputBus::OnJumpPressed()`：当跳跃键被按下时触发。
    - `PlayerInputBus::OnAttackPressed()`：当攻击键被按下时触发。
    - `PlayerInputBus::OnSprintToggled(bool IsSprinting)`：当奔跑状态切换时触发。

### 3. 我的交付清单

我将产出 `/design/InputAbilityMap.md`，作为本原型的玩家输入与能力映射规格文档。

**交付物：`/design/InputAbilityMap.md` - 输入与能力映射表**

该文档将包含以下核心内容：

1.  **支持的输入设备**：键盘 + 鼠标（不考虑手柄等其他输入，作为保守假设）。
2.  **动作到按键的映射表**：

| 动作 (Action) | 按键 (Key) | 触发方式 | 备注 |
| :--- | :--- | :--- | :--- |
| **移动 (Move)** | **W/A/S/D** | 持续按压 | 方向基于摄像机朝向（使用O3DE `CameraRequestsBus` 获取）。 |
| **奔跑 (Sprint)** | **左Shift** | 按压切换 | 在移动期间按住可切换至奔跑状态，松开恢复行走。 |
| **跳跃 (Jump)** | **空格** | 单次按压 | 仅在地面状态（`IsOnGround` 为 true）时启用。 |
| **攻击 (Attack)** | **鼠标左键** | 单次按压 | 仅在非攻击状态（`IsAttacking` 为 false）时启用。触发后立即发送 `OnAttackPressed` 事件。 |
| **视角控制 (View)** | **鼠标移动** | 持续移动 | 控制摄像机水平/垂直旋转（由 `CameraComponent` 自身处理，不通过本映射表）。 |

3.  **能力启用条件与优先级矩阵**：
    - **移动**：始终启用，但攻击时强制禁用。
    - **奔跑**：仅在移动状态（W/A/S/D 有输入）且非攻击状态时启用。
    - **跳跃**：仅在地面状态且非攻击状态时启用。
    - **攻击**：始终启用，但攻击动画播放期间及后摇冷却期间禁用（由 GameplayProgrammer 在 `CombatComponent` 中实现，输入层仅作初步过滤）。

4.  **输入配置指南**：
    - 所有输入映射将通过 **O3DE 的 Input Binding System** 配置，并存储为 `.inputbinding` 资产文件，路径为 `Assets/Input/InputMap_Player.inputbinding`。
    - 输入事件将直接连接到 `PlayerInputBus` 上对应的 `Event` 处理器。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖的 Agent**：
    - **GameDirectorAgent**：我需要其 `CoreLoopSpec.md` 中关于状态切换（如 `Attacking` 状态）的最终定义，以确定我的输入映射的启用/禁用边界。
    - **SystemDesignerAgent**：我需要其 `SystemBusContract.md` 中 `PlayerInputBus`、`PlayerControllerBus`、`CombatBus` 的最终接口定义，以确保我触发器与下游组件的 EBus 事件完全匹配。
    - **GameplayProgrammerAgent**：我的输出文档将作为其编写 `PlayerInputComponent.cpp`（或 Lua 脚本）的直接蓝图。他需要根据我的 `InputAbilityMap.md` 实现输入监听与动作逻辑的连接。

- **依赖的 O3DE/MCP 能力**：
    - O3DE 的 **Input Binding System** API：用于创建和管理 `.inputbinding` 资产。
    - O3DE 的 **EBus** 系统：用于发布 `PlayerInputBus` 事件。
    - 本轮无需要 MCP 操作。

### 5. 风险、验证方式、下一步执行建议

- **风险1：输入映射不符合直觉**。
    - **验证方式**：QA 在测试时，使用默认的键盘鼠标布局进行游玩。如果玩家经常按错键（例如，习惯用 E 攻击而不是鼠标左键），可能需要在后续迭代中引入自定义按键映射。但在原型阶段，`鼠标左键攻击` 是第三人称动作游戏最直观的默认方案，风险低。
- **风险2：输入优先级逻辑产生冲突**（例如，攻击与移动状态切换不及时，导致玩家感觉“卡手”）。
    - **验证方式**：GameplayProgrammer 在实现时，需要在状态机逻辑中严格定义**输入采样到状态切换**的延迟。QA 在 M2 验收时，需测试以下边缘场景：1）攻击动画刚结束立即移动；2）攻击动画期间按下跳跃不应执行；3）奔跑时攻击，攻击结束后应恢复奔跑状态（此项取决于 Design 是否支持）。
- **风险3：O3DE Input Binding 系统配置复杂**。
    - **验证方式**：由 GameplayProgrammer 在 M1 阶段先完成一个简单的 Input Binding 资产（仅包含移动和视角），验证系统链路（键盘 -> Input Component -> `PlayerInputBus` -> PlayerController）是否完整。此风险在 M1 即可暴露，不应阻塞 M2 和 M3。
- **下一步执行建议**：
    1.  **立即行动**：我将输出 `/design/InputAbilityMap.md` 文档，等待 **GameDirector** 和 **SystemDesigner** 的最终规格确认后再冻结。
    2.  **启动下游**：文档完成后，**GameplayProgrammerAgent** 可以开始基于此表设计 `PlayerInputComponent` 的实现逻辑，并准备创建 `InputMap_Player.inputbinding` 资产。
    3.  **不需要 MCP 操作**：本轮仅产出设计文档。`.inputbinding` 资产的创建将在后续 M1 技术实现阶段由 GameplayProgrammer 通过 MCP 触发的 Editor 操作完成（如需）。
