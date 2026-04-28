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
## 2026-04-28T10:52:38.661368+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，作为 **GameplayDesignerAgent**，我已收到 ProducerAgent 和 GameDirectorAgent 的上下文。我的职责是将 GameDirector 定义的体验目标和验收标准，转化为可供 GameplayProgrammerAgent 直接实现的玩法机制和交互规则。

---

## GameplayDesignerAgent 交付物

### 1. 我理解的目标

作为 GameplayDesignerAgent，我的目标是设计一套清晰、可实现的交互规则，确保玩家 Cube 在 20x20m 训练场中能获得“类魂”风格的核心体验。具体来说，我需要定义：
- **玩家动词**：移动、旋转视角、攻击。
- **输入绑定**：将玩家操作（WASD、鼠标）映射到对应的游戏行为。
- **玩家状态机**：定义玩家在 Idle、Moving、Attacking、CoolingDown 等状态间的转换规则和限制。
- **攻击检测规则**：精确描述 60 度扇形、2m 半径的攻击如何判定，包括检测的触发时机、执行频率和反馈流程。
- **目标交互规则**：定义目标在受到攻击时的响应（颜色变化、弹跳、销毁）。

最终目标是让 `GameplayProgrammerAgent` 能够根据此设计，直接编写 `PlayerControllerComponent`、`CombatComponent` 和 `HealthComponent` 的 C++ 代码。

### 2. 当前需求如何兼容已有系统

经过与项目长期记忆和 GameDirector 产出的比对，新需求与既有系统完全兼容，**不需要对道具、背包、交互系统或数据层进行任何修改**。

| 既有记忆/系统 | 新需求映射 | 兼容性状态 |
| :--- | :--- | :--- |
| **性能风险1（碰撞检测性能）** | 攻击检测使用 `OverlapSphere`（基于性能考虑，从 M2 直接开始使用，而非 `CapsuleCast` 再回退） | 兼容，且主动优化。我的设计将要求攻击检测**仅在攻击键按下的那一刻执行一次**，而不是每帧执行，以完全规避风险1。 |
| **性能风险2（摄像机/Spring Arm）** | 使用 `Camera::EnableFrustumCulling` 和子帧更新策略，减少 CPU 开销 | 兼容。我的设计假设摄像机行为由 `SpringArmComponent` 或类似标准组件实现，无额外自定义逻辑。 |
| **性能风险3（资产加载/卸载）** | M3 前在关卡初始化时异步加载所有特效和音效资产 | 兼容。我的设计将要求 GameplayProgrammer 在 `M3` 阶段的关卡初始化函数中，调用 `Asset::BlockUntilReady` 确保所有反馈资产就绪。 |
| **道具/背包/交互系统** | **无使用** | 完全兼容。游戏机制不依赖任何道具、背包或交互 UI。 |
| **EBus 契约** | 使用 `CombatBus::OnAttackHit`, `HealthBus::OnHit`, `HealthBus::OnHealthZero`, `FeedbackBus::OnCubeColorChange` (来自 SystemDesignerAgent) | 兼容。我的设计中将明确指定这些总线的调用时机和传递参数。 |
| **数据层** | 仅使用 `HealthComponent`，存储 `int` 血量 | 兼容。无需引入其他数据层。 |

关键调整：**攻击检测直接从 `OverlapSphere` 开始**。项目记忆中原计划先尝试 `CapsuleCast` 再回退。但由于 GameDirector 强调“性能就是功能”，且我们的场景是静止的目标，`OverlapSphere` 完全满足需求且性能开销更低。因此我将在设计中直接指定使用 `OverlapSphere`，作为性能优化的默认方案。

### 3. 我要交付的具体清单

作为 GameplayDesignerAgent，我将产出以下设计文档，覆盖 M2（核心玩法）和 M3（反馈与闭环）的设计：

#### 交付物 1: `/design/InputAbilityMap.md` (输入与能力映射)

**内容要点**：

| 玩家输入 | 能力/动作 | 绑定细节 | 说明 |
| :--- | :--- | :--- | :--- |
| `W` / `Up` | `MoveForward()` | 按下时持续触发，松开停止 | 角色沿面向方向移动 |
| `S` / `Down` | `MoveBackward()` | 同上 | 角色向后移动，速度保持 5 m/s 不变 |
| `A` / `Left` | `StrafeLeft()` | 同上 | 角色向左平移 |
| `D` / `Right` | `StrafeRight()` | 同上 | 角色向右平移 |
| `Mouse X + Y` | `RotateCamera()` | 鼠标移动时驱动弹簧臂旋转 | 水平旋转（Yaw）跟随鼠标 X，垂直旋转（Pitch）跟随鼠标 Y |
| **`Mouse Left Button`** | `Attack()` | **按下时触发一次** | 这是核心攻击动作，按下时立即执行攻击检测逻辑 |

