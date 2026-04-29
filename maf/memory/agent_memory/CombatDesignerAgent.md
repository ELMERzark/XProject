## 2026-04-28T13:58:35.913784+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，CombatDesignerAgent 收到。作为 Combat Designer，我将基于 ProducerAgent 的初始拆解、GameDirectorAgent 的核心玩法定义，以及既有项目记忆，设计 M1 原型的战斗手感与数值。

---

## CombatDesignerAgent 交付物

### 1. 我理解的目标

我的核心任务是定义 M1 原型 `strike_feedback` 模块的战斗手感与反馈数值，确保 `Player_Cube` 攻击 `Target_Stake` 时有清晰的“Soul-like” 感（沉重、有节奏、反馈明确）。这包括：

-   **攻击手感数值**：（攻击冷却时间、硬直时间、攻击范围/尺寸）。
-   **命中反馈数值**：（目标变色持续时间、玩家缩放动画曲线）。
-   **基础数值**：（攻击伤害、目标生命值——明确 M1 目标为不灭练习桩，所有攻击都视为命中）。

我不会设计任何技能树、连招、弹反或 AI 行为。这些由后续的 `combat_skills` (M2) 和 `enemy_ai` (M3) 模块负责。

### 2. 当前需求如何兼容已有系统

本设计完全兼容既有项目记忆和 GameDirector 的 `CoreLoopSpec.md`。

-   **EBus 契约兼容性：** 我将严格遵循 `SystemDesignerAgent` 即将输出的 `SystemBusContract.m`d（简化版 `CombatBus`）。我的文档将定义 `CombatBus::Attack` 触发的条件，以及 `CombatBus::OnAttackHit` 事件触发后对应的视觉反馈延迟。
-   **组件设计兼容性：** 我的设计将直接映射到 `GameplayProgrammerAgent` 即将创建的 `AttackComponent`。该组件将包含一个简单的 `BoxOverlap` 检测逻辑，用于模拟攻击范围。我定义的攻击范围将作为该 Overlap 的配置参数。
-   **Prefab 与材质兼容性：** 我的反馈设计（目标变色、玩家缩放）将使用既有的 `StandardPBR` 材质（通过修改 `BaseColor` 属性）和 `TransformBus`（用于缩放动画），不需要引入任何新的材质或组件类型。
-   **与 `stats_balance` 模块的交互：** 我将与 `BalanceAgent` 协作，确保 M1 的攻击伤害、冷却时间、硬直时长等数值被准确记录到 `stats_balance` 模块的配置文档中，供后续 M2/M3 扩展。
-   **命名规则：** 所有非默认 Prefab 引用（如果需要在代码中硬编码实体ID）将遵循 `AutoTestAgent` 要求的命名约定。

### 3. 我要交付的具体清单

我的交付物是一份战斗手感与数值设计文档，以及一份给 `GameplayProgrammerAgent` 的数值配置指南。

| 交付物 | 路径 | 内容 |
| :--- | :--- | :--- |
| **硬直与冷却数值** | `/design/combat/m1_combat_tuning.md` | 定义攻击前摇、攻击硬直、攻击后摇、冷却时间的具体数值。这些直接影响 O3DE 中 `AttackComponent` 的时间驱动逻辑。 |
| **攻击命中判定参数** | `/design/combat/m1_combat_tuning.md` | 定义 `BoxOverlap` 的尺寸、距离和层级检测关系。 |
| **视觉反馈参数** | `/design/combat/m1_combat_tuning.md` | 定义玩家 Cube 的缩放动画曲线和目标材质的颜色变化方案。 |

#### 交付物细节：`/design/combat/m1_combat_tuning.md`

```markdown
# M1 Prototype: Combat Tuning Specification

## 1. 攻击手感数值 (Attack Feeling)

| 参数 | 数值 | 说明 | 实现指引 (给 GameplayProgrammerAgent) |
| :--- | :--- | :--- | :--- |
| **攻击冷却 (Cooldown)** | 0.5 秒 | 两次攻击之间的最小间隔。玩家在冷却期内按左键无效。 | 在 `AttackComponent` 中维护一个 `m_attackCooldownTimer` (AZStd::chrono::milliseconds)，攻击触发时重置为 500ms，每帧 `OnTick` 递减。 |
| **攻击硬直 (Busy Time)** | 0.3 秒 | 攻击开始后，玩家无法移动的时间。模拟武器挥动的沉重感。 | 在 `PlayerControllerComponent` 中添加一个 `m_isBusy` 标志位。攻击开始时设为 `true`，并通过 `TickBus` 在 300ms 后设为 `false`。`OnTick` 中检查此标志以决定是否处理 WASD 输入。 |
| **攻击前摇 (Wind-Up)** | 0.05 秒 | 从按下鼠标到实际进行命中判定的延迟。模拟角色抬手。 | 在 `AttackComponent` 中，当收到 `CombatBus::Attack` 时，启动一个 `m_windUpTimer` (50ms)。计时结束后，才执行 `BoxOverlap` 检测。 |
| **攻击后摇 (Recovery)** | 0.1 秒 | 硬直结束后，到攻击冷却结束的时间。模拟角色收招。 | 硬直结束后，剩余的 0.2s (0.5 - 0.3 = 0.2) 为后摇。此期间角色可移动。 |

## 2. 攻击命中判定参数 (Hit Detection)

| 参数 | 数值 | 说明 | 实现指引 |
| :--- | :--- | :--- | :--- |
| **检测形状** | Box | 使用 `PhysX::BoxOverlap` 而非射线检测，以实现区域攻击感。 | 使用 `AzPhysics::OverlapRequestBus` 请求一个 BoxOverlap。 |
| **检测尺寸 (Half-Extents)** | (1.0m, 0.5m, 0.5m) | 盒子半长轴为 1m (向前)，半高为 0.5m，半宽为 0.5m。 | 此半长轴值作为 `AZ::Vector3 m_overlapExtents` 存储在 `AttackComponent` 的配置中。 |
| **检测偏移 (Offset)** | (0.0m, 0.5m, 2.0m) | 检测盒子的中心位于玩家角色中心前方 2m，高度提升 0.5m。 | 假设玩家 Cube 中心位于地面 (Y=0.5m)，偏移量将盒子中心置于 (0, 1.0m, 2.0m)。 |
| **碰撞层级 (Collision Layer)** | `Target` | 只检测 Layer 为 `Target` 的碰撞体，避免与地面或墙壁碰撞。 | 创建自定义碰撞层级 `Target`，并将 `Target_Stake` 的 Collider 设置为该层。`BoxOverlap` 请求中指定过滤层级。 |

## 3. 视觉反馈参数 (Visual Feedback)

**A. 玩家角色攻击动画 (缩放模拟):**
-   **触发时机**: `CombatBus::Attack` 事件发生时。
-   **动画曲线**: 采用 Ease-Out 曲线，时长为 0.15 秒。
    -   `t=0.0s`: Scale = (1.0, 1.0, 1.0)
    -   `t=0.05s`: Scale = (1.0, 0.8, 1.0)  (沿 Y 轴压缩)
    -   `t=0.15s`: Scale = (1.0, 1.0, 1.0)  (恢复)
-   **实现方式**: 在 `AttackComponent` 的 `OnTick` 中使用线性插值或简单的 `AZ::SimpleLerp` 更新 `TransformBus::SetLocalScale`。

**B. 目标受击反馈 (颜色闪烁):**
-   **触发时机**: `CombatBus::OnAttackHit` 事件发生时。
-   **颜色方案**: 从默认灰色 (`#808080`) 变为受击红色 (`#FF0000`)，持续 0.2 秒，然后恢复。
-   **实现方式**: 在 `AttackComponent` 或一个独立的反馈组件中，当收到 `OnAttackHit` 时，调用 `MaterialBus::SetPropertyValue("baseColor.color", Vector4(1,0,0,1))`。启动一个 200ms 的计时器，结束后恢复为 `Vector4(0.5,0.5,0.5,1)`。

