## 2026-04-29T12:20:43.505648+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AudioAgent 已收到任务。我将根据 ProducerAgent 的初始工作流和 GameDirectorAgent 的核心体验设计，来定义 XXProject 在 M1 阶段的音频设计。

---

### 1. 我理解的目标

我的目标是：为本次 M1 原型定义最小可用的音频系统。由于 M1 的目标是快速验证核心玩法（移动、攻击、闪避），且不使用任何外部音频资源（模型、音效文件），我将专注于**利用 O3DE 引擎的脚本和系统事件，通过控制台日志和简单的程序化音高/频率提示，模拟“音频反馈”**，为后续 M2 替换真实音频资源做好准备。

核心原则：**听觉反馈是游戏体验的关键部分**。即使在 M1 使用立方体，玩家也需要通过声音（哪怕是简单的程序化提示）来理解“攻击命中”、“体力耗尽”、“受击”等事件。我们将定义这些事件以及如何触发它们，并为后续使用真实音频资源预留接口。

### 2. 当前需求如何兼容已有系统

**判断：无冲突，全新子系统设计。**

- **已有系统/记忆：** 上游 GameDirectorAgent 已定义了核心属性（HP, Stamina）、输入映射（WASD, 鼠标, 空格, 左键）、以及关键游戏状态事件（攻击命中、受击、体力耗尽、敌人死亡）。
- **兼容策略：**
    - **EBus 契约：** 我必须依赖 `StatsComponent` 和 `CombatComponent` 定义的 EBus 事件来触发音频。具体来说，我会监听 `OnDamageDealt`, `OnDamageTaken`, `OnStaminaDepleted`, `OnEnemyDefeated` 等事件。这些事件目前尚未定义，我将在我的设计文档中**声明我需要这些事件**，并指定其标准参数（例如：`OnDamageDealt` 应携带 `EntityId` 和 `float damageAmount`）。
    - **数据与命名：** 我将使用 `XXProject` 的命名空间和下划线命名法。音频相关的组件将命名为 `AudioControllerComponent`，触发事件的命名与上游 Agent 保持一致（例如 `Attack`, `Dodge`, `Hit`）。
    - **风险：** 如果上游 EBus 事件的定义与我预期的名称/参数不一致，我的设计将无法实现。这是一个**阻塞性依赖**，但我在当前阶段可以通过“设计文档”提出我的事件需求，供 TechnicalDirectorAgent 审核。

### 3. 我的交付清单

我将输出以下设计文档：

#### 交付物 1：音频事件与状态映射表 (`audio_event_table.md`)

- **内容：**
    - **音频事件定义：** 列出 M1 阶段所有需要听觉反馈的事件，如 `PlayerAttack`, `PlayerDodge`, `StaminaDepleted`, `AttackHit`, `PlayerHit`, `EnemyDefeated`, `CriticallyLowHP`, `WalkStep`。
    - **触发条件：** 每个事件绑定的具体游戏状态变化。例如：`StaminaDepleted` 在玩家尝试攻击或闪避但体力不足时触发。
    - **输出方式：** 由于 M1 无音效文件，所有事件默认输出到**控制台日志**。例如，当 `StaminaDepleted` 触发时，控制台打印 `[AUDIO] Player stamina depleted! Attack/Dodge cancelled.`。这是为了 QA 验证。
    - **事件优先级：** 定义事件优先级（例如，`EnemyDefeated` 优先级高于 `WalkStep`），为未来音频系统的资源管理做铺垫。

#### 交付物 2：混音与系统对接需求文档 (`mixing_requirements.md`)

- **内容：**
    - **O3DE 音频系统集成策略：** 描述 M1 阶段如何连接到 `AudioControllerComponent`。我将建议创建一个临时的 `AudioControllerComponent`，它通过监听 EBus 事件来触发上述的日志输出。代码实现简单，易于在未来替换为真实的 `AudioTriggerComponent`。
    - **SFX 占位符：** 为未来真实的 SFX 定义占位符 `trigger` 名称。例如，`player_attack_01`, `player_hit_01`, `enemy_defeat_01`。
    - **动态混音概念：** 定义简单的“混音状态”概念，如 `GameplayActive` 和 `BattleState`。在 M1 阶段，这些状态将影响音效的默认音量（例如，战斗状态下所有音效音量不变，但为后续的“聚焦/失焦”混音逻辑做准备）。
    - **与 GameDirectorAgent 的对接：** 声明我依赖于 GameDirectorAgent 确定的“高惩罚，高回报”体验。我的音频设计会确保攻击命中音效（尽管是日志）的“音量”或者“紧迫感提示词”比普通移动音效更突出。