**状态机**：玩家在 `Moving` 或 `Idle` 状态时，攻击键可用。攻击键按下后，角色立即进入 `Attacking` 状态（持续 0.1s 前摇），然后触发检测并进入 0.3s 冷却。冷却结束后，回到 `Idle` 或 `Moving`。**攻击期间，玩家可以移动**（但速度减半至 2.5 m/s），以保持战斗的流畅感。

#### 交付物 2: `/design/CombatDesign.md` (战斗机制详细设计)

**攻击检测规则**：
- **触发时机**：按下攻击键时**立即执行一次** `OverlapSphere` 检测。**不播放攻击动画或延迟**，以保证反馈即时性。
- **检测参数**：
  - 形状: `OverlapSphere` (球体)
  - 半径: 2.0 m
  - 中心点: 玩家 Cube 位置沿面向方向偏移 1.0 m (确保检测范围覆盖扇形的前半部分)
  - 筛选层: `TargetLayer` (仅检测目标 Cube)
- **扇形限制**：检测到目标后，额外计算目标与玩家面向方向的夹角。如果夹角绝对值 > 30 度（即扇形的半宽），则忽略该目标。这确保只有正前方 60 度内的目标被命中。
- **性能优化**：此 `OverlapSphere` **仅在攻击键按下时执行一次**。不连续检测。

**反馈流程**（从攻击键按下到反馈结束）：
1.  **按下攻击键** → `CombatComponent::Attack()` 被调用。
2.  **执行检测** → 调用 `Physics::Overlap(Shape, Position, Rotation, Filter)`。
3.  **结果处理**：
    - **命中**：遍历所有命中目标，调用 `HealthBus::OnHit(1)` 对目标造成伤害。
    - **未命中**：无任何反馈，玩家立即回到待机状态。
4.  **进入冷却**：无论命中与否，攻击后都进入 0.3s 冷却。冷却期间 `Attack()` 立即返回。
5.  **冷却结束**：通过 `AZ::TickBus` 或定时器，在 0.3s 后自动清除冷却标志。

**目标交互规则**：
- **受到伤害 (`HealthBus::OnHit`)**：当目标接收到伤害后：
  - `FeedbackBus::OnCubeColorChange(eTargetEntity, Color::Red)` → 目标变为红色。
  - `FeedbackBus::OnCubeBounce(eTargetEntity, 0.1m)` → 目标向上弹跳 0.1m。
  - `HealthBus::OnHealthZero` → 如果血量 ≤ 0，触发销毁反馈。
- **销毁 (`HealthBus::OnHealthZero`)**：当目标血量归零：
  - `FeedbackBus::OnCubeExplode(eTargetEntity)` → 目标 Cube 消失，生成 8 个小 Cube 向量喷射。
  - `FeedbackBus::OnTargetDespawn(eTargetEntity)` → 目标实体被隐藏或销毁。

**玩家反馈**：
- 当攻击命中时，**`FeedbackBus::OnCameraShake(0.05f, 0.1f)`** → 摄像机轻微震动，给玩家确认感。
- 攻击未命中时，**不触发任何玩家反馈**。

#### 交付物 3: `/design/PlayerStateMachine.md` (玩家状态机)

使用 Mermaid 状态图格式：
```
stateDiagram-v2
    [*] --> Idle
    Idle --> Moving: WASD 按下
    Moving --> Idle: WASD 松开
    Idle --> Attacking: 鼠标左键按下
    Moving --> Attacking: 鼠标左键按下
    Attacking --> CoolingDown: 攻击检测完成
    CoolingDown --> Idle: 冷却结束 (0.3s)
    CoolingDown --> Moving: 冷却结束 + WASD 按下
```