## 4. 基础数值 (Stats - M1 版本)

| 参数 | 数值 | 说明 |
| :--- | :--- | :--- |
| **攻击伤害 (Attack Damage)** | 1 (无意义) | M1 中 `Target_Stake` 无生命值，所有攻击都视为命中。此值仅为占位。 |
| **目标生命值 (Target HP)** | N/A (Immortal) | `Target_Stake` 在 M1 中为不灭练习桩，永远不会消失。 |


```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **高 (阻塞)** | **必须**等待其输出 `SystemBusContract.md` 中 `CombatBus::Attack` 和 `CombatBus::OnAttackHit` 的最终函数签名。我的设计参数需要被映射到这些函数签名中（例如 `Attack(EntityId sourceEntityId)`）。 |
| **BalanceAgent** | **高 (阻塞)** | 需要其确认我的基础数值（伤害、冷却、硬直）并写入 `stats_balance` 模块的配置文档。我的攻击范围等参数也需要其从游戏平衡角度确认。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 需要其将我定义的 `BoxOverlap` 参数、冷却计时器、缩放动画曲线和材质颜色变化逻辑实现为 `AttackComponent` 和 `PlayerControllerComponent` 中的代码。 |
| **TechnicalDirectorAgent** | **中** | 需要其确认我的 `< 100ms` 反馈延迟指标在 O3DE 的 Profile 构建中是可行的，尤其是在使用 `PhysX BoxOverlap` 请求时。 |
| **GameDirectorAgent** | **低** | 我的设计已基于其 `CoreLoopSpec.md` 完成，但其可能对具体手感数值（如硬直 0.3s 是否过久）有进一步意见。需要保持沟通。 |

**O3DE/MCP 能力**:
-   **本轮不需要 MCP 操作**。我的所有交付物是纯文档。
-   **未来可能需要的 MCP 操作**：当 `SystemBusContract.md` 和 `GameplayProgrammerAgent` 的代码就绪后，`EditorToolsAgent` 需要在 Editor 中创建 `Target` 碰撞层级，并将 `Target_Stake` 的 Collider 设置为该层。此操作将需要 Editor MCP 权限。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `BoxOverlap` 检测可能因玩家站位不佳而无法命中，导致玩家困惑**。
    -   **验证方式**: 在 M1.2 交付后，由 QAAgent 执行一个测试用例：玩家站在目标前方 1m、2m、3m 处分别攻击，记录命中/未命中次数。如果 2m 处（即盒子中心位置）的命中率低于 90%，则需要增大 `m_overlapExtents` 的 Z 轴（宽度）或 Y 轴（高度）。
    -   **缓解措施**: 在 `AttackComponent` 中，将 `m_overlapExtents` 和 `m_overlapOffset` 暴露为编辑器可编辑属性，以便在没有代码重新编译的情况下快速迭代。

-   **风险2 (中): 0.3s 的攻击硬直在玩家快速连续攻击时显得过于迟钝**。
    -   **验证方式**: 由 QAAgent 进行主观玩家体验测试（两名内部人员）。让玩家快速连按鼠标左键，记录其主观感受“角色卡顿感”。如果能明显感觉角色“不听使唤”超过 2 次，则认为硬直过长。
    -   **缓解措施**: 在 `m1_combat_tuning.md` 中将硬直时间标记为 `[TUNING_TARGET: 0.3s]`，并注明可调范围 (0.2s - 0.4s)。在 GameDirector 批准的前提下，M2 中可减少到 0.2s。

-   **风险3 (低): 攻击前摇（0.05s）可能导致玩家感觉攻击“不跟手”**。
    -   **验证方式**: 通过 Profiler 对比。在 `PlayerControllerComponent` 的 `OnTick` 中，测量从 `InputEvent`（鼠标按下）到 `BoxOverlap` 被执行的时间。如果此时间差超过 100ms（包括前摇+引擎帧开销），则必须将前摇缩短至 0.02s 或移除（实现为立即执行 Overlap）。
    -   **缓解措施**: 在 `AttackComponent` 中添加一个 `m_enableWindUp` 的 `bool` 配置开关。如果发现延迟过高，开发时可直接将其设为 `false`。

-   **下一步执行建议**:
    1.  **立即行动**: 我将输出 `/design/combat/m1_combat_tuning.md` （如上）。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 输出 `SystemBusContract.md` 和 **BalanceAgent** 的确认。
    3.  **通知下游**: 将我的设计通知给 **GameplayProgrammerAgent** 和 **EditorToolsAgent**，让他们可以开始准备实现和配置。
    4.  **初始执行**: 在 M1.2 编码完成后，由我或 QA 在 Editor 中快速验证一次命中反馈的视觉效果（目标变色是否生效、缩放动画是否流畅）。

### 6. 是否需要 MCP 操作 Editor 或 IDE

**本轮不需要**。所有交付物为设计文档。

---

**CombatDesignerAgent 本轮输出结束。** 我已经定义好了 M1 原型所需的全部战斗手感数值与命中判定参数。等待 `SystemBusContract.md` 确认后，`GameplayProgrammerAgent` 即可基于我的数值规格开始实现代码。
## 2026-04-28T14:34:34.216316+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，CombatDesignerAgent 已就位。我正在解析当前上下文，并与 XXProject 长期记忆对齐。

### 1. 我理解的目标

作为 **CombatDesignerAgent**，我理解本轮的目标是：配合 **M1 原型（The Endless Arena）** 的启动，锁定并输出与 **M1 阶段** 直接相关的战斗设计规格。虽然我的核心模块 `combat_skills` 和 `weapons` 属于 M2 阶段，但我必须:
1.  **为 M1 的 `core_loop` 和 `stats_balance` 模块提供战斗设计的理论依据和约束**。M1 的攻击、闪避、耐力系统虽然是基础实现，但其设计必须符合我长期规划的战斗骨架。
2.  **为后续 M2+ 阶段埋下可扩展的设计钩子**，确保 M1 实现的系统（如 `CombatBus`）能够被未来的技能和武器系统无痛继承。

**关键输出点**：
- 确认 M1 的“攻击”作为所有战斗交互的**基底行为**。
- 确认 M1 的“闪避”作为**通用生存动作**，其设计参数需兼容未来的无敌帧或格挡机制。
- 定义 M1 `Target_Stake` 的“被击中反应”作为**最简单的受击反馈模板**。

### 2. 当前需求如何兼容已有系统

当前 M1 需求与我作为 CombatDesignerAgent 的长期蓝图**高度兼容，无冲突**。

| 现有系统 / EBus 契约 | 兼容性分析 | 我的适配方案 |
| :--- | :--- | :--- |
| **`core_loop` 模块 (M1)** | **完全兼容**。我设计的“攻击”是核心循环的触发点。 | 我将明确**攻击的“硬直”窗口**（攻击后摇），这是 M1 中耐力断点的核心反馈。 |
| **`stats_balance` 模块 (M1)** | **完全兼容**。我的需求（攻击消耗耐力、冷却时间）与 BalanceAgent 的数值完全对齐。 | 我将定义**闪避（Dodge）的状态机**：`Dodge_Start -> Dodge_Active -> Dodge_End`。闪避消耗耐力，且在 `Dodge_Active` 期间无敌（M1 仅定义状态机，无敌效果在 M3 开启）。 |
| **`CombatBus` 契约 (M1)** | **完全兼容**。我需要的 `OnAttackHit`、`OnAttackStart` 事件已经定义。 | 我需要补充一个 **`OnDodge`** 事件在 `CombatBus` 中（或通过 `PlayerControllerBus`），用于通知其他系统（如 VFX/音效）玩家闪避了。 |
| **`level_world` 模块 (M1)** | **兼容**。20x20m 竞技场适合我的基础战斗测试。 | 无额外要求。 |
| **`feedback_audio_vfx` (M2)** | **前瞻兼容**。M1 的“目标变色”是基础反馈。我的设计将定义 M2 中“命中停顿”（HitStop）和“屏幕震动”的需求。 | 在文档中标记 `HitStop` 为未来反馈的一部分。 |
| **`NarrativeDesignerAgent` 的世界观** | **兼容**。“无尽演算场”设定完美解释了为什么玩家在攻击一个不还手的木桩。 | 无冲突。 |

### 3. 我要交付的具体清单

**交付物路径**: `/doc/design/CombatSpec_M1.md`

**交付物内容概要**:

```markdown
# Combat Design Specification - M1 (The Endless Arena)