### 4. 依赖项与执行建议

- **我必须依赖的 Agent:**
    - **GameDirectorAgent:** 我必须确认我的音频事件表完全匹配其定义的战斗流程（攻击、闪避、受击、死亡、体力耗尽）。我需要它确认我的 `StaminaDepleted` 事件定义。
    - **TechnicalDirectorAgent:** 我必须依赖其定义的 EBus 接口。我需要他确认我要求的 `OnDamageDealt`, `OnStaminaDepleted` 等事件存在，或者接受我的建议将其加入 EBus 接口。
    - **GameplayProgrammerAgent:** 我必须依赖其实现 `AudioControllerComponent`。它需要读取我的 `audio_event_table.md` 来编写代码。
- **依赖 O3DE/MCP 能力：** 无。M1 阶段我只需要代码和文档。
- **风险与缓解:**
    - **风险：** EBus 事件未定义，我的音频系统无法连接。
    - **缓解：** 这是我与其他 Agent 协商的关键项。我将在我的文档中明确列出我需要的事件，并建议 TechnicalDirectorAgent 将其作为核心 EBus 契约的一部分。
- **验证方式（由 QAAgent 执行）：**
    1.  玩家攻击立方体敌人并命中 -> 控制台打印 `[AUDIO] Attack hit enemy! Damage: [30]`。
    2.  玩家体力不足时按攻击键 -> 控制台打印 `[AUDIO] Player stamina depleted! Attack cancelled.`。
    3.  玩家击败敌人 -> 控制台打印 `[AUDIO] Enemy defeated!`。
    4.  玩家被敌人攻击 -> 控制台打印 `[AUDIO] Player hit! HP: [X]`。
- **下一步执行建议：**
    1.  `TechnicalDirectorAgent` 阅读我的 `audio_event_table.md`，确认 EBus 事件需求。
    2.  `GameplayProgrammerAgent` 开始编写 `AudioControllerComponent`，监听这些事件并产生日志输出。

