## 2026-04-28T09:29:21.940468+00:00 / 我要做一个第三人称动作原型

### specialist-execution

好的，UXDesignerAgent 已接收任务。基于 ProducerAgent 的拆解、GameDirectorAgent 的核心规则以及 CreativeDirectorAgent 的体验调性，我将定义本原型的交互反馈设计与用户界面（HUD）需求。

---

### 1. 我理解的目标

为“第三人称动作原型”设计**最低限度的玩家反馈系统**，确保玩家能清晰理解游戏状态。具体包括：
- **交互反馈架构**：定义玩家在移动、攻击、命中、目标受击时，引擎（O3DE）应向玩家提供的非UI反馈类型及其触发机制。
- **HUD 元素设计**：由于原型“非目标”中明确排除了“血条、UI HUD”，我将专注于设计**非UI的嵌入式反馈**（如世界空间中的视觉提示、摄像机效果），并在后续可能需要的极简HUD（如测试用状态指示器）上提供设计预留。
- **事件响应规范**：明确哪些游戏事件（如 `OnHit`, `OnDeath`）应该触发哪些反馈（屏幕震动、粒子、音效播放）及其参数。

### 2. 当前需求如何兼容已有系统

这是项目的首个任务，**项目持久记忆中无任何历史数据**。因此，当前需求不构成任何冲突。我将完全采用 CreativeDirectorAgent 和 GameDirectorAgent 定义的命名、色彩系统和状态机作为设计基础。

- **兼容性操作**：
    - **命名一致**：所有反馈相关的事件将使用 `FX` 前缀，如 `FXBus::OnHitVFX`、`FXBus::OnHitSFX`、`FXBus::OnScreenShake`。这与 GameDirector 提出的命名规范一致。
    - **色彩系统**：反馈粒子颜色将遵循 CreativeDirector 的色彩系统——玩家命中目标时，使用暖色调（橙色/红色）粒子；目标受击时，使用冷色调（蓝色）粒子或闪白。
    - **状态机兼容**：反馈系统将监听角色状态变化。例如，仅当角色处于 `Attacking` 状态且攻击碰撞检测有效时，才触发命中反馈。

- **无道具/背包系统冲突**：本原型无道具、背包或交互系统，因此无需考虑兼容问题。未来如果加入这些系统，我的反馈框架（`FXBus`）将作为公共接口被这些系统调用。

- **EBus 契约**：我将在 `SystemBusContract.md` 中设计 `FXBus` 的接口，确保与 SystemDesigner 的后序设计兼容。我的反馈事件将是纯粹的“事件发出”（Event），不要求任何返回。

### 3. 我的交付清单

我将产出 `/design/UX_FeedbackSpec.md`，作为本原型的交互反馈规格文档。

**交付物：`/design/UX_FeedbackSpec.md` - 交互反馈规格文档**

该文档将详细定义以下内容：

1.  **反馈分类与触发逻辑 (Feedback Categories & Trigger Logic)**：

| 反馈类型 | 触发事件 | 反馈内容概要 | 实现组件 |
| :--- | :--- | :--- | :--- |
| **摄像机效果** | `OnAttackHit` (攻击命中) | 屏幕震动：幅度0.05，频率1.0，持续时间0.2秒。 | `CameraBus::ScreenShake` |
| | `OnAttackHit` (攻击命中) | Hit Stop（时间慢放）：持续0.1秒，时间缩放0.1。 | `TimeBus` 或 `GameplayProgrammer` 实现的全局时间缩放 |
| **视觉反馈 (VFX)** | `OnAttackHit` (攻击命中) | 在命中点生成粒子系统：暖色（橙红）爆炸效果，生命周期0.5秒；并在目标受击位置生成闪白材质覆盖（0.1秒）。 | `SpawnerComponent` (预置粒子) + `MaterialOverlayComponent` (临时修改目标材质) |
| | `OnPlayerAction` (移动/跳跃) | 在地面生成脚底尘土粒子（奔跑时强度增强）。 | `SpawnerComponent` (本地粒子) |
| | `OnTargetDeath` (目标死亡) | 目标播放消散效果：淡出并粒子化（冷色/白色），0.5秒后销毁Actor。 | `SpawnerComponent` + `Lua` 销毁脚本 |
| **音效反馈 (SFX)** | `OnAttackHit` | 播放“命中”音效（占位：简单的“嘭”声，可从O3DE默认库选取）。 | `AudioComponent` |
| | `OnPlayerAction` (跳跃) | 播放“跳跃”音效（占位）。 | `AudioComponent` |
| | `OnTargetDeath` | 播放“目标粉碎”音效（占位）。 | `AudioComponent` |
| **状态指示器 (测试用)** | `OnHealthChanged` (目标血量变化) | 在目标头顶上方0.5米处生成一个微小的、纯色的、面向摄像机的UI Batcher元素（仅用于QA测试，原型交付时可关闭）。显示受击数字（“10”）。 | `Text3DComponent` (世界空间) 或 `ScreenSpace Fader` |