## 1. 战斗基底 - 攻击 (Attack)

### 1.1 行为定义
- **激活**: 鼠标左键按下。
- **执行条件**:
  - 角色不在 `Attack_Cooldown` 状态。
  - 当前耐力 >= 攻击消耗 (20)。
- **状态机**:
  - `Idle` -> `Attack_Windup` (前摇, 0.1s, 不可打断)
  - `Attack_Windup` -> `Attack_Active` (伤害判定窗口, 0.1s, 触发 Overlap)
  - `Attack_Active` -> `Attack_Cooldown` (后摇/冷却, 0.5s, 不可移动/不可攻击)
  - `Attack_Cooldown` -> `Idle`
- **伤害**: 对 `Target_Stake` 造成 25 点伤害 (Target 原生命值 100，4 次攻击击杀)。
- **视觉反馈 (M1)**: 目标从 `灰色` 变为 `红色` (持续 0.2s 后恢复)。
- **性能要求**:
  - 从鼠标按下到 `OnAttackHit` 事件广播的延迟 < 50ms。

### 1.2 与 `CombatBus` 的集成
- `AttackComponent` 在 `Attack_Active` 阶段通过 `CombatBus::OnAttackHit` 广播命中事件。
- `AttackComponent` 在进入 `Attack_Windup` 时广播 `CombatBus::OnAttackStart`。

## 2. 战斗基底 - 闪避 (Dodge)

### 2.1 行为定义
- **激活**: 空格键 或 Shift 键。
- **执行条件**:
  - 当前耐力 >= 闪避消耗 (20)。
  - 角色不在 `Dodge_Active` 状态。
- **状态机**:
  - `Idle` -> `Dodge_Start` (启动, 0.05s, 消耗耐力)
  - `Dodge_Start` -> `Dodge_Active` (翻滚/位移, 0.3s)
  - `Dodge_Active` -> `Dodge_End` (结束, 0.1s)
  - `Dodge_End` -> `Idle`
- **移动**: 在 `Dodge_Active` 期间，沿玩家输入方向快速位移 3 米。
- **无敌帧 (M1 声明)**: M1 阶段，`Dodge_Active` 期间 **不实现** 无敌。此功能标识为 `(Future: M3)`。
- **与攻击的互斥**: 执行闪避时，如果正在攻击，则打断攻击进入 `Dodge_Start`。执行攻击时，如果正在闪避，等待 `Dodge_End` 后进入 `Attack_Windup`。

### 2.2 与 `CombatBus` 的集成
- **新增事件**: `CombatBus::OnDodgeStart` (const AZ::Vector3& dodgeDirection, float dodgeDistance)。
- **新增事件**: `CombatBus::OnDodgeEnd` ()。

## 3. 战斗受体 - Target_Stake (作为受击反馈模板)

### 3.1 属性
- 生命值: 100。
- 不可移动，不可攻击。

### 3.2 受击反应
- **命中**: 接收 `CombatBus::OnAttackHit` 事件。
- **效果**:
  1.  生命值减少 25。
  2.  材质属性 `BaseColor` 瞬间变为 `红色`。
  3.  设置 0.2s 的计时器，计时结束后恢复为 `灰色`。
- **死亡**: 生命值 <= 0 时，触发 `CombatBus::OnTargetKilled`。目标变为不可交互（未来可能播放消失动画）。

## 4. 对 M1 Agent 的约束 (必须遵守)

- **`GameplayProgrammerAgent`**:
  - 必须在 `PlayerControllerComponent` 中实现闪避状态机。
  - 闪避的优先级必须高于攻击。
  - 必须在 `CombatBus` 中添加 `OnDodgeStart` 和 `OnDodgeEnd` 事件。
- **`VFXAgent` / `AudioAgent` (M1.2)**: 闪避播放音效 (例如快速的风声)。
- **`BalanceAgent`**: 闪避耐力消耗暂定 20，与攻击一致，以避免玩家混淆。

## 5. 未来战斗扩展钩子 (非 M1 需求)

- **武器系统 (M2)**: 攻击范围（Overlap 检测盒子 `1m x 0.5m x 1m`）在 M2 将被替换为武器专属的碰撞体。
- **技能系统 (M2)**: `Attack_Active` 阶段将被扩展为读取武器技能的伤害并应用效果。
- **敌人 AI (M3)**: Target_Stake 将被替换为具有相同受击反馈接口（`OnAttackHit`）的敌人实体。
- **HitStop (命中停顿) (M2)**: `CombatBus::OnAttackHit` 事件处理完后，需要一个 `combo_hitstop_ms` 的全局停顿时间。

