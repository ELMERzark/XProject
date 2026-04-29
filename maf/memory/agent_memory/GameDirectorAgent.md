## 2026-04-29T12:20:43.501641+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### control-routing

好的，作为 GameDirectorAgent，我已收到 ProducerAgent 的首轮工作流计划。我将定义本项目的核心玩法体验目标、战斗逻辑以及对战体验的验收标准。

---

### 1. 我的目标

我负责定义整个项目的**玩家体验蓝图**。具体到本轮 M1 核心循环，我的目标是：
1.  **定义核心体验 (Core Experience)**：明确玩家在“第三人称立方体Souls-like”中应该感受到的核心乐趣和挑战是什么。
2.  **设定验收标准 (Acceptance Criteria)**：为 M1.1 和 M1.2 设定可量化的玩家体验目标，这些目标将作为其他设计师和程序员工作的“北极星”。
3.  **确认边界与假设**：对 Producer 提出的阻塞性问题作出最终决策，或基于保守假设为团队定调，确保工作流可以推进。

### 2. 当前需求与既有系统/记忆的兼容性

- **判断：无冲突，全新项目。**
- **策略：** 这是项目的“创世纪”阶段。我的设计将定义项目的“初始记忆”，所有后续 Agent 都必须以此为基准。我将指定后续设计必须遵守的核心玩家体验支柱（Core Tenets）。
- **核心契约 (Core Tenets) 定义：**
    1.  **体力即一切 (Stamina is King)**：所有有意义的玩家动作（攻击、闪避）都必须与体力值强绑定。体力不足时的“无力感”是 Souls-like 核心体验的一部分，必须保留。
    2.  **高惩罚，高回报 (High Risk, High Reward)**：玩家做出一个攻击动作，意味着他/她承担了被攻击的风险（因消耗体力无法闪避）。攻击的伤害应足够高，让每一次成功的攻击都感觉有价值。
    3.  **清晰的战斗反馈 (Clear Feedback)**：所有动作的执行（攻击命中、体力耗尽、受到伤害）都必须有明确的、即时的信号反馈。在 M1 阶段，这体现为命中时敌我双方的立方体颜色/材质变化，或者基本的物理位移。
    4.  **最小可行乐趣 (Minimum Viable Fun)**：M1 的目标不是功能齐全，而是要在 5 秒内让一个第一次玩的用户理解“哦，这是个体力管理的动作游戏”。

### 3. 我的交付清单

我将输出以下设计文档，以 `design_doc_spec` JSON 块形式落地。

#### 交付物 1：核心循环设计文档 (`core_loop_design_doc.md`)

- **内容覆盖：**
    - **玩家体验目标 (Player Experience Goals)**：
        - 第一印象：玩家在进入游戏后 3 秒内能理解 WASD 移动、鼠标转视角。
        - 战斗学习：在第一次攻击后，能立刻体会到体力值被消耗。
        - 挑战认知：在第一次因体力耗尽而无法闪避被攻击后，能理解“体力管理是生存关键”。
        - 成就感：在击败第一个立方体敌人时，能感受到“我理解了规则，我赢了”的满足感。
    - **对战逻辑定调 (Combat Logic Tone)**：
        - **攻击判定**：采纳 ProducerAgent 的保守假设，使用玩家立方体前方的**碰撞盒 (Box Shape)** 作为攻击判定范围。这个碰撞盒应比玩家立方体稍大，并位于其前方，模拟“挥砍”的判定区域。
        - **受击反馈**：当攻击碰撞盒击中敌人立方体，敌我双方应产生短暂的“硬直”（stun/stop）。敌人颜色闪烁红色。
        - **击败条件**：敌人生命值归零时，敌人立方体不应直接消失，而是下沉并变为灰色，然后 2 秒后消失（模拟死亡动画和消失）。
    - **M1.2 验收标准 (Acceptance Criteria for 战斗)**：
        1.  玩家攻击命中敌人时，敌人生命值减少 **30** 点，同时玩家体力值减少 **20** 点。
        2.  玩家因体力不足（<20）而按攻击键时，游戏应输出提示（例如，在控制台打印一条消息，为后续UI做准备），**角色不执行任何攻击动作**。
        3.  玩家闪避（空格）消耗体力 **15** 点，体力不足时无法闪避。
        4.  体力值以 **15点/秒** 的速度自动恢复，恢复过程中如果执行攻击或闪避，恢复立即停止。
        5.  敌人生命值归零后，不符合条件的后续攻击将不再对“死亡”的立方体造成伤害。
    - **M1.1 验收标准 (Acceptance Criteria for 移动)**：
        1.  长按 WASD 实现连续移动，移动速度恒定。
        2.  鼠标水平移动控制角色面向（yaw），垂直移动控制摄像机俯仰（pitch），无翻转。
        3.  角色在移动过程中，不受任何朝向惯性或加速/减速影响（简单模拟）。