2.  **用户角色状态与反馈映射 (Player State Feedback Mapping)**：

| 玩家状态 | 反馈行为 |
| :--- | :--- |
| `Idle` | 无主动反馈。 |
| `Movement` | 脚步声（行走低频，奔跑高频）；脚底尘土粒子（奔跑时）；摄像机轻微随动（模拟呼吸感）。 |
| `Jumping` | 跳跃启动时播放“跳跃”音效；脚底粒子在起跳瞬间增强。 |
| `Falling` | 无反馈或播放风声（占位）。 |
| `Attacking` | 攻击起始帧：播放“挥刀”风声（占位）；攻击命中帧（动画事件）：触发上述所有 `OnAttackHit` 反馈。攻击后摇（冷却）：无反馈。 |

3.  **HUD/UI 设计原则 (HUD/UI Design Principles - 针对未来)**：

    - **当前状态**：**无HUD**。所有反馈通过世界空间、摄像机效果和音效实现。
    - **未来原则**：
        - 如果未来加入血条，应使用简洁的纯色条形，悬浮于角色或目标头顶。
        - 任何UI元素必须遵循 CreativeDirector 的“冷峻直接”基调：减少不必要的装饰，使用清晰的 Sans-serif 字体，信息层级一目了然。
        - 禁止使用任何抽象的进度条或仪表盘，除非有明确的设计理由。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**：
    - **SystemDesignerAgent**：我定义的 `FXBus` 接口（`OnAttackHit(EntityId source, EntityId target, float damage)`）将作为 `SystemBusContract.md` 的一个子集。我需要等待他定义总线的基础框架，然后将我的事件集成进去。
    - **GameplayProgrammerAgent**：他需要在以下位置调用我的反馈：
        - `CombatComponent.cpp`：在 `OnAttackHit` 事件中调用 `FXBus::OnAttackHit`。
        - `TargetComponent.cpp`：在 `OnHealthChanged` 和 `OnTargetDeath` 时调用对应的 `FXBus` 事件。
    - **ScriptingAgent**：如果使用 Lua 编写命中反馈逻辑，可以直接调用 `FXBus`。
    - **EnvironmentArtAgent**：我需要他创建或标定简单粒子系统（如 `Particle_Impact_Damage`）和音效占位文件（`SFX_Hit_Default`）。这些资产在 M2 阶段必须可用。
    - **O3DE/MCP 能力**：
        - **CameraBus::ScreenShake**：O3DE 原生支持，只需在代码中调用即可。
        - **SpawnerComponent**：O3DE 原生组件，用于生成粒子。
        - **AudioComponent**：O3DE 原生组件，用于播放音效。
        - **Text3DComponent**：O3DE 原生组件，可用于测试用 UI。

- **MCP 操作**：本轮不需要。我的交付物仅为设计文档。所有上述组件调用将在后续的 GameplayProgrammer 或 ScriptingAgent 的代码编写阶段实现。

### 5. 风险、验证方式、下一步执行建议

- **风险1：反馈过度或不足**。设计反馈是理论性的，实际体验可能“太吵”（反馈太多）或“太平”（反馈不够）。
    - **验证方式**：在 M2 末期，由 QA 进行“感官验收”。使用一份清单，逐项检查：打击时是否震动？命中时是否有粒子？死亡时是否有音效？如果发现任何反馈缺失或过度，调整对应参数（如震动幅度、粒子生命周期、音效音量）。
- **风险2：反馈延迟影响手感**。音效或摄像机效果如果延迟（>100ms），会严重破坏打击感。
    - **验证方式**：使用高帧率屏幕录制，标注事件发生的精确帧。计算从攻击碰撞检测生效到反馈开始播放的时间差。如果超过阈值，GameplayProgrammer 需优化事件调用链。
- **风险3：测试用UI干扰沉浸感**。`Text3DComponent` 如果位置不当或过于显眼，会破坏 CreativeDirector 确立的“冷峻直接”氛围。
    - **验证方式**：确保该组件在原型交付前的最终版本中可被完全禁用（通过一个全局 `#define DEBUG_UI` 或 Editor 中勾选）。仅 QA 测试时启用。

