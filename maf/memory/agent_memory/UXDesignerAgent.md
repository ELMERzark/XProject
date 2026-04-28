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