```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心依赖**。我的设计（攻击状态机、闪避状态机、`CombatBus` 事件）需要由其实现为 `AttackComponent` 和 `PlayerControllerComponent` 的 C++ 代码。没有这个，M1 无法运行。 |
| **BalanceAgent** | **中** | 需要其确认我的耐力消耗（20）和闪避持续时间（0.3s）在其平衡模型内是健康的。 |
| **SystemDesignerAgent** | **中** | 需要其确认我新增的 `OnDodgeStart` / `OnDodgeEnd` 事件符合其 `SystemBusContract.md` 的规范。 |
| **PerformanceAgent** | **低** | 我的性能要求（攻击反馈延迟 < 50ms）直接作为其 `perf_budget_config.yaml` 的输入。 |
| **AutomationTestAgent** | **低** | 我的状态机定义可以作为其编写自动化测试用例（如“攻击后不能连续攻击”、“消耗耐力成功”）的蓝图。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物是纯文本设计文档。所有代码创建和 Editor 操作将由其他在 M1.1 中负责的 Agent 执行。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 闪避打断攻击的逻辑可能引入计时bug或状态机冲突**。
    -   **验证方式**: 在 M1.1 完成后，由 **AutomationTestAgent** 编写测试用例：1）攻击中按下闪避→检查是否立即进入闪避。2）闪避结束自动攻击→检查是否攻击正确触发。3）同时输入攻击和闪避→检查闪避优先级。
    -   **缓解措施**: 在 `CombatSpec_M1.md` 中明确要求 `GameplayProgrammerAgent` 使用**有限状态机（FSM）** 实现角色状态，且**闪避状态的优先级必须高于攻击状态**。

-   **风险2 (中): 闪避状态期间，玩家输入方向与视角方向不一致，导致位移方向不符合魂like直觉**。
    -   **验证方式**: 手动测试时，按住 `W` (向前) 然后向左旋转视角并按下闪避，观察角色是沿世界坐标向前翻滚，还是沿视角方向（相机朝向）向前翻滚。
    -   **缓解措施**: 在 `CombatSpec_M1.md` 中明确：**闪避方向基于角色面对方向（模型朝向），而非相机朝向**。这是魂like的标准做法。将此决策告知 `GameplayProgrammerAgent`。

-   **风险3 (低): `Target_Stake` 的受击变色计时器（0.2s）可能因帧率抖动而不精确**。
    -   **验证方式**: 在 CI 中运行 `AutomationTestAgent` 的“攻击命中检测”测试时，同时记录目标材质恢复到灰色所需的时间。
    -   **缓解措施**: 明确要求 `GameplayProgrammerAgent` 使用 **`AZStd::chrono`** 系统计时器，而不是帧率计数器。这与 `AutomationTestAgent` 的“允许 ±50ms 误差”策略一致。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/design/CombatSpec_M1.md` 到版本控制。
    2.  **等待输入**: **不等待**。我提供的设计已足够详细，供 `GameplayProgrammerAgent` 直接开始编码。
    3.  **启动下游**: 通知 **GameplayProgrammerAgent**：我已完成 M1 的战斗设计规格，特别是闪避状态机和新增的 EBus 事件。请其开始编码实现。通知 **BalanceAgent** 我已定义闪避耐力消耗，等待其最终确认。
    4.  **初始执行**: 在 M1.1 代码提交后，我将检查代码实现是否符合我的 FSM 设计，特别是闪避打断攻击的逻辑。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本设计文档。

---

**CombatDesignerAgent 本轮输出结束。** 我已产出了 M1 版本的战斗设计规格，明确定义了攻击和闪避的基底状态机，以及它们与 `CombatBus` 的集成。所有内容与既有系统兼容，无阻塞问题。等待 `GameplayProgrammerAgent` 开始编码。
## 2026-04-28T16:09:49.762497+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，CombatDesignerAgent 已就位。

根据 ProducerAgent 的 Milestone 1.5 规划、GameDirectorAgent 的体验目标，以及项目长期记忆，我将聚焦于 M1.5 阶段的战斗系统设计，特别是与 `core_loop` 模块紧密耦合的部分，并为未来的 `combat_skills` 和 `weapons` 模块铺设基础。

### 1. 我理解的目标

**核心目标**: 为 M1.5 原型设计并定义一套最小可行的、符合 Soulslike 体验的战斗系统。这套系统将完全基于 `CombatBus` 和 `GameDirectorAgent` 定义的 `GameExperienceGoal.md`，实现一个有节奏感、基于耐力管理的攻击和闪避循环。

**具体设计方向**:
- **攻击**: 定义一个基础轻击 (Light Attack)，作为 M1.5 原型中唯一的攻击方式。
- **闪避**: 与 `GameplayDesignerAgent` 协作，定义闪避的响应窗口和无敌帧数据，确保其手感符合预期。
- **命中反馈**: 定义命中时的核心数据（伤害、硬直时间），以确保 `feedback_audio_vfx` 模块有明确的设计输入。
- **平衡性基调（初版）**: 提供初步的耐力消耗、攻击伤害、冷却时间等数值建议，作为 `BalanceAgent` 的起点。
- **兼容性**: 确保所有战斗设计都与 `CombatBus`、`PlayerControllerComponent`、`SoulsCombatBus` (由 `SystemDesignerAgent` 定义) 兼容。

### 2. 当前需求如何兼容已有系统

我的设计将完全在既有系统的框架内工作，不会引入任何新的、与现有系统冲突的契约。以下是详细的兼容性分析：

#### 2.1 与 `CombatBus` 和 `SoulsCombatBus` 的兼容

- **复用现有事件**: 攻击命中检测将继续使用 `CombatBus::OnAttackHit`。攻击冷却将使用 `CombatBus::OnAttackCooldownElapsed`。
- **扩展 (通过 `SoulsCombatBus`)**: 我的设计将完全依赖于 `SoulsCombatBus` (由 `SystemDesignerAgent` 定义) 新增的事件，不会直接修改 `CombatBus` 的核心行为。我的设计输入包括：
    - 定义 `DodgeRequest` 事件触发的条件（只能在非攻击/非闪避状态且耐力充足时）。
    - 定义 `OnAttackHit` 事件的负载数据：除了碰撞信息外，还应包含 `float damage`, `float hitStunDuration`。
- **数据契约**: 我会指导 `SystemDesignerAgent` 在 `SoulsPlayerData` 中包含以下战斗相关字段：
    - `float lightAttackDamage`: 基础轻击伤害 (例如: 20)。
    - `float lightAttackStaminaCost`: 轻击耐力消耗 (例如: 15)。
    - `float lightAttackWindupTime`: 前摇时间 (例如: 0.3秒)。
    - `float lightAttackCooldown`: 后摇/冷却时间 (例如: 0.5秒)。
    - `float dodgeStaminaCost`: 闪避耐力消耗 (例如: 25)。
    - `float dodgeInvincibilityDuration`: 无敌帧时长 (例如: 0.3秒)。

#### 2.2 与 `inventory_items` 和 `weapons` 模块的兼容

