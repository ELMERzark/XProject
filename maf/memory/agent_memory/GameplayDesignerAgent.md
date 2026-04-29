## 2026-04-29T12:20:43.504052+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，收到。作为 GameplayDesignerAgent，我已接收上游 GameDirectorAgent 的设计文档和 ProducerAgent 的工作流计划。我将基于此，输出我的核心交付物：玩家状态机设计及输入映射方案。

---

### 1. 我理解的目标

我的目标是：
1.  **设计玩家状态机**：基于 GameDirectorAgent 定义的“体力即一切”、“高惩罚高回报”、“清晰反馈”三大核心体验柱，设计一个包含 **Idle, Move, Attack, Dodge, Hit, Death** 六个核心状态的有限状态机 (FSM)。
2.  **定义状态切换规则**：明确每个状态的进入条件、退出条件、以及状态之间的过渡关系，特别是被 GameDirectorAgent 强调的“体力不足阻塞状态”和“受击硬直状态”。
3.  **设计输入映射**：将 WASD、鼠标、左键、空格等输入信号，精确地映射到对应的玩家动作（触发状态切换）。
4.  **确保实现可行性**：设计必须具体到 O3DE 的组件和 EBus 级别，让 GameplayProgrammerAgent 能够直接基于此编写 `PlayerControllerComponent` 和 `PlayerStateComponent` 的代码。

### 2. 当前需求与已有系统的兼容性

- **判断：完全兼容，无冲突。**
- **策略：** 我直接以上游 GameDirectorAgent 的 `core_loop_design_doc.md` 和 `combat_params_design.md` 为权威输入。我的设计将严格遵循其定义的数值、碰撞盒假设和验收标准。
- **兼容性细节：**
    - **道具/背包/交互系统**: M1 阶段不涉及，我的状态机无需设计相关状态。
    - **数据和 EBus 契约**: 我的状态机将定义所需的事件接口（例如，`OnStaminaDepleted`, `OnStaminaRestored`, `OnAttackExecuted`, `OnDodgeExecuted`, `OnHitReceived`），这些将直接作为 EBus 事件，被 SystemDesignerAgent 和 TechnicalDirectorAgent 采纳。我不需要创造新的数据存储方式，状态机本身就是一个运行时状态机。

### 3. 我的交付清单

我将输出以下设计文档，以 `design_doc_spec` JSON 块形式落地。

#### 交付物 1：玩家状态机设计文档 (`player_state_machine_design.md`)

- **内容覆盖：**
    - **状态定义与描述：**
        - **Idle (空闲)**: 角色静止，等待输入。可以完全恢复体力。
        - **Move (移动)**: WASD 驱动，持续移动。不可进行攻击/闪避，但可以提前打断移动进入攻击/闪避状态。
        - **Attack (攻击)**: 执行攻击动作，持续 0.4 秒（硬直期）。期间消耗 20 体力，触发攻击碰撞盒。如果体力不足，无法进入此状态。
        - **Dodge (闪避)**: 执行闪避动作，持续 0.2 秒（无敌帧，但 M1 不实现无敌）。期间消耗 15 体力，角色快速朝当前移动方向位移一段距离。如果体力不足，无法进入此状态。
        - **Hit (受击)**: 角色被敌人攻击命中，被迫进入 0.2 秒的硬直状态。期间无法进行任何操作。
        - **Death (死亡)**: 角色生命值归零，进入此状态。播放 2 秒“死亡动画”（立方体下沉变灰），然后游戏结束（M1 仅打印日志）。
    - **状态转换图（文字描述）**：
        - **Idle** -> **Move** (WASD 输入)
        - **Idle** -> **Attack** (左键按下 && Stamina >= 20)
        - **Idle** -> **Dodge** (空格按下 && Stamina >= 15)
        - **Move** -> **Idle** (无 WASD 输入)
        - **Move** -> **Attack** (左键按下 && Stamina >= 20)
        - **Move** -> **Dodge** (空格按下 && Stamina >= 15)
        - **Attack** -> **Idle** (攻击硬直结束)
        - **Attack** -> **Dodge** (**不允许打断**：攻击动作不可被闪避打断，这是 Souls-like 的核心惩罚)
        - **Attack** -> **Hit** (**可以被击中**：攻击动作中，角色可以被攻击并打断)
        - **Dodge** -> **Idle** (闪避动作结束)
        - **Dodge** -> **Hit** (**可以被击中**：如果闪避失败或时间结束，可以被击中)
        - **Hit** -> **Idle** (受击硬直结束)
        - **Hit** -> **Death** (HP <= 0)
        - **Death** -> (无)
    - **核心状态机逻辑块（阻塞条件）**：
        - **体力不足阻塞**：在任何状态下，如果 `Stamina` < 当前动作消耗（攻击20或闪避15），按下对应按键将无法进入 `Attack` 或 `Dodge` 状态。必须停留在当前状态（Idle或Move）。
        - **受击硬直打断**：在 `Attack` 或 `Dodge` 状态期间，如果角色受到攻击（HP减少），状态机必须能立即切换到 `Hit` 状态（**高优先级中断**）。
        - **状态优先级**：`Hit` > `Attack`/`Dodge` > `Move` > `Idle`。受击拥有最高处理优先级，以确保战斗反馈的即时性。
    - **所需 EBus 事件接口（为 TechnicalDirectorAgent 提供输入）**：
        - `OnStateEnter(PlayerState newState)`：进入新状态时触发。
        - `OnStateExit(PlayerState oldState)`：退出旧状态时触发。
        - `RequestAttack()`：输入映射触发，请求进入攻击状态。
        - `RequestDodge()`：输入映射触发，请求进入闪避状态。
        - `RequestMove(Vector2 direction)`：输入映射触发，请求移动。
        - `OnHitReceived(float damage)`：从 CombatComponent 接收被击中事件。