- **下一步执行建议**：
    1.  **立即行动**：我将输出 `/design/UX_FeedbackSpec.md` 文档。
    2.  **等待输入**：我需要等待 **SystemDesignerAgent** 的 `SystemBusContract.md` 出炉，以便将我的 `FXBus` 接口合并进去。
    3.  **启动下游**：我的文档完成后，**GameplayProgrammerAgent** 可以开始在其 `CombatComponent` 和 `TargetComponent` 中预留对 `FXBus` 的调用；**EnvironmentArtAgent** 可以开始创建要求的粒子资产和占位音效。
    4.  **不需要 MCP 操作**：本轮仅产出设计文档。

### 6. 询问（如果需要）

根据询问深度限制（basic，最多 3 个阻塞问题），我当前没有阻塞性问题。我所有的假设都是建立在已确认的 GameDirector 和 CreativeDirector 产出之上的。如果未来的 SystemDesigner 或 GameplayProgrammer 的工作结果与我文档产生矛盾，我将在下一轮迭代中提出兼容方案。
## 2026-04-28T10:52:38.662610+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，作为 **UXDesignerAgent**，我已收到 ProducerAgent 的拆解和上游 GameDirectorAgent 的交付物。我的职责是为这个“第三人称类魂 Cube 原型”设计 HUD 交互流程和可用性准则。

鉴于当前项目处于 M1 纯 Cube 原型阶段，且明确非目标包含“不做任何 UI（HUD、血条、菜单），除非必须用于调试”，我的产出将聚焦于如何在不引入常规 HUD 的前提下，通过环境与反馈设计来满足可用性需求，并为后续 M2/M3 引入 Debug UI 和可选的最终 HUD 做规划。

---

## UXDesignerAgent 交付物

### 1. 我理解的目标

- **核心任务**: 为“无 UI 设计”的原型提供可用性上的保证。这意味着玩家对游戏状态的理解（如：是否能攻击、是否命中、目标是否死亡）必须完全依赖非 UI 手段（视觉、听觉、物理反馈）。
- **玩家心智模型**: 玩家需要在不看任何文字或图标的条件下，仅通过操控一个 Cube 和观察环境，就能明确：
    1.  **我是否能移动/转向？** 答案是：只要操控，角色应立即响应。
    2.  **我是否在攻击范围内？** 答案是：需要通过目标的位置、距离和面向角度来预判。UX 需要确保这种预判是直观且可学习的。
    3.  **我是否命中了？** 答案是：通过 GameDirectorAgent 定义的“即时反馈”（目标变色、震动）来提供清晰的命中确认。
    4.  **目标是否快死了？** 答案是：通过目标颜色的变化程度（如从灰到红逐次加深）或 Cube 的“破损”程度（如增加裂缝或缩小）来暗示血量。
    5.  **我的攻击是否处于冷却？** 答案是：目前无明显反馈。这是一个风险点，需要设计替代方案（见下文）。
- **性能约束**: 所有可用性反馈设计**必须**对性能的影响最小。任何需要多余 Draw Calls 或物理计算的反馈方案（如动态生成 UI 元素）都必须被否决。

### 2. 当前需求如何兼容已有系统

经过比对，新需求与项目长期记忆完全兼容。

| 既有系统/契约 | 当前需求 | 兼容性/调整 |
| :--- | :--- | :--- |
| **道具/背包系统** | 本项目 **无** | 兼容。无冲突，无需处理。 |
| **交互系统 (XXInteractionBus)** | 本项目 **无** | 兼容。无冲突，无需启动。UX 设计不应假设玩家需要“按键交互”。 |
| **数据层 (HealthComponent)** | 目标有 3 点血量 | 兼容。UX 设计将依赖此数据通过“视觉强度”表达剩余血量。 |
| **EBus 契约 (HealthBus/CombatBus/FeedbackBus)** | 使用 `OnHit`, `OnHealthZero`, `OnCubeColorChange` | 兼容。UX 的“命中反馈”和“死亡反馈”将直接挂载到这些总线上。 |
| **攻击冷却 (0.3s)** | 攻击后不可立刻再攻 | **风险**。当前无 UI 指示冷却状态。UX 设计需要通过玩家 Cube 本身的外观（如闪烁/暗淡）来暗示。需要将此需求传达给 GameplayProgrammerAgent。 |
| **视觉资产 (纯色 Cube)** | 玩家、目标均使用 Cube | 兼容。UX 设计将利用这些简单几何体的颜色和缩放作为主要反馈手段，性能开销极低。 |

### 3. 我要交付的具体清单