#### 交付物 2：战斗参数设计 (`combat_params_design.md`)

- **内容覆盖：**
    - **澄清 ProducerAgent 的阻塞性问题**：
        - **Q1 (核心属性)**: 确认采纳保守假设。M1 玩家仅需 `生命值 (HP)`、`体力值 (Stamina)`、`攻击力 (AttackPower, 常量 10)`。敌人的属性只有 `生命值 (HP, 初始 100)`。**无防御力、负重等属性。**
        - **Q2 (输入映射)**: 确认采纳保守假设。WASD+鼠标+左键攻击+空格闪避。**无额外按键需求。**
        - **Q3 (战斗碰撞检测)**: 确认采纳碰撞盒方案。**具体大小：** 一个长宽高为 (2.0, 1.0, 1.0) 的 Box Shape，位于玩家立方体前方 1 米处，持续激活（玩家攻击时不需要额外按键激活它，它随攻击状态存在）。这项决策是**阻塞性的**，因为它直接影响 GameplayProgrammerAgent 的代码实现。
    - **核心数值表**：

| 参数 | 玩家 | 敌人 | 说明 |
| :--- | :--- | :--- | :--- |
| 生命值 (HP) | 100 | 100 | 初始值 |
| 体力值 (Stamina) | 100 | - | 只有玩家需要管理 |
| 攻击力 (Attack) | 10 | - | 常量 |
| 每次攻击消耗体力 | 20 | - | |
| 每次闪避消耗体力 | 15 | - | |
| 体力恢复速度 | 15/秒 | - | 恢复过程中不可动作 |
| 攻击伤害 | 30 | 10 (敌人攻击) | 基于攻击力 10，打三次敌人死；敌人打玩家 3 次死。 |

### 4. 依赖项与执行建议

- **我必须依赖的 Agent**:
    - `GameplayDesignerAgent`: 在收到我的核心循环设计后，其 `player_state_machine_design.md` 必须体现我定义的“体力不足时的阻塞状态”和“受击硬直状态”。
    - `SystemDesignerAgent`: 其 `stats_system_design.md` 必须参考我提供的数值表，并设计出正确的属性存储和恢复逻辑。
    - `CombatDesignerAgent`: 其 `combat_params_design.md` 是我交付物的子集，我需要确保它采纳了我的攻击碰撞盒尺寸假设。
- **依赖 O3DE/MCP 能力**: 无。本轮所有工作流产出都是文档和代码，不需要直接操作 Editor。
- **风险与缓解**:
    - **风险**: 攻击碰撞盒设计可能不够“Souls-like”，过于简单或难以调整。
    - **缓解**: 这是我的核心决策。如果后续 Playtest 反馈证明它不行，在 M2 迭代时可以改为射线检测。当前阶段，简单可工作是第一位的。
- **下一步执行建议**:
    1.  `TechnicalDirectorAgent` 应立即阅读我的 `combat_params_design.md`，特别是关于攻击碰撞盒的假设，并将其纳入 `tech_design_review.md` 和 TypeIds / EBus 定义中。
    2.  `GameplayProgrammerAgent` 应等待 `TechnicalDirectorAgent` 和 `GameplayDesignerAgent` 的产出，然后才开始编写代码。我的设计提供了他的“需求文档”。

---