#### 交付物 2：输入映射方案 (`input_mapping_design.md`)

- **内容覆盖：**
    - **输入映射表（基于 GameDirectorAgent 的 Q2 决策）**：

| 玩家输入设备 | 输入动作 | 映射到的玩家行为 | 对应的状态机逻辑 |
| :--- | :--- | :--- | :--- |
| 键盘 (W/A/S/D) | 持续按下 | **移动** | 生成移动向量，传递给 `RequestMove` 事件。 |
| 鼠标 (X轴) | 持续移动 | **旋转视角 (Yaw)** | 控制摄像机水平旋转，角色面向跟随。 |
| 鼠标 (Y轴) | 持续移动 | **旋转摄像机 (Pitch)** | 控制摄像机垂直角度，无翻转。 |
| 鼠标 (左键) | 按下 (Press) | **攻击 (Attack)** | 检测条件，触发 `RequestAttack` 事件。 |
| 键盘 (空格) | 按下 (Press) | **闪避 (Dodge)** | 检测条件，触发 `RequestDodge` 事件。 |
    - **输入模式**：采用 **Immediate Mode**（按下即执行），不采用 Charge 或 Release 模式。这符合 GameDirectorAgent 对“快节奏、高惩罚”的定位。
    - **输入对象**：`PlayerControllerComponent` 将监听输入总线（例如 O3DE 的 `AzFramework::InputChannel`），并根据上表转化为对 `PlayerStateComponent` EBus 的调用。

### 4. 依赖项与执行建议

- **我必须依赖的 Agent**:
    - `GameDirectorAgent`: 已完成。我的设计严格遵循其设定的体验目标和数值。
    - `SystemDesignerAgent`: 我的状态机依赖于 `StatsComponent` 提供的 `Stamina` 和 `HP` 数据。`SystemDesignerAgent` 必须确保 `StatsComponent` 暴露一个可被我的状态机查询的读取接口（例如 `GetStamina()`）。
    - `TechnicalDirectorAgent`: 我的状态机设计定义了一组 EBus 事件接口。`TechnicalDirectorAgent` 需要将其纳入 `xxproject_bus.h` 中，定义正式的 C++ 接口。
    - `CombatDesignerAgent`: 我的 `Attack` 状态会触发 `CombatComponent` 的碰撞盒检测。两者需要协调。
- **依赖 O3DE/MCP 能力**: 无。本轮产出是设计文档。
- **风险与验证**:
    - **风险**：状态机的 `Attack` 动作不可被 `Dodge` 打断，与一些玩家期望不符。
    - **验证**：这是明确的设计决策，将在 `GameDirectorAgent` 的体验目标中验证。如果玩家反馈不佳，M2 迭代可改为“可取消的攻击”。
    - **下一步建议**：`GameplayProgrammerAgent` 应首先实现 `PlayerStateComponent`，完成状态机的逻辑骨架，然后再实现 `PlayerControllerComponent` 处理输入并驱动状态机。