#### 交付物 1: `/design/NoUI_FeedbackScheme.md` (无 UI 反馈方案)

**核心原则**: 所有状态信息必须通过 **世界空间反馈** 传递，不能使用屏幕空间覆盖。

**方案一：攻击冷却可视化 (优先级: 高)**

- **问题**: 玩家 (Cube) 在攻击冷却 0.3s 内，无法再次攻击。无反馈会导致玩家困惑，以为攻击键失灵。
- **解决方案**: **玩家 Cube 光泽/透明度变化**。
    - `Idle` / `Ready` 状态: Cube 呈亮橙色（假设由 CreativeDirector 定义），表面光泽高。
    - `Attacking` 状态: Cube 前端（面向方向的面）瞬间变亮或闪烁一次（代表攻击动画）。
    - `CoolingDown` 状态: Cube 整体透明度降低至 0.3（半透明），并**立即**在 0.3s 内恢复至不透明。当 Cube 半透明时，攻击按键无效。
- **实现依赖**: 需要 `MaterialComponent` 或 `MeshComponent` 支持运行时修改透明度/自发光属性。需要 GameplayProgrammerAgent 在 `CombatComponent` 中暴露一个 `OnCooldown(bool)` 的 EBus 事件。
- **风险**: 修改透明度可能触发额外的材质更新开销。**验证方式**: M2 验收时，检查 `GPU 帧时间` 是否升高。如果升高，回退到仅在玩家视口显示一个简单的屏幕边缘闪光（但该方案属于 UI，与“无 UI”原则冲突，因此最好优化材质更新的性能）。

**方案二：目标血量与反馈强度 (优先级: 高)**

- **问题**: 玩家需要知道目标还能挨几下打。
- **解决方案**: **目标颜色与尺寸的渐进变化**。
    - `Alive` (3/3 HP): 纯灰色 Cube，正常大小 (1x1x1)。
    - `Hit` (2/3 HP): 被击中后变红 0.2s，恢复为灰色，但**尺寸缩小 10%** (0.9x0.9x0.9)。
    - `Hit` (1/3 HP): 再次被击中，变红 0.2s，尺寸再次缩小 10% (0.81x0.81x0.81)，并开始**持续**发出微弱红光（代表低血量）。
    - `Destroyed` (0/3 HP): 爆炸。
- **实现依赖**: 需要 GameplayProgrammerAgent 在 `HealthComponent` 中暴露 `OnHealthChanged(int newHealth)` 事件，并允许通过脚本修改实体的 `Transform Component` 缩放值。

**方案三：无 HUD 下的空间定位 (优先级: 低)**

- **问题**: 20x20m 场地内目标较多，玩家可能会走神。
- **解决方案**: **利用环境引导**。
    - 在训练场中，目标的颜色可以与背景（灰色地板/墙壁）形成**高对比度**（目标为灰色，但地板为更浅的灰，墙壁为更深的灰）。LevelDesignerAgent 需确保此对比。
    - 当玩家面朝目标方向时，可以预期攻击命中。无需额外的指针。
- **实现依赖**: 由 EnvironmentArtAgent 和 LevelDesignerAgent 在布局时实现，无需代码。

#### 交付物 2: `/test/UX_UsabilityCriteria.md` (可用性验收标准)