**状态限制**：
- **Idle/Moving**：可随时攻击。
- **Attacking**：不可移动，不可再次攻击。角色原地播放攻击动作（这里指 Cube 前端闪烁或颜色变化，持续约 0.1s）。
- **CoolingDown**：可移动（速度减半 2.5 m/s），不可攻击。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**：
    - **GameDirectorAgent**：其 `/design/CoreLoopSpec.md` 定义了所有数值（攻击范围、冷却时间、伤害等），我的设计文档直接引用这些数值。**依赖等级：高**。
    - **SystemDesignerAgent**：其 `/design/SystemBusContract.md` 必须定义 `CombatBus::OnAttackHit`、`HealthBus::OnHit`、`FeedbackBus::OnCubeColorChange` 等 EBus 事件的具体参数类型。我的设计基于这些总线。**依赖等级：高**。
    - **CreativeDirectorAgent**：其 `/design/ArtToneGuideline.md` 定义了具体的颜色值（如命中时的红色），我的设计引用这些颜色。**依赖等级：中**。
    - **TechnicalDirectorAgent**：其 `/tech/TechnicalDesign.md` 确认了使用 `PhysX` 和 `OverlapSphere`，我的设计以此为技术基石。**依赖等级：中**。
    - **GameplayProgrammerAgent**：我产出的所有设计文档将直接输入给该 Agent，由其编写 C++ 代码实现。**依赖等级：高**。
    - **ScriptingAgent**：如果部分反馈逻辑（如 Cube 颜色变化）通过 Lua 实现，`ScriptingAgent` 将需要我的 EBus 事件定义。**依赖等级：低**。

- **O3DE/MCP 能力**：**本轮不需要任何 MCP 操作**。我的产出纯文档，不涉及 Editor、IDE 或项目文件修改。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高)：攻击检测的目标筛选层 (`TargetLayer`) 可能未在 GameplayProgrammer 的代码中正确配置。**
    - **验证方式**：在 M2 验收时，QA 测试 `AC_M2_01` (攻击命中)。如果攻击无法命中，则检查 `OverlapSphere` 的碰撞过滤掩码。若不生效，说明 Layer 配置错误。
    - **缓解措施**：在 `CombatDesign.md` 中明确指定碰撞层 ID (`eTargetLayer = 2`)，并指示 GameplayProgrammer 在启动时创建一个静态的 `CollisionFilter` 设置。

- **风险2 (中)：0.3s 冷却时间在实现为“硬”冷却（完全禁止攻击），可能导致玩家感觉“卡手”，不随性。**
    - **验证方式**：在 M2 体验时，由 QA 或 Designer 评估。如果感觉“攻击不跟手”，需要调整冷却策略。
    - **缓解措施**：我将在 `CombatDesign.md` 中注明：**冷却时间是一个可选参数 `AttackCooldown`，可在 `.cfg` 文件中调整**。另外，设计上允许玩家在冷却期间移动，以减轻“卡手”感。

- **下一步执行建议**：
    1.  **立即行动**：输出上述 3 个设计文档的草稿。
    2.  **等待输入**：等待 **SystemDesignerAgent** 产出的 `SystemBusContract.md` 最终定稿。如果其中定义的 EBus 参数与我的设计不符，我需要更新我的文档。
    3.  **启动下游**：我的设计完成后，可以直接交给 **GameplayProgrammerAgent** 开始编码。同时，**QA Agent** 可以基于我的输入映射和状态机设计，来完善其测试用例（例如 `TC_M2_005` 攻击冷却测试）。
    4.  **初始执行**：在 M2 交付后，我将检查 GameplayProgrammer 的实现是否严格遵循我的状态机和检测规则。如果不符，我将要求修正。

**本轮输出结束**。我已定义好核心玩法机制和交互规则，等待系统总线确认后，即可推动 GameplayProgrammerAgent 进入编码阶段。
## 2026-04-28T11:13:24.195663+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，GameplayDesignerAgent 已就位。我已读取 ProducerAgent 的启动任务分析和所有项目长期记忆。我的职责是基于现有系统（玩家Cube、目标Cube、PhysX控制器、Health/Combat组件、0.3s冷却、20x20m训练场、战斗循环）和“第三人称Soul-like单机动作游戏”的新需求，撰写核心玩法循环规格文档 `/docs/CoreLoopSpec.md`。

### 1. 我理解的目标

我将产出 `/docs/CoreLoopSpec.md`，为以下核心玩法循环定义具体的机制、参数和玩家操作规则：

-   **M1 核心循环**：玩家Cube在封闭竞技场中移动，并攻击一个静态目标Cube（无冷却、无反馈）。
-   **M2 核心战斗**：实现Soul-like战斗要素：攻击冷却（0.3s）、锁定视角、攻击命中反馈（目标变色、震退）、目标生命值（3点）、目标摧毁（爆炸）。
-   **M3 多目标扩展**：场景中放置多个目标，玩家可锁定并依次摧毁，形成完整的“接近-锁定-攻击-摧毁-切换目标”战斗循环。

### 2. 当前需求如何兼容已有系统