### 5. 设计文档规范输出 (design_doc_spec)

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "定义 M1 玩家状态机 (Idle, Move, Attack, Dodge, Hit, Death) 的切换逻辑、阻塞条件和输入映射方案。",
    "source_agents": ["GameplayDesignerAgent"],
    "modules": ["core_loop"],
    "files": [
      {
        "path": "maf/design/gameplay/player_state_machine_design.md",
        "content": "# Player State Machine Design (M1)\n\n## States\n- **Idle**: Stationary, full stamina regen.\n- **Move**: WASD-driven, continuous movement. Can be interrupted by Attack or Dodge.\n- **Attack**: 0.4s animation lock. Consumes 20 Stamina. Hitbox active. Cannot be interrupted by Dodge, but CAN be interrupted by being Hit.\n- **Dodge**: 0.2s quick step. Consumes 15 Stamina. Cannot be interrupted.\n- **Hit**: 0.2s stun forced by incoming damage. Highest priority interrupt.\n- **Death**: Triggered when HP <= 0. 2s sink-fade effect, then game over.\n\n## State Transition Rules\n- **Idle -> Move** (WASD Pressed)\n- **Idle -> Attack** (Left Click && Stamina >= 20)\n- **Idle -> Dodge** (Space && Stamina >= 15)\n- **Move -> Idle** (No WASD)\n- **Move -> Attack** (Left Click && Stamina >= 20)\n- **Move -> Dodge** (Space && Stamina >= 15)\n- **Attack -> Idle** (Attack timer expired)\n- **Attack -> Hit** (Received damage while in Attack state)\n- **Dodge -> Idle** (Dodge timer expired)\n- **Dodge -> Hit** (Received damage just after dodge ends; not true i-frames in M1)\n- **Hit -> Idle** (Hit timer expired)\n- **Hit -> Death** (HP <= 0 after hit)\n- **Death -> (End)**\n\n## Blocking Conditions (Stamina Check)\n- Cannot enter Attack if Stamina < 20.\n- Cannot enter Dodge if Stamina < 15.\n- If blocked, state machine stays in current state (Idle or Move).\n\n## Priority Hierarchy (Interrupts)\n1. Hit (highest)\n2. Attack / Dodge\n3. Move\n4. Idle (lowest)\n\n## Required EBus Events (Input for Tech Director)\n- `OnStateEnter(PlayerState newState)`\n- `OnStateExit(PlayerState oldState)`\n- `RequestAttack()`\n- `RequestDodge()`\n- `RequestMove(Vector2 direction)`\n- `OnHitReceived(float damage)`\n\n## Input Mapping (for PlayerControllerComponent)\n| Device | Action | Behavior |\n| :--- | :--- | :--- |\n| WASD | Continuous Press | Move (triggers RequestMove) |\n| Mouse X | Move | Camera Yaw (head look) |\n| Mouse Y | Move | Camera Pitch |\n| Left Click | Press | Attack (triggers RequestAttack) |\n| Space | Press | Dodge (triggers RequestDodge) |\n\n## Validation Notes\n- The Attack state cannot be cancelled by Dodge. This is intentional for Soulslika risk/reward.\n- The Stamina check happens at the moment of input; if stamina regens mid-press, it does NOT retroactively allow the action.\n- Hit state must interrupt Attack/Dodge immediately upon receiving damage event.\n",
        "validation_notes": [
          "TechnicalDirectorAgent must expose the EBus events defined here for compilation.",
          "SystemDesignerAgent must provide a getter for Stamina (GetStamina()) that MyStateComponent can call.",
          "GameplayProgrammerAgent should implement PlayerStateComponent first (state machine logic), then PlayerControllerComponent (input handling)."
        ]
      },
      {
        "path": "maf/design/gameplay/input_mapping_design.md",
        "content": "# Input Mapping Design (M1)\n\n## Mapping Table\n| Input Source | Action | Mapped Behavior | Note |\n| :--- | :--- | :--- | :--- |\n| WASD | Continuous | Move (RequestMove) | Creates movement vector relative to camera. |\n| Mouse X | Continuous | Camera Yaw | Rotates player and camera horizontally. |\n| Mouse Y | Continuous | Camera Pitch | Only tilts camera, no head rotation. |\n| Left Click | Press | Attack (RequestAttack) | Immediate mode, not hold. |\n| Space | Press | Dodge (RequestDodge) | Immediate mode, not hold. |\n\n## Input Mode\n- All actions use `Press` (immediate) input mode.\n- No hold, charge, or release mechanics in M1.\n\n## Implementation Guidance\n- PlayerControllerComponent subscribes to O3DE InputChannel events.\n- On each input trigger, it calls the corresponding EBus event on PlayerStateComponent.\n- For movement, it calculates a camera-relative vector and passes it to RequestMove.\n",
        "validation_notes": [
          "This doc is a direct implementation spec for GameplayProgrammerAgent's PlayerControllerComponent.",
          "The camera-relative movement is essential for a third-person game; programmer must use the camera's forward/right vectors."
        ]
      }
    ],
    "validation_notes": [
      "These two docs define the Gameplay Designer's intent for M1. GameplayProgrammerAgent must treat these as the authoritative source for state machine logic and input handling.",
      "The state machine design explicitly resolves the 'stamina-depleted-can't-act' blocking condition and the 'attack cannot be dodged' design decision."
    ]
  }
}
```

---

### 本轮输出结束

我的设计文档已通过 `design_doc_spec` JSON 块落地。无待决问题，无阻塞性提问，工作流可以继续。