- **当前无冲突**: M1.5 阶段，`inventory_items` (M3) 和 `weapons` (M2) 模块均未启动。我的设计是独立于武器和道具系统的。
- **未来扩展性**: 我的轻击设计将采用“硬编码”方式，但预留一个简单的 `AttackDefinition` 数据结构。当 M2 的 `weapons` 模块启动时，`BalanceAgent` 可以通过为不同武器分配不同的 `lightAttackDamage` 和 `lightAttackStaminaCost` 数值，来实现武器差异化。这确保了未来扩展的兼容性。

#### 2.3 与 `feedback_audio_vfx` 模块的兼容

- **明确的接口**: 我的设计稿将明确说明命中反馈的触发时机和期望的视觉效果：
    - **事件**: `CombatBus::OnAttackHit` 触发。
    - **期望效果**: 目标材质变为白色，持续 `0.2` 秒，然后恢复原色。
    - **附加效果 (可选)**: 目标沿攻击方向产生一个微小的位移 (0.1米)。
- **性能约束**: 遵循 `GameDirectorAgent` 的要求，反馈必须极端简单，不引入粒子系统。材质颜色变化是首选方案。

#### 2.4 与 `enemy_ai` 模块的兼容

- **当前无冲突**: M1.5 阶段无敌人 AI。目标 `Target_Stake` 是一个静态实体，不会响应、移动或反击。
- **未来扩展性**: 我的攻击和闪避设计规范中，将明确记录 `攻击前摇窗口`、`攻击后摇窗口` 和 `闪避无敌帧窗口` 的持续时间。这些数据是未来 `AIProgrammerAgent` 设计敌人攻击逻辑的关键输入。例如，AI 可以设定在玩家攻击后摇窗口内进行攻击反击（弹反）。

### 3. 我要交付的具体清单

**交付物 1: `/doc/combat/CombatSpec_M1.5.md`**

**文件名**: `CombatSpec_M1.5.md`
**路径**: `doc/combat/CombatSpec_M1.5.md`

```markdown
# M1.5 战斗设计规格 (Combat Design Spec)

**生效范围**: 本文件定义了 M1.5 原型阶段所有战斗相关系统的详细设计，包括攻击、闪避、命中反馈和初版数值。所有 C++ 代码、场景和反馈系统必须基于此设计。

## 1. 核心战斗动词

### 1.1 攻击 (Light Attack)
- **输入**: 玩家按下 `RB/R1` 或 `Ctrl` (键盘)。
- **触发条件**: 
    - 玩家当前不处于 `isAttacking` 状态。
    - 玩家当前不处于 `isDodging` 状态。
    - 当前耐力 >= `lightAttackStaminaCost` (15)。
    - 冷却时间 `lightAttackCooldown` (0.5秒) 已结束。
- **流程**:
    1.  **耐力消耗**: 立即消耗 `15` 点耐力。如果耐力不足，攻击不执行，并触发 `OnStaminaExhausted` 反馈。
    2.  **前摇阶段 (Windup)**: 持续 `0.3` 秒。玩家可以在此期间取消攻击 (通过按下闪避键)。
    3.  **命中判定**: 在前摇结束时，进行一次 `Overlap` 检测，检查 `Player_Cube` 的前方 `0.5` 米范围内是否有 `Target_Stake` 的碰撞体。如果有，触发 `CombatBus::OnAttackHit`，负载为 `Damage=20, HitStunDuration=0.2s`。
    4.  **后摇阶段 (Cooldown)**: 持续 `0.5` 秒。期间玩家无法执行新的攻击，但可以执行闪避。
    5.  **结束**: `isAttacking` 状态变为 false。重置攻击冷却计时器。

**数据表**:

| 属性 | 值 | 说明 |
| :--- | :--- | :--- |
| `lightAttackDamage` | 20 | 基础伤害。目标生命值减少。 |
| `lightAttackStaminaCost` | 15 | 每次攻击消耗的耐力。 |
| `lightAttackWindupTime` | 0.3秒 | 从按下按钮到命中判定的时间。 |
| `lightAttackCooldown` | 0.5秒 | 从命中判定后到可执行下一次攻击的时间。 |

### 1.2 闪避 (Dodge)
- **输入**: 玩家按下 `Circle/B` 或 `Space` (键盘)。
- **触发条件**:
    - 玩家当前不处于 `isDodging` 状态。
    - 当前耐力 >= `dodgeStaminaCost` (25)。
- **流程**:
    1.  **耐力消耗**: 立即消耗 `25` 点耐力。如果耐力不足，闪避不执行，并触发 `OnStaminaExhausted` 反馈。
    2.  **激活无敌帧**: 玩家获得 `0.35` 秒的无敌帧。在此期间，玩家与任何物理对象（包括木桩）的碰撞被禁用。 
        - *设计说明*: 无敌帧比攻击前摇稍长，鼓励玩家通过闪避来规避攻击，而不是硬碰硬。
    3.  **位移**: 玩家沿当前输入方向 (WASD/左摇杆) 快速位移 `2` 米。如果没有方向输入，向后翻滚。
    4.  **退出无敌帧**: 无敌帧结束后，玩家恢复碰撞。
    5.  **闪避后冷却**: 闪避结束后，有 `0.2` 秒的微小后摇，期间玩家无法执行闪避（防止无限翻滚）。
    6.  **闪避取消**: 闪避可以取消攻击的前摇阶段 (`isAttacking` 为真但前摇未结束)。

**数据表**:

| 属性 | 值 | 说明 |
| :--- | :--- | :--- |
| `dodgeStaminaCost` | 25 | 每次闪避消耗的耐力。 |
| `dodgeInvincibilityDuration` | 0.35秒 | 无敌帧的时长。 |
| `dodgeDistance` | 2米 | 翻滚位移距离。 |
| `dodgePostRecovery` | 0.2秒 | 闪避后的必须冷却时间。 |

### 1.3 耐力恢复
- **规则**: 玩家在不执行任何消耗耐力的动作（攻击、闪避）时，耐力以 `20 点/秒` 的速率恢复。
- **惩罚**: 当耐力归零时，玩家的移动速度降低 30%，且无法执行任何消耗耐力的动作。耐力回复速率降低 50% (`10 点/秒`)，直至耐力恢复到 20% 以上。

| 属性 | 值 | 说明 |
| :--- | :--- | :--- |
| `staminaRegenRate` | 20 点/秒 | 正常耐力恢复速度。 |
| `staminaExhaustedMoveSpeed` | 0.7x | 耐力耗尽时的移动速度惩罚系数。 |
| `staminaExhaustedRegenRate` | 10 点/秒 | 耐力耗尽后的恢复速度。 |
| `staminaRecoveryThreshold` | 20% | 耐力恢复到此百分比时，惩罚消除。 |

## 2. 命中反馈与视觉数据
- **命中事件**: 命中事件通过 `CombatBus::OnAttackHit` 广播。
- **负载数据**: `OnAttackHitEvent` 应包含：
    - `AZ::EntityId targetId`: 被击中实体。
    - `float damage`: 伤害值。
    - `float hitStunDuration`: 硬直时间 (对于 M1.5 目标无实际行为，但为未来预留)。
    - `AZ::Vector3 hitDirection`: 攻击方向。
- **目标响应**: 
    - 目标材质变为 `白色`，持续 `hitStunDuration` 时间，然后恢复。
    - 目标沿 `hitDirection` 方向位移 `0.1` 米（模拟受击击退）。
```

