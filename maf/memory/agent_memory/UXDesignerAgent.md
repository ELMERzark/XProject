## 2026-04-29T12:20:43.504509+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，收到。作为 **UXDesignerAgent**，我已收到当前工作流上下文。

---

### 1. 我的目标和角色

**我的目标：**
为 **M1（最小可玩原型）** 阶段的核心 HUD 元素进行交互流程设计和可用性分析。虽然当前阶段明确指出“不实现UI、菜单”，但我的职责要求我**为未来 M3 的UI实现（ui_hud模块）铺平道路——定义数据契约和交互逻辑**。这意味着我需要设计出后端发送的**数据事件（EBus）**的前端消费逻辑，即使前端只是打印到控制台。

**当前任务：**
为玩家角色设计 **生命值（HP）** 和 **体力值（Stamina）** 的HUD反馈逻辑，并确定一套简单的、基于控制台或颜色变化的 **“无UI”反馈方案**，以确保M1阶段的核心循环体验是可理解和可测试的。同时，我必须为后续的UI/HUD模块（M3）定义好**数据接口**和**交互流程标准**，确保后端代码（StatsComponent, CombatComponent）输出的数据能平滑过渡到未来的前端。

### 2. 当前需求与既有系统的兼容性

**判断：无冲突。** 当前项目记忆为空，所有系统都是新建的。

**兼容性策略：**
我的所有设计都将基于 **GameDirectorAgent** 定义的核心数值表和战斗流程，以及 **TechnicalDirectorAgent**（即将产出的）的 EBus 接口。我将假设：
- `StatsComponent` 会广播 `OnHPChanged(float newHP, float maxHP)` 、 `OnStaminaChanged(float newStamina, float maxStamina)`、`OnStaminaDepleted()`、`OnPlayerDeath()` 等EBus事件。
- `CombatComponent` 会广播 `OnAttackPerformed()`、`OnDodgePerformed()`、`OnHitReceived(float damage)` 等事件。
- **命名契约：** 我将严格遵守 `GameDirectorAgent` 使用的参数名（HP, Stamina, AttackPower, DodgeCost等），确保数据键值一致。
- **数据接口契约：** 我的 HUD 逻辑（当前无UI）将只通过 **监听 EBus 事件** 来触发反馈。我不会设计任何“主动轮询”的数据获取方式，避免与后端产生耦合。

**风险与分析：**
- **风险：** 如果 `TechnicalDirectorAgent` 没有按我的假设定义这些 EBus 事件，那么我的“控制台打印”逻辑和未来的 UI 逻辑都会失效。
- **采用假设：** 我假设 `TechnicalDirectorAgent` 会采纳 `GameDirectorAgent` 的设计，并创建以下核心 EBus 事件：`StatsRequestBus` 和 `StatsNotificationBus`。我的设计将基于这一假设展开。如果后续发现接口不匹配，我的设计文档需要被修订。

### 3. 我的交付清单

我将输出以下设计文档，以 `design_doc_spec` JSON 块形式落地。

#### 交付物 1：HUD 交互与反馈逻辑设计 (`hud_interaction_flow_design.md`)

- **内容覆盖：**
    - **控制台反馈逻辑（M1替代UI）：** 设计一套基于 `AZ::Debug::LogWindow` 或 `AZ_Printf` 的输出格式和时机。
        - **体力耗尽：** 当玩家尝试攻击/闪避但体力不足时，控制台打印 `[HUD] Stamina exhausted!`。颜色为黄色。
        - **攻击命中：** 当玩家攻击命中敌人时，控制台打印 `[HUD] Hit! Enemy HP: [current]/[max]`。颜色为绿色。
        - **受到伤害：** 当玩家受到伤害时，控制台打印 `[HUD] Hit taken! Player HP: [current]/[max]`。颜色为红色。
        - **玩家死亡：** 当玩家HP归零，控制台打印 `[HUD] You Died`。颜色为红色，并伴随闪烁。
    - **实体视觉反馈（M1辅助）：** 规定 `GameplayProgrammerAgent` 应让敌人立方体在被命中时**闪烁红色0.2秒**，玩家立方体在被命中时**闪烁白色0.1秒**。这是“无UI”状态下最直接的反馈。
    - **交互流程文档：** 定义玩家输入 → 后端逻辑 → 前端反馈的完整数据流。
        - 例如：`玩家按下攻击键 (Input)` → `PlayerStateComponent (状态机)` → `CombatComponent (扣除体力, 广播事件)` → `StatsComponent (广播 OnStaminaChanged)` → `HUDListener (控制台打印/或未来UI更新)`。