新需求“第三人称Soul-like”与既有记忆中的系统**完全兼容**，无需任何架构层面的适配。以下是我规划中如何继承和扩展已有系统：

-   **移动系统**：继承 `PlayerControllerComponent` (WASD移动)，我在M1中假设其只处理平移，不处理视角。在M2中，我将定义“锁定视角”下的移动规则（例如：WASD基于锁定目标的相对方向移动，而非全局坐标系）。
-   **战斗系统**：完全基于已有 `CombatComponent` (攻击、冷却) 和 `HealthComponent` (生命值、摧毁)。我在 `CoreLoopSpec.md` 中将明确定义：
    -   `CombatComponent` 在M1仅用于检测攻击，不产生任何反馈。M2中，其触发 `CombatBus::OnAttackHit` 事件，由其他组件（ScriptingAgent的Lua脚本）负责处理反馈（变色、震退）。
    -   `HealthComponent` 在M2中被挂载到目标上，监听 `HealthBus::OnHealthZero` 事件，触发目标摧毁逻辑。
-   **输入系统**：将定义一组标准的Soul-like按键映射（见下文），这些映射将作为 `GameplayProgrammerAgent` 实现输入处理组件的直接输入。
-   **EBus 契约**：我的 `CoreLoopSpec.md` 将明确要求 `CombatBus` 和 `HealthBus` 暴露特定的事件和函数，这些要求将由 `SystemDesignerAgent` 在 `SystemBusContract.md` 中最终确认。
-   **道具/背包/交互**：本项目**不涉及**任何道具、背包或交互系统。核心玩法纯粹基于战斗和移动，此点完全符合 ProducerAgent 定义的“非目标”。

### 3. 交付清单：`/docs/CoreLoopSpec.md`

#### 3.1 玩家操控参数 (Player Verbs)

| 操作 | 输入映射 (默认) | 行为描述 |
| :--- | :--- | :--- |
| **移动** | WASD | 沿玩家前方/侧向方向移动，速度为 **5 m/s**。不包含任何动画或身位模型。 |
| **攻击** | 鼠标左键 | 执行一次攻击。在冷却时间内按下无效。 |
| **锁定/切换目标** | 鼠标滚轮点击 (或 Tab) | 锁定当前屏幕中央最近的目标（M2+）。再次按下切换至下一个目标。长按或再次按下可解锁。 |
| **视角控制** | 鼠标移动 | 控制摄像机旋转。在非锁定状态下，镜头围绕玩家Cube旋转（Orbit Camera）。在锁定状态下，镜头平滑旋转并始终聚焦在锁定目标上。 |

#### 3.2 移动机制细节 (Movement Mechanics)

-   **最大速度**：5 m/s。
-   **加速度/减速度**：无限，即立即达到最大速度（符合原型Cube风格，无惯性）。
-   **碰撞**：使用 `PhysX Character Controller` 的胶囊体碰撞，与墙壁和目标碰撞体交互。玩家可穿过目标。
-   **转向**：玩家Cube始终朝向移动方向（无过渡旋转）。

#### 3.3 战斗机制细节 (Combat Mechanics)

| 参数 | M1 (基础) | M2 (核心) |
| :--- | :--- | :--- |
| **攻击范围** | 2.5 m | 2.5 m (以玩家Cube为中心) |
| **攻击角度** | 360° | 120° (玩家前方的扇形) |
| **攻击冷却** | 0 s (无冷却) | 0.3 s |
| **攻击命中检测** | 射线检测 (Raycast) | 球形射线检测 (SphereCast, 半径0.3m) |
| **命中后行为** | 无 | 触发 `CombatBus::OnAttackHit` 事件，传递命中实体ID和命中点 |
| **目标生命值** | 不适用 | 3 |
| **目标摧毁条件** | 不适用 | `HealthBus::OnHealthZero` 触发 |
| **目标摧毁效果** | 隐藏 | 隐藏Mesh，生成8个随机方向飞出的小Cube |

#### 3.4 目标交互规则 (Target Interaction Rules)

-   **锁定目标 (M2+)**: 玩家按下锁定键时，进行一个以屏幕中心为起点的球体检测（半径20m），选择最近的带有 `"Target"` Tag的实体。锁定后，视角使用 `LookAt` 行为平滑旋转至面向目标。解锁条件为：按下解锁键 或 玩家与目标之间的距离超过 **25m** 或 目标被摧毁。
-   **攻击命中规则**: 攻击命中需要满足：1) 目标在攻击范围内；2) 攻击未冷却；3) 攻击扇形/球体检测接触目标碰撞体。命中后，目标变色（红色，持续0.2s）并向上弹跳0.1m（震退）。目标生命值减1。