**交付物 2: `/doc/combat/CombatTuningTargets_M1.5.md`**

**文件名**: `CombatTuningTargets_M1.5.md`
**路径**: `doc/combat/CombatTuningTargets_M1.5.md`

```markdown
# M1.5 战斗调优目标 (Combat Tuning Targets)

**生效范围**: 本文件为 `BalanceAgent` 和 `QAAgent` 提供了 M1.5 原型阶段战斗调优的具体目标和验收标准。所有数值都不是最终值，但必须达到或接近这些目标。

## 1. 核心战斗循环的调优目标
- **击败木桩所需攻击次数**: 3 次。 (假设木桩生命值为 60)
- **一次完整攻击+闪避循环的耐力消耗**: 攻击 15 + 闪避 25 = 40 点耐力 (占满耐力条 100 点的 40%)。
- **耐力耗尽时间**: 连续攻击 4 次 (60/100 耐力) 后耐力耗尽。连续闪避 2 次 (50/100 耐力) 后耐力耗尽。
- **攻击与闪避的节奏感**: 
    - 攻击前摇 (0.3s) + 命中后摇 (0.5s) = 0.8秒的攻击间隔。
    - 闪避无敌帧 (0.35s) + 后摇 (0.2s) = 0.55秒的闪避间隔。
- **目标被摧毁时的反馈**: 目标变为透明，持续 2 秒后消失。不继承原有逻辑（M1 目标不会重生）。

## 2. 手感调优目标 (针对 QA)
- **攻击手感**: 攻击前摇 (0.3s) 应该让玩家感觉到“蓄力”，而不是“卡顿”。命中反馈延迟 (从命中判定到材质变色) 应 < 50ms。
- **闪避手感**: 闪避无敌帧 (0.35s) 应该足够长，让玩家感觉可以“穿过”攻击，但又不能长到让玩家可以无脑翻滚。位移距离 (2m) 应该能轻松穿过一个 1m 宽的 Cube。
- **耐力管理**: 耐力耗尽时的惩罚 (减速 30%，无法攻击/闪避) 必须清晰可见。玩家应能在 3-5 秒内感知到耐力恢复的缓慢。

## 3. 性能调优目标
- **单次命中判定的 CPU 耗时**: < 0.5ms。
- **材质颜色变化耗时**: < 0.1ms。
- **物理 Overlap 检测耗时**: < 0.5ms。

## 4. 调优路径
1.  **硬上限**: 攻击前摇不能低于 0.15s (否则会感觉像“瞬移”攻击)。闪避无敌帧不能高于 0.5s (否则会让游戏变得太简单)。
2.  **起始值**: 采用本文件中的数值。
3.  **QA 反馈循环**: QA 根据手感提供反馈，`BalanceAgent` 根据反馈调整数值。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayDesignerAgent** | **高 (阻塞)** | 我的攻击和闪避设计依赖于其 `SoulsCharacterController` 的输入处理和状态管理逻辑。他必须定义“如何取消攻击”、“如何触发闪避”等更高层级的逻辑。 |
| **SystemDesignerAgent** | **高 (阻塞)** | 我的设计完全依赖于其 `SoulsCombatBus` 的 EBus 契约和数据定义。他必须实现我的 `CombatSpec_M1.5.md` 中定义的事件和数据结构。 |
| **BalanceAgent** | **中** | 我的 `CombatTuningTargets_M1.5.md` 为其提供了初始数值，但他需要根据 QA 反馈最终调整数值。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 需要其实现所有 C++ 组件，包括攻击逻辑、闪避逻辑、耐力系统、命中判定以及材质颜色变化。 |
| **CreativeDirectorAgent** | **低** | 需要其批准“材质颜色闪烁”作为核心的命中反馈方式，而不是更复杂的 VFX。 |
| **QAAgent** | **低** | 我的调优目标文档需要其在 M1.5.2 阶段手动测试并反馈手感。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的所有交付物都是纯文本设计文档。所有涉及 O3DE Editor 或源码的操作都将由其他 Agent 在未来执行。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): 闪避无敌帧 (0.35s) 与物理碰撞禁用逻辑结合时，可能导致角色卡在几何体内部**。
    - **验证方式**: 在 M1.5.2 集成后，QA 需要在竞技场角落、墙壁边缘、木桩背后等多位置执行闪避，确保角色不会卡在静态物体内部。
    - **缓解措施**: 在 `CombatSpec_M1.5.md` 中明确要求：闪避结束并恢复碰撞后，物理系统应进行强制解算，将玩家推出到最近的可用位置；如果无法推出，则将玩家传送到一个安全位置（如竞技场中心）。

- **风险2 (中): 攻击命中前的Overlap检测 (0.5米范围) 在实际玩家站位偏差下，可能无法命中目标**。
    - **验证方式**: QA 在距离木桩 0.4米、0.6米、0.8米的位置攻击，统计命中成功率。如果 0.6米外的攻击也经常命中，说明范围偏大；如果 0.5米内的攻击偶尔未命中，说明范围需要调整。
    - **缓解措施**: 将 `Overlap` 范围改为一个**扇形**区域（例如：前方 0.6米，180度角度），而不是一个简单的球体。这样可以容忍更宽松的站位偏差，提升手感。

- **风险3 (低): `CombatSpec_M1.5.md` 中的“闪避取消攻击前摇”可能导致玩家战斗逻辑过于复杂**。
    - **验证方式**: QA 测试 10 名新手玩家，观察他们是否能在 5 分钟内自然地学会并应用“闪避取消”。
    - **缓解措施**: 如果此功能对新手玩家不友好，可以将其作为 M2 的进阶机制引入。M1.5 阶段可以省略此功能，保持逻辑更简单。

- **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/combat/CombatSpec_M1.5.md` 和 `/doc/combat/CombatTuningTargets_M1.5.md`。
    2.  **等待输入**: 等待 **GameplayDesignerAgent** 和 **SystemDesignerAgent** 开始工作。我将与他们同步，确保我的设计与其系统契约完美对齐。
    3.  **启动下游**: 将我的两份文档通知给 **GameplayProgrammerAgent**、**BalanceAgent** 和 **QAAgent**，让他们提前了解战斗系统的详细设计。
    4.  **初始执行**: 在 M1.5.1 阶段的 `SystemBusContract.md` 设计评审中，我作为关键贡献者参与，确保战斗逻辑在系统层面得到正确实现。

### 6. 是否需要 MCP 操作 Editor

**本轮不需要 MCP 操作**。

---

**CombatDesignerAgent 本轮输出结束。** 已产出 M1.5 战斗设计规格和调优目标文档。所有设计都与既有 `CombatBus` 系统和 `GameDirectorAgent` 的体验目标高度兼容。等待核心代码组件的设计同步。
## 2026-04-29T02:02:22.492379+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，CombatDesignerAgent 已启动。我已收到上游 ProducerAgent 的初始拆分、GameDirectorAgent 的体验目标，以及动态模块计划。基于我的职责和当前 M1.x 阶段的范围，我的输出如下。