#### 交付物 2：HUD 数据契约与可用性标准 (`hud_data_contract_and_usability.md`)

- **内容覆盖：**
    - **数据契约：** 为未来的UI模块（M3, `ui_hud`）定义清晰的数据结构和EBus监听列表。
        - 监听事件列表：`OnHPChanged`, `OnStaminaChanged`, `OnMaxHPChanged`, `OnMaxStaminaChanged`, `OnAttackPerformed`, `OnDodgePerformed`, `OnHitCaused`, `OnHitTaken`, `OnStaminaDepleted`, `OnPlayerDeath`。
        - 数据结构示例：对于 `OnHPChanged` 事件，定义其携带的参数 `(float currentHP, float maxHP)`，并说明其应该用于更新血条滑块。
    - **可用性标准：**
        - **反馈延迟：** 从 EBus 事件广播到控制台输出/视觉反馈生效，延迟**不得超过1帧**（约16.67ms）。这要求程序的反馈处理必须在主循环中同步执行。
        - **信息易读性：** 控制台输出必须使用统一的 `[HUD]` 前缀，方便过滤。
        - **状态可见性：** 玩家必须能随时感知到其体力值是否在恢复。设计一个“恢复中/非恢复中”的布尔状态，通过 `OnStaminaRegenStart`/`OnStaminaRegenEnd` 事件广播，供未来UI决定是否显示恢复特效。
        - **非阻塞性：** HUD反馈绝不能阻塞玩家的任何操作指令。所有反馈都是非交互式的、信息性的。

### 4. 依赖项与执行建议

- **我必须依赖的 Agent**:
    - `GameDirectorAgent`: 必须依赖其核心体验定调（“清晰的战斗反馈”）和数值表。
    - `TechnicalDirectorAgent`: **关键依赖**。我的 HUD 数据契约设计完全基于对其即将产出的 EBus 接口的假设。他必须在 `tech_design_review.md` 里确认包含我指定的核心事件列表。
    - `GameplayProgrammerAgent`: 必须为我定义的“控制台打印”逻辑编写代码。他需要在我的设计文档里找到 `[HUD]` 前缀和日志等级。
    - `SystemDesignerAgent`: 他定义的 `StatsSystem` 必须广播 `OnHPChanged` 和 `OnStaminaChanged` 事件。
    - `CombatDesignerAgent`: 他定义的战斗流程必须确保 `OnAttackPerformed` 和 `OnHitReceived` 事件被正确广播。
- **依赖 O3DE/MCP 能力**: 无。我的产出是完全的文本设计文档，不涉及 Editor 操作。
- **风险与验证**:
    - **风险:** `TechnicalDirectorAgent` 没有创建我所需的 EBus 事件，导致后续程序员无法实现控制台反馈。
    - **缓解:** 我会在 `hud_data_contract_and_usability.md` 中明确标注“若要实现控制台反馈，`StatsComponent` 必须广播 `OnStaminaChanged` 和 `OnHPChanged` 事件”。这将成为 `Tech Director` 的硬性要求。
    - **验证方式:** QAAgent 的 `m1_qa_test_cases.md` 应包括：验证“体力不足时按攻击键，控制台是否打印 `[HUD] Stamina exhausted!`”。
- **下一步执行建议**:
    1.  `TechnicalDirectorAgent` 在审核我的设计后，必须在 `tech_design_review.md` 中确认他是否会在 `Stats/Combat EBus` 中包含 `OnHPChanged` 和 `OnStaminaChanged` 事件。
    2.  `GameplayProgrammerAgent` 在编写 `StatsComponent` 时，必须实现 `OnHPChanged` 和 `OnStaminaChanged` 事件的广播代码。