| ID | 准则 | 验证方法 | 通过条件 |
| :--- | :--- | :--- | :--- |
| UC_M1_01 | 移动流畅性 | 玩家按住 WASD 时，与视角的耦合必须直观，无意外的“反方向”移动。 | 在Editor中进行主观评估，无需量化指标。 |
| UC_M1_02 | 边界感知 | 玩家移动到场地边缘时，应能自然感知边界（通过视觉或碰撞）。 | 场地边缘墙壁为高对比度颜色（比地板深或浅），角色无法穿越。 |
| UC_M2_01 | 攻击冷却感知 | 新玩家在不知道冷却机制的前提下，通过观察玩家 Cube 的外观，应能意识到“现在不能攻击”。 | 在M2验收时，邀请1名非团队成员进行盲测，看是否能仅通过玩家Cube的透明度变化理解冷却。如果失败，认为冷却视觉反馈需加强。 |
| UC_M2_02 | 攻击命中确认 | 命中目标的反馈（颜色+弹跳）必须清晰可辨，且帧同步。 | QA 在 1.5m 处攻击 10 次，100%命中，每次确认反馈出现且无延迟。 |
| UC_M2_03 | 目标血量判断 | 在摧毁一个目标（3次命中）的过程中，玩家应能通过目标的“萎缩”和“颜色”大致判断剩余血量。 | 盲测：让玩家在不知道血量数值时，说出目标“还能挨几下”，准确率达到 80% (如 5次中4次猜对)。如果失败，调整缩放比例（如 15% 每次）。 |
| UC_M3_01 | 多目标混淆 | 场地内有 6 个目标时，玩家应能明确区分谁当前被瞄准/攻击。 | 攻击其中一个目标，只有该目标反馈，其他目标无变化。 |

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**:
    - **GameDirectorAgent**: 其 `PlayerExperienceGoals.md` 中的“即时反馈”目标直接指导了我的所有设计。我需要其确保“攻击无冷却反馈”确实是一个需要解决的 UX 问题。依赖等级: **高**。
    - **CreativeDirectorAgent**: 我需要其产出的颜色方案（玩家橙、目标灰、地板灰、墙壁灰）来确保对比度足够。如果颜色太接近，我的 UC_M1_02 和 UC_M3_01 将失败。依赖等级: **高**。
    - **GameplayProgrammerAgent**: 我设计的“冷却反馈”和“血量缩放”方案依赖于其在 `CombatComponent` 和 `HealthComponent` 中暴露新的 EBus 事件（`OnCooldown`, `OnHealthChanged`）。没有这些事件，我的方案无法实现。依赖等级: **阻塞级**。
    - **ScriptingAgent**: 实现“冷却透明度变化”和“血量缩放”的逻辑可以通过 Lua 脚本完成，不需要修改 C++。如果 GameplayProgrammerAgent 暴露了必要的事件，ScriptingAgent 可以挂载这些逻辑。依赖等级: **中**。
    - **QA Agent**: 其测试用例 `TC_M2_001` 等需要确保我的可用性准则被测试。依赖等级: **低**。

- **O3DE/MCP 能力**: 本轮 **不需要任何 MCP 操作**。我产出的所有文档（`.md` 文件）都可以在纯文本编辑器中完成，无需访问 Editor、IDE 或项目文件。直到 M2 需要实际测试我的 UI-less feedback 方案时，才需要 ScriptingAgent 或 GameplayProgrammerAgent 进行 MCP 操作（修改代码、创建脚本）。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): 玩家 Cube 透明度变化导致材质绑定的性能开销**。
    - **验证方式**: 在 M2 性能基线测量时，单独对比“开启冷却反馈”和“关闭冷却反馈”下的 GPU 帧时间。如果差异 > 0.5ms，需要优化方案。
    - **缓解措施**: 如果性能不达标，回退到不使用透明度，而改为使用一种快速的颜色闪烁（如 Cube 变暗 0.1s）来表示冷却。该方案性能开销更低（只需修改一个颜色值），但视觉上不如透明度直观。

- **风险2 (中): 目标缩放导致碰撞体不与视觉匹配**。
    - **验证方式**: 在 M2 验收时，攻击一个缩小后的目标 (0.81m)。如果攻击未命中（因为碰撞体还是原来的 1m），说明缩放会影响碰撞检测。
    - **缓解措施**: 要求目标 (Target_Stake) 的 `PhysX Collider` 始终与原始尺寸 (1m) 关联。视觉缩放仅通过 `Mesh Component` 的 `Transform Modifier` 实现，不影响 `Collider`。这样，即使看起来目标很小，攻击判定仍以原始尺寸为准（图方便）。如果希望攻击判定也跟随视觉缩小（更真实但更复杂），需要与 GameplayProgrammerAgent 协商修改 Collider 尺寸。

- **风险3 (低): 攻击冷却反馈与攻击动画打架**。
    - **风险描述**: “攻击中”的 Cube 前端闪烁 和 “冷却中”的 Cube 半透明 可能会同时触发，导致视觉混淆。
    - **验证方式**: 在 M2 验收时，QA 快速连按攻击键，观察 Cube 外观是否清晰可辨。
    - **缓解措施**: 设计为状态优先级的显示：`Attack` 动画（闪烁） > `Cooldown` 反馈（半透明）。即在攻击动画播放的 0.1s 内，透明度不变化。动画结束后立即进入半透明冷却状态。

- **下一步执行建议**:
    1.  **立即行动**: 输出 `/design/NoUI_FeedbackScheme.md` 和 `/test/UX_UsabilityCriteria.md`。
    2.  **等待输入**: 我需要等待 **GameplayProgrammerAgent** 确认是否能在 `CombatComponent` 中暴露 `OnCooldown` 事件，以及 **CreativeDirectorAgent** 产出精确的颜色值。
    3.  **启动下游**: 我的反馈方案可以作为 **ScriptingAgent** 编写 Lua 脚本的蓝本。一旦 Bus 事件就绪，ScriptingAgent 可以立即实现“冷却透明度”和“目标血量缩放”的逻辑。
    4.  **不需要 MCP 操作**: 本轮输出结束。我将留在待机状态，等待 M2 启动的信号。