---

## CombatDesignerAgent 输出 - M1.x 阶段

### 1. 我理解的目标

我的核心职责是为 M1.x 原型定义战斗相关的基础设计，确保其核心战斗手感（攻击、闪避、耐力管理）对齐“第三人称 Soulslike”的体验要求。由于 M1.x 阶段不涉及武器、技能或复杂的敌人 AI，我的工作范围严格限定在核心循环的**战斗参数、反馈设计和数值预设定**上。

**具体目标**:
- **目标 1 (战斗参数定义)**: 为 `ComboAttackComponent` 和 `StaminaComponent` 提供初始的战斗参数设定，包括攻击前摇、后摇、闪避无敌帧时长、耐力消耗/回复速率。这些参数将直接输入给 `GameplayProgrammerAgent` 作为编码依据。
- **目标 2 (Hit Reaction 设计)**: 为 `Target_Stake` 定义最小化的击中反应（Hit Reaction），即颜色变化和缩放，作为未来 Hit Reaction 系统的原型。这不需要复杂动画，只需简单的 `Transform` 和 `Material` 过渡。
- **目标 3 (数值平衡预设定)**: 与 `BalanceAgent` 协作，为 M1.x 原型提供一套初始的、可体验的数值平衡表，确保资源管理（耐力）具有可感知的压力和策略性。
- **目标 4 (战斗手感调性)**: 确保战斗反馈（屏幕震动、闪红、音效）的参数（如震动强度、闪红持续时间）与 Soulslike 的“沉重、有分量、惩罚性”调性对齐。

### 2. 当前需求如何兼容已有系统

**结论: 完全兼容，无冲突。**

- **道具和背包 (Inventory/Items)**: M1.x 阶段**不涉及**任何道具或物品。我的战斗参数仅针对 `ComboAttackComponent`（通过 `OnCollide` 事件触发的攻击）和闪避移动。与 `inventory_items` 模块无任何依赖或交集。
- **交互 (Interaction)**: M1.x 阶段只有一种交互方式：攻击判定位 Cube 与 `Target_Stake` 的碰撞。这通过 `OnCollide` 事件触发，**不通过** `InteractBus`。我的 Hit Reaction 设计（颜色变化）将作为此事件的直接响应，无需额外的交互系统。
- **数据 (SoulsPlayerData)**: 我的设计将定义以下战斗相关字段的最小初始值，这些字段将直接映射到 `SoulsPlayerData` 结构体（由 `SystemDesignerAgent` 定义）中：
    - `maxStamina`: 100
    - `dodgeStaminaCost`: 25
    - `attackStaminaCost`: 15
    - `staminaRegenRate`: 30 点/秒
    - `staminaRegenDelay`: 1.5 秒
    - `attackStartupFrames`: 200 毫秒 (0.2 秒)
    - `dodgeInvincibilityFrames`: 300 毫秒 (0.3 秒)
    - `dodgeDistance`: 4.0 米 (单位: O3DE 世界单位)
    - `hitReactionDuration`: 500 毫秒 (`Target_Stake` 变红后恢复原色的时间)
    这些数值将由 `BalanceAgent` 在 M1.x 后期微调，但我的预设定提供了编码依据。
- **EBus 契约**: 我的设计将引用 `SoulsCombatBus` 的两个关键事件：
    - `OnAttackHit(EntityId targetId, Vector3 hitPoint)`: 此事件应被 `ScriptingAgent` (M1.2) 或其他组件监听，用于触发屏幕震动和闪红。
    - `OnEvadeStart(EntityId entityId)`: 同上，用于触发闪避反馈。
    我的设计会明确：`OnAttackHit` 事件应在攻击判定位与任何有 `PhysicsComponent` 的实体发生碰撞时发送，并且 `ScriptingAgent` 应基于此事件做出响应。这与 `GameDirectorAgent` 的 E4 目标（闪避无敌帧可感知）完全兼容。

**兼容性检查**: 我唯一需要确认的点是，`ComboAttackComponent` 是否应支持“攻击后摇”（attack recovery phase）。`GameDirectorAgent` 的体验目标 (E2) 要求攻击后摇不可被闪避中断，这意味着玩家在一次攻击后必须等待后摇结束才能闪避。我的战斗参数预设定将包含 `attackRecoveryFrames: 300 毫秒`。这需要在 `SoulsPlayerData` 中添加 `attackRecoveryTimer` 字段。**这是一个阻塞项吗？不是。** 我已经在参数设计中包含了这个字段，并会在“风险”部分提出此设计决策的影响。如果 `GameplayProgrammerAgent` 选择不实现攻击后摇，我不会阻塞，但会在报告中指出体验差异。

### 3. 交付清单

我的交付物是纯文本战斗设计文档，不涉及任何代码、场景或资产。

1.  **`/doc/combat/M1_Combat_Parameters.md`**
    - **内容**: 为 M1.x 原型定义的所有战斗参数表格。包括攻击、闪避、耐力管理的初始数值、持续时间和距离。
    - **关键条目示例**:
        | 参数名称 | 类型 | 默认值 | 描述 |
        | :--- | :--- | :--- | :--- |
        | `attackStartupFrames` | float (sec) | 0.2 | 攻击键按下到攻击判定位 Cube 生成的延迟 |
        | `attackActiveFrames` | float (sec) | 0.1 | 攻击判定位 Cube 存在并可检测碰撞的持续时间 |
        | `attackRecoveryFrames` | float (sec) | 0.3 | 攻击结束到角色可再次攻击/闪避的冷却期 |
        | `attackStaminaCost` | int | 15 | 每次攻击消耗的耐力值 |
        | `attackDampening` | float | 0.8 | 攻击期间角色移动速度的倍率（0.8 表示减速 20%） |
        | `dodgeStartupFrames` | float (sec) | 0.0 | 闪避无敌帧开始前的延迟（通常为 0） |
        | `dodgeInvincibilityFrames` | float (sec) | 0.3 | 闪避期间无敌帧的持续时间 |
        | `dodgeRecoveryFrames` | float (sec) | 0.1 | 闪避结束到可再次闪避/攻击的冷却期 |
        | `dodgeStaminaCost` | int | 25 | 每次闪避消耗的耐力值 |
        | `dodgeDistance` | float (O3DE units) | 4.0 | 闪避移动的距离 |
        | `dodgeDirection` | Vector3 | (0,0,1) | 闪避方向（相对于玩家前向） |
        | `staminaRegenRate` | float (points/sec) | 30.0 | 耐力回复速率 |
        | `staminaRegenDelay` | float (sec) | 1.5 | 最后一次消耗耐力后，开始回复的延迟 |
        | `maxStamina` | int | 100 | 最大耐力值 |
        | `minStaminaForAction` | int | 25 | 执行闪避所需的最低耐力值（攻击为 15） |