### 5. 设计文档规范输出 (design_doc_spec)

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "定义 M1 核心循环的玩家体验目标和战斗逻辑设计。包含核心体验柱、验收标准、战斗参数和攻击碰撞盒具体尺寸假设。",
    "source_agents": ["GameDirectorAgent"],
    "modules": ["core_loop", "stats_balance"],
    "files": [
      {
        "path": "maf/design/game_director/core_loop_design_doc.md",
        "content": "# Core Loop Design Doc (M1)\n\n## Player Experience Goals\n- **Immediate Understanding**: player grasps WASD + mouse look within 3s of start.\n- **Stamina Introduction**: First attack clearly consumes stamina (20 pts).\n- **Consequence Learning**: Player connects stamina depletion with inability to dodge/attack after exhausting stamina.\n- **Triumph**: Defeating the gray cube (after 3 successful attacks) gives a sense of \"I mastered the rules\".\n\n## Combat Logic Tone\n- **Hit Detection**: Use a box-shaped collision trigger (2.0 x 1.0 x 1.0) placed 1m in front of the player cube. It is active whenever the player enters the Attack state. This is a **blocking assumption** for programmers.\n- **Hit Reaction**: On hit, both the player and enemy cube briefly stop movement (0.2s stun). Enemy flashes red.\n- **Defeat Flow**: When enemy HP reaches 0, the enemy cube sinks (Y decreases by 0.5) and fades to gray over 2s, then is deactivated.\n\n## M1.2 Acceptance Criteria (Combat)\n1. Player attack reduces enemy HP by 30 and its own Stamina by 20.\n2. If Stamina < 20, pressing attack key logs a message to console but does NOT execute the attack.\n3. Dodge consumes 15 Stamina; if Stamina < 15, dodge is ignored.\n4. Stamina regens at 15/s when not actively attacking or dodging. Regeneration stops for 0.5s after any action.\n5. A killed enemy cube is immune to further damage.\n\n## M1.1 Acceptance Criteria (Movement)\n1. WASD provides continuous movement at constant speed.\n2. Mouse X controls yaw (heading), mouse Y controls pitch. No roll.\n3. No inertia or acceleration, stop and start are instant.\n\n## Core Tenets for All Designers\n- **Stamina is King**: Every meaningful verb costs stamina.\n- **High Risk Reward**: Attack commits the player; the damage must feel impactful.\n- **Clear Feedback**: Hit/stamina depletion must be instantly communicated (color, console log, or UI placeholder).",
        "validation_notes": [
          "GameplayDesignerAgent must model the \"stamina-depleted-can't-act\" state as an explicit blocking condition in the player state machine.",
          "SystemDesignerAgent must derive the Stamina regen rate and regen pause mechanic from this doc.",
          "QAAgent will use the Acceptance Criteria to write test cases for M1.2."
        ]
      },
      {
        "path": "maf/design/game_director/combat_params_design.md",
        "content": "# Combat Parameters Design Doc (M1)\n\n## Key Decisions on ProducerAgent Blocking Questions\n- **Attributes (Q1)**: Player only needs HP, Stamina, AttackPower(10). Enemy only needs HP(100). No defense, weight.\n- **Input Mapping (Q2)**: WASD + Mouse + Left Click (Attack) + Space (Dodge). No other keys.\n- **Hit Detection (Q3)**: Box Collider. Size: (2.0m, 1.0m, 1.0m). Offset: 1.0m in front of player cube. Always active during attack state.\n\n## Core Numeric Table (M1.2)\n\n| Parameter | Player | Enemy | Note |\n| :--- | :--- | :--- | :--- |\n| Initial HP | 100 | 100 | |\n| Initial Stamina | 100 | - | |\n| Attack Power | 10 (constant) | 10 (constant) | |\n| Attack Stamina Cost | 20 | - | |\n| Dodge Stamina Cost | 15 | - | |\n| Stamina Regeneration Rate | 15/s | - | Auto. Pauses for 0.5s after action. |\n| Damage Per Hit | 30 | 10 | Player: 3 hit kill. Enemy: 10 hit kill (for next milestone). |",
        "validation_notes": [
          "TechnicalDirectorAgent must design EBus events (e.g., OnStaminaDepleted, OnHPDamaged) around these values.",
          "CombatDesignerAgent must directly reference the hit detection box size and offset in its design."
        ]
      }
    ],
    "validation_notes": [
      "These two docs define the Game Director's intent for M1. All subsequent design and code agents must treat these as the authoritative source for player experience goals, combat flow, and core numeric tuning values.",
      "The blocking assumptions regarding hit detection (box size 2x1x1) and attribute list (only HP, Stamina, Attack) are now resolved and must be adopted by TechnicalDirector and Programmers without change for this milestone."
    ]
  }
}
```

---

本轮任务执行完毕，无待决问题，等待其他 Agent 产出。