**本轮输出结束**。作为 UXDesignerAgent，我已经定义了如何在无 UI 的条件下，通过世界空间反馈（透明度、颜色、缩放）来解决可用性问题，并为 M2/M3 设定了具体的可用性验收标准。
## 2026-04-28T11:13:24.197289+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，UXDesignerAgent 已就位。我已读取全部项目长期记忆，并理解新需求。现在基于 ProducerAgent 的启动分析和项目记忆，开始执行我的职责。

---

### UXDesignerAgent 输出

#### 1. 理解的目标

本项目的核心目标是制作一个第三人称Soul-like动作游戏原型（主角为Cube）。我的职责是设计游戏HUD（Head-Up Display）和交互流程，确保玩家能够直观地理解游戏状态并进行操作。

根据里程碑规划，我的核心输出集中在对**M2（核心战斗系统）** 和**M3（多目标战斗）** 的UX设计上。M1阶段由于仅有移动和一次攻击，且无反馈，HUD需求极低，我将在M2阶段提供完整的HUD方案。当前，我将聚焦于**M2锁定视角系统的操作方式和行为逻辑**的UX设计。

**核心目标：**
1.  定义M2锁定视角的触发、保持和解除的UX流程。
2.  定义M2/M3期间核心战斗状态的HUD信息需求（如目标生命值、技能冷却状态）。
3.  确保UX设计与既有的系统（`PlayerControllerBus`， `CombatBus`, `HealthBus`)和项目约定兼容。

#### 2. 当前需求如何兼容已有系统

我的设计将严格遵循项目长期记忆中的既有约定，不引入冲突。

-   **与`CoreLoopSpec.md` (GameplayDesignerAgent) / `SystemBusContract.md` (SystemDesignerAgent) 兼容**:
    -   **锁定触发**: 我将假设锁定通过一个专用按键（例如，鼠标中键）触发。按下后，`PlayerControllerComponent`应调用一个`LockOnRequest`事件（通过`PlayerControllerBus`），该事件通知`CombatComponent`锁定最近的目标。
    -   **锁定状态**: 锁定状态由`PlayerControllerComponent`维护。我将设计一个HUD元素（如目标高亮边框或血条）来反馈`CombatBus::OnLockOnChanged`事件。
    -   **攻击反馈**: 攻击命中时，`CombatBus::OnAttackHit`事件会触发目标变色（由`ScriptingAgent`实现）。我确保HUD（如伤害数字）在此事件触发后显示，而不是在攻击发起时。

-   **与既有EBus契约兼容**:
    -   `HealthBus::GetCurrentHealth`: 此函数的数据将直接用于HUD显示目标的生命值。
    -   `PlayerControllerBus::Move` / `PlayerControllerBus::Attack`: 这些是输入处理基础，我的HUD不会直接修改它们，但会显示它们的可用性（例如，在攻击冷却期间，攻击按钮图标变灰）。
    -   `CombatBus::OnAttackHit` / `HealthBus::OnHealthZero`: 这些事件是我HUD更新（如显示伤害数字、目标摧毁特效）的直接触发器。

-   **与既有视觉风格 (CreativeDirectorAgent) 兼容**:
    -   玩家Cube为橙色，目标Cube为灰色。我设计的HUD（如目标锁定标识、血条）将采用高对比度颜色（例如白色、红色或蓝色），避免与材质颜色混淆，确保在灰色/橙色场景中清晰可辨。

-   **与锁定系统决策 (SystemDesignerAgent) 兼容**:
    -   **保守假设**: 我假设锁定系统为**镜头锁定**（相机始终看向目标）。即锁定后，玩家角色通过WASD控制角色移动，但相机始终围绕目标和玩家连线旋转。解锁逻辑是我设计的关键部分。

#### 3. 交付清单

我将输出两个核心文档：

1.  **`/docs/UXDesignDoc.md`**: 核心UX设计文档，详细描述锁定视角系统的交互流程和HUD布局。
2.  **`/docs/HUDRequirements.md`**: 细化的HUD元素需求列表，明确每个元素的数据源、显示条件和更新逻辑。

**`/docs/UXDesignDoc.md` 内容要点**:

```markdown
# UX Design Document - Lock-On & Combat HUD

## 1. 锁定视角系统 (Lock-On Camera)

### 1.1. 触发锁定
-   **输入**: 玩家按下`锁定键`（假设为鼠标中键）。
-   **行为**:
    1.  `PlayerControllerComponent` 在玩家周围X米半径内执行球形检测（`Physics::SphereCastRequest`）。
    2.  检测到Tag为`Target`的第一个实体（可能是最近的）。
    3.  该实体被锁定，`PlayerControllerBus` 广播 `LockOnChanged(EntityId)`。
    4.  **反馈**: 目标Cube周围出现一个白色高亮轮廓（或一个小型白色环状HUD指示器），同时玩家屏幕上出现一个短暂的“锁定动画”（如视角稍作调整）。

### 1.2. 锁定状态下的视角行为
-   **视角模式**: 视角切换为**锁定模式**。相机始终看向被锁定的目标。
-   **角色移动**: WASD控制角色相对相机的移动（即W始终向屏幕上方移动，S向下，A向左，D向右）。这是一种第三人称常见的“屏幕空间移动”。
-   **视角调整**: 鼠标左右移动将旋转相机围绕目标（不是围绕玩家），鼠标上下移动将调整相机俯仰角度（但受限于目标高度）。这实现了“始终看到目标”的效果。

### 1.3. 解除锁定
-   **触发条件**:
    1.  **再次按下锁定键**: 立即解除锁定。
    2.  **目标被摧毁**: 当`HealthBus::OnHealthZero`事件触发时，自动解除锁定。
    3.  **距离过远**: 如果玩家与目标的距离大于Y米（例如15m），自动解除锁定。
    4.  **按下移动键远离目标**: 如果玩家连续向远离目标的方向移动超过一定距离（例如5m），视角应平滑过渡回默认的第三人称跟随模式，并解除锁定。这是一种更自然的解锁方式，避免玩家被“粘”在目标上。
-   **反馈**: 锁定标识和HUD元素消失，视角平滑过渡回默认第三人称模式。

## 2. 战斗HUD布局 (M2/M3)

### 2.1. 核心HUD元素
-   **目标血条 (Target Health Bar)**:
    -   **位置**: 屏幕下方中央（常见动作游戏位置）。
    -   **数据源**: `HealthBus::GetCurrentHealth` / `HealthBus::GetMaxHealth`。
    -   **显示条件**: 仅在锁定状态下显示。
    -   **视觉**: 一个水平的条形，红色填充表示当前生命值。当生命值归零时，血条闪烁并消失。

-   **攻击冷却指示器 (Attack Cooldown Indicator)**:
    -   **位置**: 屏幕右下角，靠近攻击键（鼠标左键）提示。
    -   **数据源**: `CombatBus::GetAttackCooldownRemaining` (假设有此函数) 或通过`OnAttackPerformed`事件的本地计时。
    -   **显示条件**: 始终显示，但仅在冷却时高亮。
    -   **视觉**: 当攻击可用时，图标全亮。攻击后，图标变灰并有一个圆形填充动画，表示冷却剩余时间。当填充完成时，图标恢复亮色。

-   **伤害数字 (Damage Numbers)**:
    -   **数据源**: `CombatBus::OnAttackHit` 事件的`DamageAmount`参数。
    -   **显示条件**: 始终显示（在目标头顶上）。
    -   **视觉**: 一个白色数字向上飘出，持续0.5秒后淡出。如果目标被摧毁，数字变为黄色并带有感叹号（例如“5!”）。

### 2.2. HUD信息优先级
-   **最高**: 锁定状态标识（目标血条、锁定环）。
-   **高**: 攻击冷却指示器（直接影响玩家操作节奏）。
-   **中**: 伤害数字（提供战斗反馈）。
-   **低**: 玩家生命值（M2/M3无此需求，非目标）。

## 3. 交互流程图 (Mermaid)

```mermaid
graph TD
    A[玩家视角: 第三人称自由视角] --> B{按下锁定键};
    B -- 有目标在范围内 --> C[进入锁定模式];
    B -- 无目标 --> A;
    
    subgraph 锁定模式
        C --> D[视角看向目标];
        D --> E[WASD: 屏幕空间移动];
        D --> F[鼠标: 环绕目标旋转相机];
        D --> G[目标血条显示];
        D --> H[攻击冷却指示器显示];
    end

    E --> I{目标被摧毁?};
    F --> I;
    G --> I;
    H --> I;
    I -- 是 --> J[自动解锁，返回自由视角];
    I -- 否 --> K{再次按下锁定键?};
    K -- 是 --> J;
    K -- 否 --> L{距离过远 (>15m)?};
    L -- 是 --> J;
    L -- 否 --> E;