2.  **`/doc/combat/M1_Hit_Reaction_Spec.md`**
    - **内容**: 为 `Target_Stake` 定义最小化击中反应的具体实现规格。
    - **关键条目示例**:
        - **触发事件**: `OnAttackHit(Target_Stake_EntityId, hitPoint)`
        - **反应阶段**:
            1.  **受击瞬间 (0ms)**: `Target_Stake` 从红色 (RGB: 1.0, 0.0, 0.0) 变为白色 (RGB: 1.0, 1.0, 1.0)。
            2.  **受击过渡 (0ms - 500ms)**: 颜色从白色平滑过渡回红色。缩放从 1.0 变为 0.9，再在 500ms 后恢复为 1.0。
        - **实现建议**: 通过 `MaterialComponent` 的 `SetPropertyValue` 方法修改材质颜色，通过 `TransformComponent` 设置缩放动画。**不需要** C++ 动画状态机，可以使用 `Script Canvas` 或 `Lua` 的简单插值实现。
        - **反馈**: 受击瞬间：屏幕震动强度 0.3 (0-1 范围)，持续时间 100ms；屏幕闪红 Alpha: 0.4, 持续时间 200ms。

3.  **`/doc/combat/M1_Combat_Tuning_Targets.md`**
    - **内容**: 我与 `BalanceAgent` 协作的初始数值平衡表，明确哪些数值可以在 M1.x 后期由 `BalanceAgent` 微调，哪些是硬性编码需求。
    - **关键条目示例**:
        - **硬性编码需求**: `maxStamina`, `dodgeStaminaCost`, `attackStaminaCost`, `attackStartupFrames`, `dodgeInvincibilityFrames`, `staminaRegenDelay`。
        - **可微调数值**: `staminaRegenRate`, `dodgeDistance`, `hitReactionDuration`。
        - **数值平衡目标**: 确保玩家可以在满耐力时，进行**4 次连续闪避**（100 / 25 = 4）。在耐力耗尽后，需要等待 **3.3 秒**（`staminaRegenDelay` + 100/30）才能重新拥有一次闪避的耐力。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 我的战斗参数（`attackStartupFrames`, `dodgeInvincibilityFrames` 等）需要由其编码到 `SoulsCharacterController` 和 `ComboAttackComponent` 中。没有代码实现，我的设计只是空想。 |
| **SystemDesignerAgent** | **高 (阻塞)** | 我需要其输出的 `SoulsCombatBus` 事件定义（`OnAttackHit`, `OnEvadeStart`）和 `SoulsPlayerData` 结构体字段，以便我的战斗参数能正确挂载。 |
| **BalanceAgent** | **高 (阻塞)** | **核心阻塞依赖。** 我的初始数值预设定需要由其最终确认和微调，以确保资源管理体验（耐力管理）符合 Soulslike 的调性。 |
| **GameDirectorAgent** | **中** | 其 `M1_Experience_Goals.md` 中的体验目标（如 E3: 惩罚压力、E4: 闪避无敌）直接影响我的战斗参数设计。我需要保持对齐。 |
| **CreativeDirectorAgent** | **低** | 其“黑暗幻想 + 赛博哥特”的调性，虽然不直接影响 M1.x 的战斗数值，但会间接通过 Hit Reaction 的颜色调性（白色/红色）体现。 |
| **O3DE/MCP 能力** | **不依赖** | 我的所有工作都是纯文本设计文档。我不需要操作 Editor 或文件系统。 |

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): GameplayProgrammerAgent 实现的攻击前摇 (`attackStartupFrames`) 与我的设计值 (0.2s) 偏差过大 (例如实现为 0.5s)，导致攻击手感沉重到不可接受。**
    -   **验证方式**: 在 M1.1 代码提交后，由我或 `GameDirectorAgent` 手动在 PIE 模式下进行 10 次攻击，感受从按键到攻击判定位出现的延迟。使用 `AZ_TracePrintf` 或 Profiler 测量实际延迟。
    -   **缓解措施**: 这不是一个架构问题，而是一个数值调优问题。我可以在 M1.2 阶段与 `GameplayProgrammerAgent` 和 `BalanceAgent` 协作，通过修改 `attackStartupFrames` 的常量来微调，而无需重构代码。我已在 `M1_Combat_Tuning_Targets.md` 中明确将此数值标记为“硬性编码需求”，但允许微调。

-   **风险2 (中): 闪避无敌帧 (`dodgeInvincibilityFrames`) 的实现方式 (物理接触 vs 标志位检查) 导致性能开销超过 `PerformanceAgent` 的预算。**
    -   **验证方式**: `PerformanceAgent` 将监控闪避期间的 CPU 帧时间。如果 `physx_overlap_queries_ms` 在闪避时显著上升（> 0.5ms），则表明使用了物理接触。
    -   **缓解措施**: 我已在 `M1_Combat_Parameters.md` 的注释中明确建议：**闪避无敌帧应通过基于时间的标志位检查实现，而不是物理触发器**。我会将此事通知 `GameplayProgrammerAgent` 和 `PerformanceAgent`，确保他们理解这个设计决策。

-   **风险3 (低): `OnAttackHit` 事件的参数不足，未来无法支持武器特定的 Hit Reaction。**
    -   **验证方式**: 在 M2 阶段 `weapons` 模块启动时，检查 `SoulsCombatBus` 是否包含 `WeaponType` 参数。
    -   **缓解措施**: 提议在 `SoulsCombatBus` 中添加一个可选的 `int weaponType` 参数，默认为 0。这样，未来的武器系统可以重用此事件，而无需定义新的事件。**这不是 M1.x 的阻塞项，只是前瞻性建议。**

-   **下一步执行建议**:
    1.  **立即行动**: 等待 `SystemDesignerAgent` 输出 `SoulsCombatBus` 和 `SoulsPlayerData` 的接口文档。一旦就绪，**输出 `/doc/combat/M1_Combat_Parameters.md` 和 `/doc/combat/M1_Hit_Reaction_Spec.md`**。
    2.  **等待输入**:
        - 等待 **GameplayProgrammerAgent** 开始编码，并确认我的战斗参数被正确实现。
        - 等待 **BalanceAgent** 开始数值平衡工作，我将与其协作微调 `M1_Combat_Tuning_Targets.md`。
    3.  **启动下游**: 将我的 `M1_Combat_Parameters.md` 通知给 **GameplayProgrammerAgent**、**BalanceAgent** 和 **GameDirectorAgent**，确保所有相关人员都理解战斗参数设定。
    4.  **初始执行**: 我没有需要立即初始化执行的操作。我的所有工作都依赖于 `SystemDesignerAgent` 和 `GameplayProgrammerAgent` 的输出。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本设计文档。

---

**CombatDesignerAgent 本轮输出结束。** 我已为 M1.x 原型定义了清晰的战斗参数、最小化 Hit Reaction 规格和初始数值平衡目标。我的工作完全在纯文本领域内，不阻塞任何现有 Agent。等待 `SystemDesignerAgent` 和 `GameplayProgrammerAgent` 的交付物就绪后，我将产出具体的战斗设计文档。