### 5. 设计文档规范输出

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "定义 M1 原型的音频事件表、混音需求和 EBus 事件依赖。所有听觉反馈在本阶段通过控制台日志实现，为 M2 的真实音频资源替代做好准备。",
    "source_agents": ["AudioAgent"],
    "modules": ["core_loop", "stats_balance"],
    "files": [
      {
        "path": "maf/design/audio/audio_event_table.md",
        "content": "# Audio Event Table (M1 Prototype)\n\n## Overview\nM1 uses console log lines for audio feedback. Real SFX will replace them in M2.\nAll events are triggered by specific EBus notifications.\n\n## EBus Event Dependencies (required by AudioControllerComponent)\n- `OnDamageDealt`: `(EntityId attacker, EntityId target, float damage)`\n- `OnDamageTaken`: `(EntityId target, EntityId attacker, float damage)`\n- `OnStaminaDepleted`: `(EntityId actor)`\n- `OnEnemyDefeated`: `(EntityId enemy)`\n- `OnPlayerStateChanged`: `(PlayerState oldState, PlayerState newState)`  <- used to detect cycle of attack/dodge/idle\n\n## Event to Log Mapping Table\n\n| Event Name | Trigger Condition | Console Log Output | Priority Out of 10 | Future Replacement Trigger Name |\n| :--- | :--- | :--- | :--- | :--- |\n| `PlayerAttack` | PlayerState enters \"Attack\" state | `[AUDIO] Player initiated attack (Stamina: {stamina})` | 7 | `player_attack_01` |\n| `PlayerDodge` | PlayerState enters \"Dodge\" state | `[AUDIO] Player dodged (Stamina: {stamina})` | 8 | `player_dodge_01` |\n| `PlayerHit` | `OnDamageTaken` on Player | `[AUDIO] Player hit! HP: {hp}. Damage: {damage}` | 9 | `player_hit_01` |\n| `AttackHit` | `OnDamageDealt` from Player | `[AUDIO] Attack hit enemy! Damage: {damage}` | 8 | `hit_confirm_01` |\n| `StaminaDepleted` | `OnStaminaDepleted` fired | `[AUDIO] Player stamina depleted! Action cancelled.` | 9 | `stamina_depleted_01` |\n| `EnemyDefeated` | `OnEnemyDefeated` fired | `[AUDIO] Enemy defeated!` | 10 | `enemy_defeat_01` |\n| `WalkStep` | PlayerState is \"Moving\" | `[AUDIO] Footstep` (printed every 0.5s while moving) | 3 | `player_walk_step_01` |\n| `CriticallyLowHP` | Player HP < 30 (triggered on any damage event) | `[AUDIO] Warning: Low health!` (once per new low-HP threshold) | 7 | `player_low_hp_warning` |\n\n## Notes\n- The `AudioControllerComponent` will subscribe to all listed EBus events.\n- On receiving each event, it extracts necessary data from the event payload and writes the log line.\n- Priority 1-3 = background / ambient; 4-6 = minor feedback; 7-10 = critical / combat feedback.\n- For `WalkStep`, the component will use a simple world time timer to avoid spamming logs. The timer resets when the player stops moving.",
        "validation_notes": [
          "TechnicalDirectorAgent MUST include the listed EBus events in its `xxproject_bus.h` for the AudioControllerComponent to compile.",
          "GameplayProgrammerAgent will use this table to implement the AudioControllerComponent.",
          "QAAgent must verify that each listed log line appears in the console during the M1.2 playtest."
        ]
      },
      {
        "path": "maf/design/audio/mixing_requirements.md",
        "content": "# Mixing Requirements (M1 Prototype)\n\n## O3DE Audio Integration Strategy\nFor M1, we will create a lightweight `AudioControllerComponent` (C++ Gem component) that:\n- Has no dependency on O3DE's full Audio System (no ATL, no preload banks).\n- Listens to EBus events directly and writes to console log.\n- Provides an interface (through an EBus or direct function) for future integration with `AudioTriggerComponent`.\n\n## SFX Placeholder Trigger Naming Convention\nAll future SFX triggers will follow the pattern:\n`<actor>_<action>_<variant>`\ne.g.: `player_attack_01`, `enemy_hit_01`, `ui_confirm_01`.\n\nM1 implementation will store these names in a config list within `AudioControllerComponent` but will not play them.\n\n## Dynamic Mix State Concept (M1 placeholder)\nWe define two mix states:\n- `MIX_STATE_GAMEPLAY_NORMAL` (default)\n- `MIX_STATE_BATTLE_ACTIVE` (entered when player is within 5m of an alive enemy cube)\n\nIn M1, these states only change the prefix printed in log lines:\n- Normal: `[AUDIO: NORMAL] Player hit! HP: 70`\n- Battle: `[AUDIO: BATTLE] Player hit! HP: 70`\n\nThis prepares the code path for real mixing logic (e.g., ducking ambient volume) in M2.\n\n## Dependencies on GameDirectorAgent's Core Tenets\n- **Stamina is King**: The `StaminaDepleted` event is assigned Priority 9, the highest non-victory priority, reflecting its gameplay importance.\n- **High Risk Reward**: The `AttackHit` event is Priority 8, ensuring its auditory (log) presence stands out.\n- **Clear Feedback**: All combat events (Hit, Miss, Stun) have clear, one-line log messages with relevant data.\n\n## Summary of Mixing Rules for M1\n1. All audio logs are printed synchronously; no queuing or filtering for M1.\n2. The `CriticallyLowHP` warning is triggered only once per health threshold crossing to avoid log spam.\n3. The `AudioControllerComponent` will NOT be ticked. It is event-driven only.\n4. No spatial audio, no 3D positioning. All feedback is global.",
        "validation_notes": [
          "This doc serves as the technical bridge between the current M1 implementation and the full audio system to be integrated in M2.",
          "GameplayProgrammerAgent should implement the MixState concept (normal/battle) as an enum and update the log prefix accordingly.",
          "The MFCC / audio pipeline agents (not present yet) will read this doc in M2 to understand the legacy structure they need to replace."
        ]
      }
    ],
    "validation_notes": [
      "These documents define the minimal viable audio feedback system for M1. They rely on upstream EBus events (`OnDamageDealt`, `OnStaminaDepleted`, etc.) being defined and implemented by TechnicalDirectorAgent and GameplayProgrammerAgent.",
      "The console log approach ensures QA can verify audio feedback without any external audio files or runtime dependencies.",
      "M2 will provide real SFX assets and replace the `AudioControllerComponent`'s log with actual audio playback."
    ]
  }
}
```

---
本轮 AudioAgent 任务执行完毕。我基于 GameDirectorAgent 的核心理念，定义了 M1 的最小音频反馈系统。我的交付物明确列出了对其他 Agent（特别是 TechnicalDirectorAgent）在 EBus 事件上的依赖，并为未来的音频系统集成预留了清晰的接口和命名规范。无待决问题，等待其他 Agent 产出。