```

**`/docs/HUDRequirements.md` 内容要点**:

| 元素 | 位置 | 数据源 (EBus/Component) | 显示条件 | 更新逻辑 | 视觉规范 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 目标锁定指示器 | 目标头顶 | `CombatBus::OnLockOnChanged` | 锁定状态 | 锁定事件触发时显示/隐藏 | 白色环形，半径0.2m，持续可见 |
| 目标血条 | 屏幕中央下方 | `HealthBus->GetCurrentHealth()`, `HealthBus->GetMaxHealth()` | 锁定状态 | 每帧更新 | 红色条，宽300px，高20px，有边框 |
| 攻击冷却指示器 | 屏幕右下角 | `CombatBus::GetCooldownRemaining()` 或 本地计时 | 始终 | 攻击后激活，持续0.3s | 武器图标，冷却时灰色填充动画 |
| 伤害数字 | 目标头顶 | `CombatBus::OnAttackHit` 的伤害值 | 始终 | 攻击命中事件触发时显示，0.5s后消失 | 白色数字，向上飘动，10px字体 |

#### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

-   **依赖关系**:
    -   **SystemDesignerAgent (高)**: 必须依赖其`SystemBusContract.md`最终版，特别是`CombatBus::GetCooldownRemaining`函数的存在性，以及`LockOnChanged`事件的签名。没有这些，我的HUD数据源无法确定。
    -   **GameplayProgrammerAgent (高)**: 必须依赖其实现`PlayerControllerBus::LockOn`和`CombatBus::OnAttackHit`，并提供可查询的冷却状态（`GetCooldownRemaining`）。
    -   **CreativeDirectorAgent (中)**: 需要其`ArtToneGuideline.md`最终版，以确定HUD的颜色方案是否与其设计的极简风格冲突（如使用红色血条与灰色/橙色材质的视觉冲突最小化）。
    -   **GameplayDesignerAgent (中)**: 需要其`CoreLoopSpec.md`确认锁定范围、冷却时间等数值，以设定HUD显示的合理性。

-   **O3DE/MCP 能力**: 本轮（首轮设计阶段）**不需要任何 MCP 操作**。我的交付物均为Markdown文档。未来在M2阶段，当需要将HUD元素（如血条UI）在Editor中实现时，将触发`UI_Component`的创建，这需要`editor_high_risk`权限，并标记为`dry-run / needs approval`。

#### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 屏幕空间移动在锁定模式下可能导致眩晕**。
    -   **验证方式**: 在M2阶段，由**QAAgent**在手动测试中，安排玩家在锁定模式下持续移动并攻击8个目标，观察是否出现眩晕感或操作不适。如果反馈不佳，回退方案是改为“角色锁定+自由相机”，即WASD控制角色在屏幕空间移动，但相机可以自由旋转。
-   **风险2 (中): 攻击冷却指示器的数据源 `GetCooldownRemaining` 可能不存在或精度不足**。
    -   **验证方式**: 与**GameplayProgrammerAgent**确认`CombatComponent`是否计划提供此函数。如果否，我将改为在本地`LogicComponent`（通过Lua）中计时，通过`CombatBus::OnAttackPerformed`事件触发本地计时器，然后显示冷却剩余。这增加了复杂性，但可行。
-   **风险3 (低): HUD元素（伤害数字）在无头模式下不显示，导致自动化测试无法验证**。
    -   **验证方式**: 在M3阶段，由**AutomationTestAgent**通过检查`CombatBus::OnAttackHit`事件日志来验证攻击命中，而不是依赖UI渲染。我需要在HUD需求中注明，伤害数字是纯视觉反馈，不会影响游戏逻辑。

-   **下一步执行建议**:
    1.  **立即行动**: 输出`/docs/UXDesignDoc.md`和`/docs/HUDRequirements.md`，如上文所示。
    2.  **等待输入**: 等待**SystemDesignerAgent**和**GameplayProgrammerAgent**的输出，以最终确认EBus接口，特别是锁定和冷却相关的函数。
    3.  **启动下游**: 我的设计文档将为**QAAgent**（用于编写UX相关测试用例）和**AutomationTestAgent**（了解哪些UI元素是可观测的）提供输入。当前无需启动。
    4.  **初始执行**: 在M1阶段结束后，我将与**GameplayProgrammerAgent**和**ScriptingAgent**对齐，确认锁定系统的具体实现细节，然后开始准备M2的UX验证。

**本轮输出结束**。我已产出了UE设计文档，并明确了与既有系统的兼容方案。等待依赖Agent的产出后，我将更新UX需求，并准备M2的交互流程验证。