---

### 5. 设计文档规范输出 (design_doc_spec)

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "定义M1阶段玩家HUD反馈的交互逻辑（基于控制台输出）和未来UI的EBus数据契约。设计HP和Stamina变化的监听事件，规定控制台输出格式和实体颜色闪烁规则。",
    "source_agents": ["UXDesignerAgent"],
    "modules": ["core_loop", "stats_balance", "ui_hud"],
    "files": [
      {
        "path": "maf/design/ux/hud_interaction_flow_design.md",
        "content": "# HUD Interaction Flow Design (M1)\n\n## 1. Console Output as Placeholder UI\n\nSince M1 explicitly excludes actual UI elements (no HP/Stamina bars), feedback will be delivered via:\n- **`AZ::Debug::LogWindow` / `AZ_Printf`** messages.\n- **Entity visual reaction** (cube color flash).\n\n### Console Output Format Specification\n\n| Event | Trigger | Output Format | Color | Priority |\n| :--- | :--- | :--- | :--- | :--- |\n| **Stamina Depleted** | Player presses Action but Stamina < Cost. | `[HUD] Stamina exhausted!` | Yellow | High |\n| **Attack Hit** | Player cube hit-box overlaps enemy cube. | `[HUD] Hit! Enemy HP: [current_HP]/[max_HP]` | Green | High |\n| **Player Hit** | Player cube is hit by enemy action. | `[HUD] Hit taken! Player HP: [current_HP]/[max_HP]` | Red | High |\n| **Player Death** | Player HP <= 0. | `[HUD] You Died` | Red (flashing) | Critical |\n| **Stamina Regen Start** | Stamina starts regenerating. | `[HUD] Stamina regenerating` | Cyan | Low |\n| **Stamina Regen Stop** | Stamina regen stops due to action. | `[HUD] Stamina regen stopped` | Magenta | Low |\n\n### Entity Visual Feedback\n\n| Entity | Event | Visual Reaction | Duration |\n| :--- | :--- | :--- | :--- |\n| **Enemy Cube** | `OnHitReceived` | Material color flashes red (RGB: 1.0, 0.0, 0.0) | 0.2 seconds |\n| **Player Cube** | `OnHitTaken` | Material color flashes white (RGB: 1.0, 1.0, 1.0) | 0.1 seconds |\n\n## 2. Interaction Flow Diagram (Textual)\n\n```\n[Input] Player presses Left Click (Attack)\n    |\n    v\n[PlayerStateComponent] State = Attack\n    |\n    v\n[CombatComponent] Check Stamina >= Cost (20)\n    |    (If NO): Broadcast OnStaminaDepleted() -> Console prints [HUD] Stamina exhausted!\n    |    (If YES): Deduct Stamina (20) -> Broadcast OnAttackPerformed()\n    |       |\n    |       v\n    |    [PlayerCubeHitbox] Check overlap with Enemy trigger box\n    |       |    (If YES): Broadcast OnHitCaused(30)\n    |       |       |\n    |       |       v\n    |       |    [EnemyStatsComponent] Deduct HP -> Broadcast OnHPChanged(newEnemyHP)\n    |       |       |\n    |       |       v\n    |       |    [HUDListener] Console prints [HUD] Hit! Enemy HP: ...\n    |       |    [EnemyCube] Flash red for 0.2s\n    |       |\n    |       v\n    |    [StatsComponent] Broadcast OnStaminaChanged(newStamina)\n    |       |\n    |       v\n    |    [HUDListener] No direct print for stamina change (only for depletion)\n    |\n    v\n[Action Complete]\n```",
        "validation_notes": [
          "GameplayProgrammerAgent must implement printing to console using the `[HUD]` prefix for easy future filtering.",
          "CombatDesignerAgent must ensure the Enemy side also broadcasts an event (e.g., `OnHPChanged`) so the HUD can log enemy health.",
          "This design assumes StatsComponent and CombatComponent will broadcast the listed Ebus events (OnStaminaDepleted, OnHitCaused, etc.)."
        ]
      },
      {
        "path": "maf/design/ux/hud_data_contract_and_usability.md",
        "content": "# HUD Data Contract and Usability Criteria (M1)\n\n## 1. Ebus Events for Future UI (M3)\n\nTo ensure a smooth transition from console feedback to a real HUD, the following Ebus events **must** be implemented by the backend components. The UI module (M3) will simply listen to these same events.\n\n### Required Ebus Events (from StatsComponent / CombatComponent)\n\n| Event Name | Parameters | Description | Consumer (M3) |\n| :--- | :--- | :--- | :--- |\n| `OnHPChanged` | `float currentHP, float maxHP` | Broadcast whenever player HP changes. | Update HP bar. |\n| `OnStaminaChanged` | `float currentStamina, float maxStamina` | Broadcast whenever player Stamina changes. | Update Stamina bar. |\n| `OnMaxHPChanged` | `float newMaxHP` | Broadcast when max HP changes. | Update HP bar max value. |\n| `OnMaxStaminaChanged` | `float newMaxStamina` | Broadcast when max Stamina changes. | Update Stamina bar max value. |\n| `OnStaminaDepleted` | `None` | Broadcast when player tries an action with insufficient stamina. | Trigger stamina depletion warning. |\n| `OnPlayerDeath` | `None` | Broadcast when player HP <= 0. | Show Death Screen. |\n| `OnHitCaused` | `float damage` | Broadcast when player successfully hits an enemy. | Show damage number. |\n| `OnHitTaken` | `float damage` | Broadcast when player takes damage. | Show damage number, screen shake. |\n| `OnStaminaRegenStart` | `float regenRate` | Broadcast when stamina starts auto-recovering. | Show regen animation (e.g., glow). |\n| `OnStaminaRegenStop` | `None` | Broadcast when stamina regen is interrupted (by action). | Stop regen animation. |\n\n### Data Contract Notes\n\n- All Ebus events must be dispatched on the **main thread** (e.g., via `EBusEventQueue` or direct call) to ensure feedback is immediate.\n- Parameters must be **value types** (float, int, string) to avoid object lifetime issues.\n\n## 2. Usability Criteria (M1 & M3)\n\n### Latency\n- **Requirement:** Feedback must appear within 1 frame (approx. 16.67ms @ 60fps) of the triggering event.\n- **Violation:** Any noticeable delay between action and feedback will be flagged as a P0 (blocking) bug.\n\n### Feedback Clarity\n- **Requirement:** All console messages must be prefixed with `[HUD]` for easy filtering in the console window.\n- **Requirement:** Color coding (see `hud_interaction_flow_design.md`) must be consistent and immediately convey the event's significance (green = good, red = bad, yellow = warning).\n\n### State Visibility\n- **Requirement:** The player must be able to perceive when stamina is regenerating vs. static. The `[HUD] Stamina regenerating` / `[HUD] Stamina regen stopped` console messages fulfill this in M1. In M3, this should be a visual indicator around the stamina bar.\n\n### Non-blocking\n- **Requirement:** No HUD feedback should block or delay any player action. All feedback is purely informational and runs as a side-effect.",
        "validation_notes": [
          "This document defines the contract between backend (Stats/Combat) and frontend (UI). TechnicalDirectorAgent must ensure these events exist in the Ebus design.",
          "GameplayProgrammerAgent must implement the control-points where these events are dispatched (e.g., in StatsComponent, after deducting HP).",
          "QAAgent can use the event list to write automated tests that check if, for example, OnHPChanged is dispatched when HP is deducted."
        ]
      }
    ],
    "validation_notes": [
      "The UXDesignerAgent's output provides the bridge between pure gameplay logic and player-facing feedback. The console logging implementation fulfills M1 requirements, while the Ebus event contract ensures M3 UI implementation is backward-compatible.",
      "If the TechnicalDirectorAgent fails to include the Ebus events listed here, the entire M1 feedback loop (and future UI) will break. This is a critical dependency."
    ]
  }
}
```

无待决问题，等待其他 Agent 继续执行。