#### 3.5 核心循环演进 (Core Loop Evolution)

-   **M1 循环**: 移动 → (接近目标) → 攻击（命中） → 目标无变化 → 重复。
-   **M2 循环**: 移动 → 锁定目标 → 攻击（冷却） → 命中（变色、震退） → 目标生命-1 → 3次攻击后目标摧毁 → 重复（锁定新目标）。
-   **M3 循环**: 与M2相同，但需要循环8个目标，考验玩家的移动和锁定效率。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

-   **依赖关系**：
    -   **GameplayProgrammerAgent (高)**: 必须实现 `PlayerControllerComponent` (WASD移动，在M1中只处理平移) 和 `CombatComponent` (攻击检测、冷却逻辑、触发 `OnAttackHit` 事件)。其C++组件的具体函数签名将决定我的设计是否可行。
    -   **SystemDesignerAgent (高)**: 必须在其 `SystemBusContract.md` 中，明确 `CombatBus::OnAttackHit` 和 `HealthBus::OnHealthZero` 的事件参数和广播方式。我的攻击反馈（变色、震退）和摧毁逻辑依赖于此。
    -   **ScriptingAgent (中)**: 在M2阶段，我需要其编写的Lua脚本 (`CombatController.lua`) 来监听 `CombatBus::OnAttackHit` 并执行目标变色、震退的逻辑。我的 `CoreLoopSpec.md` 定义了其脚本需要处理的输入。
    -   **LevelDesignerAgent (低)**: 其M1布局和M3多目标布局（坐标）会影响我攻击检测的距离和玩家移动的路径。我在此篇文档中假设目标放置点在2-8m范围内。

-   **O3DE/MCP 能力**: 本轮**不需要任何 MCP 操作**。我的输出是纯文本的 Markdown 文件，不需要访问 O3DE Editor 或任何项目文件。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): M2中 `CombatBus::OnAttackHit` 事件未能包含足够的命中信息（如命中点、命中方向）**。
    -   **验证方式**: 在 `ScriptingAgent` 的 Lua 脚本开发初期，模拟一个 `OnAttackHit` 事件，并检查其参数是否足够执行“目标变色”和“目标震退”。如果缺少命中点坐标，震退方向将无法计算。
    -   **缓解措施**: 我将在 `CoreLoopSpec.md` 中明确要求 `OnAttackHit` 事件至少携带 `EntityId`, `HitPosition` (Vector3), `HitDirection` (Vector3)。如果 `SystemDesignerAgent` 的 `SystemBusContract.md` 中没有包含这些，我会提出兼容性要求。

-   **风险2 (中): 锁定视角（M2）的实现复杂度超出了M2的时间预算**。
    -   **验证方式**: 在M1结束后，与 `GameplayProgrammerAgent` 和 `ScriptingAgent` 评估视角旋转和 `LookAt` 行为所需的开发时间。如果耗时超过2天，需要寻找简化方案。
    -   **缓解措施**: 提供一个简化方案作为备选：“在锁定状态下，将摄像机固定在一个预设的轨道位置（例如，从玩家Cube正后方看向目标），不使用平滑过渡。” 此方案大大降低了实现难度。

-   **风险3 (低): M3多目标战斗中，玩家可能因目标过多而丢失锁定目标**。
    -   **验证方式**: 在QA测试中，由测试人员执行连续多目标战斗，并反馈是否经常丢失锁定。如果丢失频繁，说明锁定灵敏度或切换逻辑存在问题。
    -   **缓解措施**: 在 `CoreLoopSpec.md` 中规定一个易用的切换机制：“锁定键按下后，切换至下一个最近的目标。滚轮滚动可以按顺序切换目标。” 并提供“长按锁定键解锁”的备选方案。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/docs/CoreLoopSpec.md` 的最终版本（包含上述所有参数）。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 和 **SystemDesignerAgent** 确认其设计与我一致。特别是等待 `SystemBusContract.md` 中关于 `CombatBus::OnAttackHit` 的合约细节。
    3.  **启动下游**: 将我的 `CoreLoopSpec.md` 提供给 **SystemDesignerAgent**，作为其定义 `SystemBusContract.md` 的输入。同时提供给 **ScriptingAgent**，作为其编写 Lua 脚本的输入。

**本轮输出结束**。我已定义了 Soul-like 核心玩法的所有参数和机制。等待上游 Agent 确认后，我的规范即可交付下游执行。
