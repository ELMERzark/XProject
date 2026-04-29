## 总结计划

好的，ProducerAgent 收到。根据所有 Agent 的输入和动态模块计划，我已整合出这份首轮可执行计划。

---

### XXProject - M1.5 首轮可执行计划

**文档版本**: 1.0
**制定者**: ProducerAgent
**生效日期**: 立即

---

### 1. 当前任务和已有项目记忆的兼容结论

**结论：高度兼容，方向性调整。** 现有 M1 项目记忆（包括 `CombatBus`、`PlayerControllerComponent`、性能基线、自动化测试框架、资产目录）为新需求提供了坚实的技术和流程骨架。新任务（第三人称 Soulslike）与 M1 原型在核心玩法循环上高度一致。

**调整点**:
- **调性**：从抽象的“无尽演算场”转向具象的“灰烬立方体”黑暗奇幻 Soulslike。底层代码契约不变，所有艺术和叙事设计将服务于新的调性。
- **主角**：主角仍然是 Cube，但被赋予“灰烬立方体”的身份，使用灰色材质。
- **核心动词**：在攻击基础上，明确加入**闪避**（带无敌帧）作为 M1.5 的核心玩法元素，以体现 Soulslike 特征。

**总原则**：本次原型任务是 **M1.5**，是 M1 的增强与方向确认，而非推翻重来。

---

### 2. 原型一句话定义

**M1.5 原型**将创建一个可玩的第三人称 Soulslike 战斗循环：玩家控制一个“灰烬立方体”在一个封闭的“灰烬竞技场”内，通过管理耐力值来执行攻击和闪避，以摧毁一个静态目标。

---

### 3. 工作流阶段（按顺序）

| 阶段 | 名称 | 核心目标 |
| :--- | :--- | :--- |
| **M1.5.1** | **核心框架搭建与代码编译** | 所有核心 C++ 组件完成设计、编码并通过 `cmake --build` 编译。此阶段是后续所有工作的**硬阻塞**。 |
| **M1.5.2** | **可玩战斗循环集成与内部验证** | 完成代码、场景和资产的集成。玩家可在 Editor PIE 模式下运行核心循环。 |
| **M1.5.3** | **性能基线建立与发布候选** | 建立并验证 M1.5 原型的性能基线，归档发布候选版本。 |

---

### 4. 每个阶段的责任 Agent、输入、输出、验收标准

#### 阶段 M1.5.1: 核心框架搭建与代码编译

| 项目 | 内容 |
| :--- | :--- |
| **责任 Agent** | **设计**: `GameDirectorAgent`, `GameplayDesignerAgent`, `SystemDesignerAgent`, `BalanceAgent` (提供初始占位数值)<br>**代码**: `GameplayProgrammerAgent`, `EngineIntegrationAgent`<br>**基建**: `DevOpsAgent` (确保 CI 构建能力) |
| **输入** | 1. `GameExperienceGoal.md` (GameDirectorAgent)<br>2. `VisualStyleGuide_M1.5.md` (CreativeDirectorAgent)<br>3. M1 阶段已有的 `SystemBusContract.md`, `CombatBus` 相关代码 |
| **输出** | 1. **设计文档**: 更新后的 `SystemBusContract.md` (包含 `SoulsCombatBus` 契约), 详细设计文档 `PlayerController_Soulslike_Design.md`<br>2. **C++ 源码**: `SoulsCharacterController.cpp/.h`, `StaminaComponent.cpp/.h`, `ComboAttackComponent.cpp/.h` (或增强现有组件)<br>3. **构建产物**: 所有代 码**编译通过**，无链接错误 |
| **验收标准** | 1. 所有新 C++ 组件代码已编写完毕，并通过 `cmake --build` 编译。<br>2. `SoulsCombatBus` 的 EBus 契约已定义，且与原 `CombatBus` 兼容。<br>3. CI 构建流程已更新，能够编译新代码。 |

#### 阶段 M1.5.2: 可玩战斗循环集成与内部验证

| 项目 | 内容 |
| :--- | :--- |
| **责任 Agent** | **设计/创意**: `GameDirectorAgent`, `CreativeDirectorAgent` (提供创意审查)<br>**代码/资产**: `GameplayProgrammerAgent`, `LevelDesignerAgent`, `EnvironmentArtAgent`, `VFXAgent`, `AudioAgent` (提供基础资源), `EditorToolsAgent`<br>**测试**: `QAAgent`, `AutomationTestAgent` |
| **输入** | 1. M1.5.1 编译通过的代码。<br>2. `VisualStyleGuide_M1.5.md` (CreativeDirectorAgent)<br>3. `Narrative_Atmosphere_M1.5.md` (CreativeDirectorAgent) |
| **输出** | 1. **场景/预制体**: `Soulslike_Arena.prefab` (包含地面、墙壁、灯光), `Player_Cube.prefab` (应用了 `Cinder_Cube_Material`), `Target_Stake.prefab`<br>2. **VFX**: `Hit_Spark_VFX` (命中火花), `Dodge_Afterimage_VFX` (闪避残影)<br>3. **基础音效**: 攻击命中、闪避、移动的简单音效<br>4. **自动化测试**: `GameplaySmokeTest.cpp` 编写并在本地编译, 确认基本功能。<br>5. **集成状态**: 在 Editor PIE 模式下可完整运行“移动-攻击-闪避-耐力管理”循环。 |
| **验收标准** | 1. **核心循环可达**: QA 可在 Editor PIE 模式下，控制 Cube 进行移动、攻击、闪避，并成功摧毁木桩。<br>2. **反馈符合设计**: 命中时有视觉（火花）和听觉（音效）反馈；闪避时有残影；耐力耗尽时有视觉提示。<br>3. **创意审查**: `CreativeDirectorAgent` 确认最终效果符合 `VisualStyleGuide`。 |

#### 阶段 M1.5.3: 性能基线建立与发布候选

| 项目 | 内容 |
| :--- | :--- |
| **责任 Agent** | **测试/分析**: `PerformanceAgent`, `TelemetryAgent`, `QAAgent`<br>**基建**: `DevOpsAgent`, `BuildMasterAgent` |
| **输入** | 1. M1.5.2 可运行的构建产物。<br>2. M1 阶段的 `perf_budget_config.yaml` 和 `PerformanceBaseline_M1.md` |
| **输出** | 1. **性能报告**: `PerformanceBaseline_M1.5.md` (填充 FPS, 攻击延迟, 内存占用等实际数据)<br>2. **自动化测试报告**: `GameplaySmokeTest` 在 CI 中通过。<br>3. **发布候选**: 构建产物（可执行文件、依赖库）被归档为一个 RC 版本。 |
| **验收标准** | 1. 所有性能指标（FPS > 60, 攻击延迟 < 50ms, 内存 < 1.5GB）符合预算。<br>2. `GameplaySmokeTest` 在 CI 上 100% 通过。<br>3. 发布候选版 本已归档，可供演示或外部测试。 |

---

### 5. MCP/O3DE Editor 后续可执行动作清单 (全部 `needs approval`)

1.  **`o3de_codegen_spec`**: **GameplayProgrammerAgent** 提交新 C++ 组件代码（`SoulsCharacterController`, `StaminaComponent`, `ComboAttackComponent`）的 `o3de_codegen_spec`，请求在 `XXProject/Code/Source/` 下创建源文件，并更新 `CMakeLists.txt`。
2.  **`editor_action_spec`**: **LevelDesignerAgent** 提交 `editor_action_spec`，请求在 O3DE Editor 中创建 `Soulslike_Arena.prefab` 场景文件，包含地形 、灯光、`Player_Cube` 和 `Target_Stake` 实体，并为他们挂载必要的组件（如 `Mesh`, `PhysX Collider`, `Script`）。
3.  **`o3de_codegen_spec`**: **AutomationTestAgent** 提交 `o3de_codegen_spec`，请求创建 `GameplaySmokeTest.cpp`，并更新 `CMakeLists.txt`。
4.  **`editor_action_spec`**: **EnvironmentArtAgent** 提交 `editor_action_spec`，请求在 Editor 中创建 `Cinder_Cube_Material`，`Stake_Material`，`Arena_Floor_Material` 等材质资产。
5.  **`editor_action_spec`**: **VFXAgent** 提交 `editor_action_spec`，请求在 Editor 中创建 `Hit_Spark_VFX` 和 `Dodge_Afterimage_VFX` 粒子效果预制体。
6.  **`o3de_codegen_spec`**: **DevOpsAgent** 提交 `o3de_codegen_spec`，请求修改 `.github/workflows/XXProject.CI.yml` 以包含 M1.5 的构建和测试阶段。

---

### 6. 工程侧 EBus 契约治理点

为确保系统兼容性，我必须明确定义以下 EBus 契约。

1.  **`SoulsCombatBus` (新总线)**:
    -   **目的**: 扩展现有 `CombatBus`，承载 Soulslike 特有的事件。
    -   **事件 (Event)**:
        -   `OnPlayerEvaded(const AZ::Vector3& evadeDirection)`: 当玩家成功执行闪避时触发。
        -   `OnDodgeRequest(float staminaCost, float invincibilityDuration)`: 由输入层触发，通知 `StaminaComponent` 和 `PlayerControllerComponent` 执 行闪避。
        -   `OnStaminaChanged(float currentStamina, float maxStamina)`: 当耐力值变化时触发，用于驱动视觉反馈。
        -   `OnStaminaExhausted()`: 当耐力耗尽时触发，用于触发特定反馈（如屏幕边缘闪烁）。
    -   **治理规则**:
        -   **不可删除 `CombatBus`**。`CombatBus` 负责基础攻击/命中逻辑，`SoulsCombatBus` 负责扩展战术逻辑。
        -   **命名规范**: 所有新增总线、事件、函数名必须遵循 `CamelCase` 和 `m_` 前缀的既有规范。
        -   **数据契约**: `SoulsPlayerData` 必须作为 `PlayerData` 的子结构体或作为其扩展，包含 `stamina`, `maxStamina`, `dodgeStaminaCost`, `attackStaminaCost` 等字段。

2.  **`CombatBus` (现有) - 扩展**:
    -   **事件 (Event)**: `OnAttackHit(const AttackHitParams&)` 必须重载以包含 `AttackType` 枚举（如 `ATTACK_LIGHT`, `ATTACK_HEAVY`），以便创意系统提 供不同反馈。

**所有权**: `SystemDesignerAgent` 负责 `SystemBusContract.md` 的编写与维护。所有新增/修改的 EBus 契约必须在其文档中记录。

---

### 7. 首轮建议先做的 5-10 个任务

按优先级排序，对应 M1.5.1 阶段。

1.  **GameDirectorAgent** 最终输出 `GameExperienceGoal.md`。
2.  **CreativeDirectorAgent** 最终输出 `VisualStyleGuide_M1.5.md` 和 `Narrative_Atmosphere_M1.5.md`。
3.  **SystemDesignerAgent** 基于上述文档和既有系统，输出更新后的 `SystemBusContract.md`，明确 `SoulsCombatBus` 和 `CombatBus` 扩展的契约。
4.  **GameplayDesginerAgent** 根据 `GameExperienceGoal.md` 和 `SystemBusContract.md`，设计 `SoulsCharacterController`、`StaminaComponent`、`ComboAttackComponent` 的详细逻辑。
5.  **BalanceAgent** 为耐力系统提供初始占位数值（如耐力上限100，攻击消耗15，闪避消耗25，回复速率20/秒）。
6.  **GameplayProgrammerAgent** 开始编写并提交 `SoulsCharacterController`, `StaminaComponent`, `ComboAttackComponent` 的 C++ 代码。
7.  **DevOpsAgent** 确认 CI 构建流水线就绪，能够编译新代码。
8.  **EngineIntegrationAgent** 确保 `CMakeLists.txt` 正确包含新组件。

---

### 8. 本轮需要写入长期记忆的系统决策

以下决策将被固化到项目长期记忆中，作为未来所有设计和开发工作的约束。

| ID | 决策 | 原因 |
| :-- | :--- | :--- |
| **D-001** | **M1.5 命名**：此原型被正式命名为“M1.5”，代表 M1 的增强与方向确认。 | 避免与 M1 混淆，明确其阶段和目标。 |
| **D-002** | **EBus 扩展**：现有 `CombatBus` 不被删除，而是通过新增 `SoulsCombatBus` 进行扩展。 | 保护既有 M1 代码资产，同时满足 Soulslike 特有需求。 |
| **D-003** | **玩家状态**：使用 **基于事件的状态标志** (`isAttacking`, `isDodging`, `isStaminaExhausted`) 代替复杂状态机。 | 实现简单，易于调试，与事件驱动模型契合，适合 M1.5 的简单战斗逻辑。 |
| **D-004** | **闪避实现**：采用 **类型 C (无碰撞 + 无敌帧)**，无敌帧时长为 **0.3秒**。 | 最符合 Soulslike 玩家预期，且实现复杂度适中。 |
| **D-005** | **视觉风格**：采用 **“灰烬立方体”** 黑暗奇幻风格，克制使用灰色，使用爆裂的火花作为强调色。 | 提供一个情感上可信的视觉体验，与 Soulslike 调性匹配。 |
| **D-006** | **M1.5 无叙事内容**：绝对不添加任务、对话或故事线。 | 聚焦于验证核心战斗循环和手感，避免范围蔓延。 |
| **D-007** | **无 UI**：M1.5 不包含 HUD 或菜单。所有反馈（如耐力状态）通过角色行为和环境 VFX 传达。 | 考验核心设计在不依赖 UI 的情况下能否传达游戏信 息。 |

---

### 9. 仍需用户回答的问题

根据“询问深度：basic”原则，我仅提出 3 个真正阻塞执行的澄清问题。

**问题 1 (阻塞): 核心调性最终确认**
-   **问题**: 我们是否完全以 **“第三人称 Soulslike”** 作为唯一的设计和开发目标？即，是否完全放弃“无尽演算场”作为主要叙事背景，而将其降级为隐藏背景元素？
-   **背景**: `CreativeDirectorAgent` 和 `GameDirectorAgent` 都已假设此方向。我需要用户最终确认，以便冻结所有创意设计。

**问题 2 (阻塞): 闪避的无敌帧参数确认**
-   **问题**: 您是否同意 `SoulsCharacterController` 采用 **0.3秒** 的无敌帧时长？
-   **背景**: `GameDirectorAgent` 建议该数值。如果后续有调整，可以修正。但我需要在 M1.5.1 设计确定时使用一个具体数值。

**问题 3 (阻塞): “灰烬立方体”主角视觉风格确认**
-   **问题**: 您是否同意使用灰色、不旋转、默认胶囊碰撞体的 Cube 作为主角，并命名为“灰烬立方体”？
-   **背景**: `CreativeDirectorAgent` 已为此提供完整风格指南。视觉一致性很重要，需要您最终拍板。

---

### 10. 上游 Agent 的 `o3de_codegen_spec` 汇总

本轮没有 Agent 输出 `o3de_codegen_spec` 的最终 JSON 格式。所有设计输出均为 Markdown 文档。未来 `GameplayProgrammerAgent` 和 `AutomationTestAgent` 将负责生成并提交此格式的代码生成请求。

### 11. 上游 Agent 的 `editor_action_spec` 汇总

本轮没有 Agent 输出 `editor_action_spec` 的最终 JSON。未来 `LevelDesignerAgent`, `EnvironmentArtAgent`, `VFXAgent` 将在 `M1.5.2` 阶段生成并提交此格式 的编辑器操作请求。

---

### 12. 模块级交付矩阵

| 模块 | 阶段 | 设计 Agent | 代码输出 Agent | 依赖 | 是否具备 Codegen Spec |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `core_loop` | M1.5 | `GameplayDesignerAgent`, `SystemDesignerAgent` | `GameplayProgrammerAgent`, `EngineIntegrationAgent` | 无 | 否 |
| `stats_balance` | M1.5 | `SystemDesignerAgent`, `BalanceAgent` | `GameplayProgrammerAgent`, `EngineIntegrationAgent` | `core_loop` | 否 |
| `combat_skills` | **M2** | `CombatDesignerAgent`, `BalanceAgent` | `GameplayProgrammerAgent` | `core_loop` | 否 |
| `enemy_ai` | **M3** | `CombatDesignerAgent`, `LevelDesignerAgent` | `AIProgrammerAgent` | `core_loop`, `combat_skills` | 否 |
| `level_world` | M1.5 | `LevelDesignerAgent` | `EditorToolsAgent` | `core_loop` | 否 |
| `inventory_items` | **M3** | `SystemDesignerAgent`, `BalanceAgent` | `GameplayProgrammerAgent` | `core_loop` | 否 |
| `weapons` | **M2** | `CombatDesignerAgent`, `SystemDesignerAgent` | `GameplayProgrammerAgent` | `stats_balance` | 否 |
| `avatar_character` | **M2** | `GameplayDesignerAgent`, `SystemDesignerAgent` | `GameplayProgrammerAgent` | `core_loop` | 否 |
| `narrative_dialogue` | **M4** | `NarrativeDesignerAgent` | `ScriptingAgent` | `core_loop` | 否 |
| `ui_hud` | **M3** | `UXDesignerAgent`, `SystemDesignerAgent` | `ScriptingAgent` | `core_loop` | 否 |
| `feedback_audio_vfx` | **M2** | `CreativeDirectorAgent`, `CombatDesignerAgent` | `ScriptingAgent` | `combat_skills` | 否 |
| `quest_progress` | **M4** | `NarrativeDesignerAgent`, `GameplayDesignerAgent` | `GameplayProgrammerAgent` | `narrative_dialogue`, `inventory_items` | 否 |
| `save_persistence` | **M4** | `SystemDesignerAgent`, `TechnicalDirectorAgent` | `GameplayProgrammerAgent` | `core_loop` | 否 |

---

### 13. Editor MCP 操作重要提醒

**Editor MCP 场景/Entity 阶段（即 `editor_action_spec` 的创建场景、实体、预制体操作）必须等待以下条件全部满足后才能执行：**

1.  **M1.5.1 阶段完成**：所有新 C++ 组件代码（`SoulsCharacterController`, `StaminaComponent` 等）已编译通过，并生成对应的模块和头文件。
2.  **Editor 成功编译**：最新的代码版本已在本地或 CI 上成功编译并启动 Editor。
3.  **相关 Gem 已启用**：任何新引入的 Gem（如 `LyShine` - 当前 M1.5 不使用）必须在 Editor 的项目设置中启用。

**违反此规则的风险**：在代码未就绪的 Editor 中创建 `editor_action_spec`，会导致**运行时崩溃**或组件无法识别，必须先执行一次干净的代码编译 + Editor 启 动。因此，`editor_action_spec` 的所有执行请求必须明确标注其编辑器构建版本，并在请求中附带“编辑器已编译就绪”的确认。

---

**本轮输出结束。ProducerAgent 将暂停，等待用户对 3 个阻塞问题的回答，之后我将立即启动 M1.5.1 的详细分解与分配。**

## 各 Agent 执行输出

### intake / ProducerAgent

好的，ProducerAgent 已就位。我正在分析这个“第三人称Soulslike单机动作游戏”原型大需求，并结合既有项目记忆进行规划。

---

### 1. 当前任务和既有项目记忆的关系

**核心发现：高度兼容，但需要方向性调整。**

既有项目记忆为“XXProject”构建了一个非常坚实的技术和流程骨架，包括：
- **项目结构**: 资产目录、CMakeLists、CI/CD 配置。
- **核心玩法循环**: 基于 `CombatBus` 的攻击/命中/冷却系统，以及 `PlayerControllerComponent`。
- **性能与质量基线**: 详细的性能预算（FPS、延迟、内存）和自动化测试框架。
- **“无尽演算场”叙事**: 为最终产品提供了独特的赛博朋克/演算世界观的叙事钩子。
- **明确的依赖关系**: 各 Agent 之间的工作流、阻塞点和接口定义清晰。

**当前任务与此记忆的关系是：**
- **兼容性 90%**: 既有记忆中的M1原型（立方体攻击木桩）可以无缝作为新游戏“战斗手感验证”的最小原型。`CombatBus`、`AttackComponent`、耐力系统、冷却系统、混合空间动画等设计方案与Soulslike游戏核心机制高度吻合。
- **需要调整的 10%**:
    1.  **游戏身份**: 从“无尽演算场”的抽象测试调整为“第三人称Soulslike”的具体游戏。叙事和美术方向需要重新定位，但底层机制不需要改变。
    2.  **主角和场景**: 从“测试立方体”调整为“可扮演的角色立方体/胶囊体”，从“测试场地”调整为“战斗竞技场或小型关卡”。这主要由 `LevelDesignerAgent` 和 `CharacterArtAgent`（未来）负责，不影响核心代码。
    3.  **战斗系统焦点**: Soulslike 强调“时机、耐力管理、硬直、韧性”。既有代码的“攻击木桩”是基础，但需要快速加入“闪避”和“格挡”作为M1核心动词，以体现Soulslike特征。

**结论：** 本次原型任务是“XXProject”的 **M1.5**，核心是复用并扩展M1的工程成果，快速构建一个可玩的Soulslike战斗基础版本。

---

### 2. 原型目标和非目标

| 项目 | 内容 |
| :--- | :--- |
| **原型目标 (M1.5 必须完成)** | 1. **核心战斗循环**: 玩家立方体可以在一个封闭竞技场内，对一个静态目标（木桩/立柱）执行攻击，并消耗/回复耐力。 |
| | 2. **玩家基本控制**: 第三人称视角跟随、移动、翻滚闪避。 |
| | 3. **基础反馈**: 命中目标时有视觉反馈（目标颜色闪烁，若可能则加入简单受击动画/位移）和听觉反馈（命中音效）。 |
| | 4. **单机关卡**: 一个可加载的、有基础光照和地形的竞技场场景。 |
| | 5. **跨模块集成**: C++ 代码、场景、资产、构建配置能协同工作，在Editor PIE模式下可运行。 |
| | 6. **性能基线**: 在M1.3基线基础上，确认Soulslike原型在目标硬件上的帧率和内存占用是否符合预期（>60fps, <1.5GB内存）。 |
| **原型非目标 (M1.5 绝对不做)** | 1. **任何UI系统**: 血条、耐力条、菜单、图标等。 |
| | 2. **敌人AI**: 目标无AI，不会攻击或移动。 |
| | 3. **复杂的武器/技能系统**: 只有一种基础攻击（轻击）和闪避。 |
| | 4. **角色自定义、装备、道具系统**。 |
| | 5. **动画系统**: 使用引擎默认的简单位移/旋转模拟，不引入骨骼动画。 |
| | 6. **粒子/复杂VFX**: 除命中闪白外，无其他特效。 |
| | 7. **网络/多人功能**。 |

---

### 3. 3个以内的首轮里程碑

我将 **M1.5** 拆解为3个连贯、可验证的子里程碑：

| 里程碑 | 名称 | 核心目标 | 产出物与验证方式 |
| :--- | :--- | :--- | :--- |
| **M1.5.1** | **Soulslike核心框架搭建与代码编译** | 所有核心 C++ 组件（`SoulsCharacterController`，`StaminaComponent`，`ComboAttackComponent`）完成设计、编码，并通过`cmake --build`编译。**这是所有后续工作的硬阻塞。** | *   `SystemBusContract.md` (更新)`SoulsCharacterController`接口定义。<br>*   C++ 代码编译通过，无链接错误。<br>*   基础的`Player_Cube`和`Target_Stake`预制体存在。 |
| **M1.5.2** | **可玩战斗循环集成与内部验证** | 完成所有代码、场景和资产的集成。玩家可以在Editor PIE模式下控制立方体，攻击一个静态目标，命中后有反馈，耐力系统正常工作。 | *   完整的集成场景 `Soulslike_Arena.prefab`。<br>*   内部QA/开发团队在Editor PIE模式下运行，确认核心循环可达。<br>*   CI 构建通过。 |
| **M1.5.3** | **性能基线建立与发布候选** | 制定并验证M1.5原型的性能基线。确认所有性能指标在预算内，归档发布候选版本。 | *   `PerformanceBaseline_M1.5.md` (填充实际FPS, 延迟, 内存)。<br>*   自动化测试套件 `M1_5_SmokeTest` 通过。<br>*   构建产物归档为一个可发布的候选版本。 |

---

### 4. Agent 分工路由表

基于动态模块计划，我将核心 Agent 分配到各个里程碑和任务中：

| 模块/任务 | 设计负责人 | 代码/实现负责人 | 验证/集成/基建负责人 | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| **核心循环与玩家动词 (core_loop)** | `GameplayDesignerAgent`, `SystemDesignerAgent` | `GameplayProgrammerAgent`, `EngineIntegrationAgent` | `DevOpsAgent`, `AutomationTestAgent` | 定义闪避、攻击、移动的输入和逻辑。 |
| **属性与平衡 (stats_balance)** | `BalanceAgent`, `SystemDesignerAgent` | `GameplayProgrammerAgent` | `PerformanceAgent` | 定义耐力消耗、攻击伤害、冷却时间。 |
| **战斗技能 (combat_skills)** | `CombatDesignerAgent`, `GameplayDesignerAgent` | `GameplayProgrammerAgent` | `QAAgent` | 实现基础攻击连段逻辑。 |
| **关卡与场景 (level_world)** | `LevelDesignerAgent` | `EditorToolsAgent` | `EnvironmentArtAgent`, `LightingAgent` | 创建 `Soulslike_Arena.prefab`。 |
| **反馈 (feedback_audio_vfx)** | `CreativeDirectorAgent`, `CombatDesignerAgent` | `ScriptingAgent` | `AudioAgent`, `VFXAgent` | 实现命中的闪光反馈和 简单命中音效。 |
| **叙事 (narrative_dialogue)** | **`NarrativeDesignerAgent` (跳过/后置)** | **N/A** | **N/A** | M1.5无叙事需求。其产出物 (`Narrative_M1_Contextualization.md`) 已存档，未来M4阶段使用。 |
| **UI (ui_hud)** | **`UXDesignerAgent`, `UIArtAgent` (跳过/后置)** | **N/A** | **N/A** | M1.5无UI需求。其资产计划已存档。 |
| **角色 (avatar_character)** | `GameplayDesignerAgent`, `SystemDesignerAgent` | `GameplayProgrammerAgent` | `EditorToolsAgent` | 主角仍为Cube (M2时更换为正式模型)。 |
| **角色美术/环境美术** | `CharacterArtAgent`, `EnvironmentArtAgent`| `EditorToolsAgent` | `LightingAgent` | 制作基础的环境资产和灯光。 |
| **敌人AI (enemy_ai)** | **`AIProgrammerAgent` (跳过/后置)** | **N/A** | **N/A** | M1.5无AI。 |
| **物品/武器 (inventory_items / weapons)** | **`CombatDesignerAgent` (后置)** | **N/A** | **N/A** | M1.5无复杂武器。 |
| **整体整合与构建** | `BuildMasterAgent` | `DevOpsAgent` | `EngineIntegrationAgent` | 确保CI/CD流水线就绪。 |
| **质量与测试** | `AutomationTestAgent`, `QAAgent` | `TelemetryAgent` | `PerformanceAgent` | 定义并执行自动化测试和性能监控。 |

---

### 5. 产出物与 MCP 操作划分

| 产出物类型 | 包含内容 | 当前操作/未来MCP |
| :--- | :--- | :--- |
| **纯设计/计划文档** | `SystemBusContract.md`, `AutoTestPlan.md`, `PerformanceBaseline_M1.5.md` (初始占位), 所有设计文档、接口规范等。 | **仅限文本编辑/文件系统操作。** 无需MCP。 |
| **C++ 代码** | `SoulsCharacterController.cpp`, `StaminaComponent.cpp`, `ComboAttackComponent.cpp` 及其头文件。 | **当前: 设计草案。未来M1.5.1: 需要MCP操作** (`o3de_codegen_spec` -> 创建/修改源文件 -> 请求审批进行编译)。 |
| **场景/预制体** | `Soulslike_Arena.prefab`, `Player_Cube.prefab`, `Target_Stake.prefab`。 | **未来M1.5.2: 需要MCP操作** (在O3DE Editor中创建实体、配置组件、保存预制体)。此为高风险编辑操作，需审批。 |
| **配置文件** | `CMakeLists.txt`, `ci_config.yaml`, `perf_budget_config.yaml`。 | **当前: 设计草案。未来集成: 需要MCP操作** (修改项目文件)。 |
| **CI/CD 配置** | `.github/workflows/XXProject.CI.yml`。 | **未来: 需要MCP操作** (创建/修改GitHub Actions配置文件。需要审批)。 |
| **测试代码** | `GameplaySmokeTest.cpp` (用于CI)。 | **未来M1.5.3: 需要MCP操作** (创建/修改测试源文件和CMakeLists.txt。需要审批)。 |
| **构建/报告** | 建筑日志、性能数据报告、自动化测试报告。 | **非MCP操作。** 由CI或手动运行产生。 |

---

### 6. 高风险项与待确认问题

为了遵守“询问深度：basic”，我仅提出3个真正阻塞执行的核心问题。这些问题是我制定M1.5.1详细计划前，必须由人类确认的。

**问题 1 (阻塞): 游戏核心调性的最终确认？**
- **背景**: 既有记忆暗示了一个“无尽演算场”的抽象、数据向风格。但新任务要求“第三人称Soulslike”。这会产生以下具体冲突：
    - **碰撞体**: Soulslike需要精确的碰撞和受击判定盒（Capsule/Bounding Box），而“演算场”可能用简单球体。
    - **移动**: Soulslike使用“行走-跑步”混合移动，而“演算场”可能是无重力滑动。
    - **视觉反馈**: Soulslike强调“硬直帧、霸体、弹反”等，而原计划只是“材质颜色变化”。
- **我的假设**: 我假设以 **“Soulslike”** 为最高优先级。所有代码、物理、设计都将围绕此展开。原有的“演算场”叙事将被降级为背景故事彩蛋，不影响游戏性 。
- **需要您确认**: **是否同意我的假设？即，我们是否完全以“第三人称Soulslike”作为唯一的设计和开发目标？** 如果“是”，我将立即开始为此进行代码模块设计。

**问题 2 (阻塞): 主角控制模型定性？**
- **背景**: 没有正式模型时，我们使用Cube。但Cube的碰撞模型和视觉表现对游戏手感影响巨大。Cube是否需要旋转来模拟“面向”？Cube是否需要改变颜色来代表不同的“角色状态”？
- **保守假设**: 我假设主角Cube在M1.5阶段是一个**灰色、不旋转、使用默认Capsule碰撞体**的实体。玩家的“面向”由摄像机方向决定。这可以实现最基本的第三人 称移动和闪避。
- **需要您确认**: **是否接受这个保守假设？** (如果接受，我可以立即开始 `SoulsCharacterController` 的设计，它将以Capsule碰撞体为基础)。

**问题 3 (阻塞/高优先级): 闪避的机制实现细节？**
- **背景**: 闪避是Soulslike的核心动词。但实现方式有多种：
    - **类型A (无碰撞)**: 闪避过程中，玩家与所有物理对象无碰撞。
    - **类型B (不可选中)**: 闪避过程中，玩家无法被攻击选中。
    - **类型C (无碰撞+无敌帧)**: 结合A和B，有短暂的无敌时间。
    - **类型D (快速位移)**: 仅进行快速位移，但碰撞和受击判定依然存在。
- **我的建议**: 我建议采用 **类型C (无碰撞+无敌帧)**。这最符合玩家对Soulslike的普遍期待，且实现复杂度适中。无敌帧长度为0.3秒（18帧在60fps下）。
- **需要您确认**: **是否同意采用类型C？如果同意，无敌帧时长0.3秒是否合理？**

**我的输出结束。** 以上三个问题直接关系到M1.5.1的设计和编码能否启动。等待您的回复后，我将立即启动所有Agent并进行详细拆解。

### control-routing / GameDirectorAgent

好的，GameDirectorAgent 已就位。

根据 ProducerAgent 的初始拆解和项目长期记忆，我对当前原型任务的理解和规划如下。

---

### 1. 我理解的目标

**核心游戏体验目标**: 在 M1.5 阶段，创建一个可玩的第三人称 Soulslike 战斗原型，其核心体验是“基于耐力管理的、有节奏的攻击与闪避循环”。玩家必须管理有 限的耐力资源，在攻击与闪避之间做出决策，而不是无脑连击。

**验收标准 (对 Producer 计划的增强)**:
- **玩家角色 (Cube)** 必须能够执行以下动作：
    - **移动**: 基于摄像机方向的第三人称移动。
    - **攻击**: 一个需要消耗耐力、有前摇动作的轻击。
    - **闪避**: 一个消耗耐力、提供短暂无敌帧的翻滚。
- **目标 (Stake)** 必须对攻击有明确的视觉反馈（如颜色闪烁或小幅度后退）。
- **耐力系统** 必须对玩家行为产生可感知的约束：
    - 耐力必须缓慢自然回复。
    - 耐力耗尽时，玩家无法攻击或闪避。
    - 耐力不足时尝试攻击/闪避，应产生视觉或听觉上的“失败”反馈（如一个红色闪光或一个沉闷的音效）。
- **场景 (Arena)** 必须提供一个清晰的战斗空间，有基础的天空盒、地面和灯光，以支持视觉验证。

### 2. 当前需求如何兼容已有系统

核心原则：**尽量复用、少量扩展**。我不会重写 `CombatBus` 或 `PlayerControllerComponent`，而是基于它们进行扩展，以满足 Soulslike 的需求。

#### 2.1 与 `core_loop` 模块的兼容

-   **复用**: `CombatBus` 是完美的起点。我将为其添加新的事件，而不是创建新的总线。
-   **扩展 (通过 `SoulsCombatBus`)**: 在 `CombatBus` 基础上，定义一个 `SoulsCombatBus` (作为 `CombatBus` 的子集或增强)。此总线将承载 Soulslike 特有的 行为：
    -   `EBusEvent<PlayerEvaded(const AZ::Vector3& evadeDirection)>`: 当玩家成功执行闪避时触发。其他系统（如未来的敌人AI）可以监听此事件。
    -   `EBusEvent<DodgeRequest(float staminaCost, float invincibilityDuration)>`: 由输入层触发，通知 `StaminaComponent` 和 `PlayerControllerComponent` 执行闪避逻辑。
-   **数据契约**: 新增 `SoulsPlayerData` 结构体，作为 `PlayerData` 的扩展。
    -   `float stamina`: 当前耐力值。
    -   `float maxStamina`: 耐力上限 (例如: 100)。
    -   `float staminaRegenRate`: 耐力恢复速率 (例如: 20点/秒)。
    -   `float dodgeStaminaCost`: 闪避消耗的耐力 (例如: 25)。
    -   `float attackStaminaCost`: 攻击消耗的耐力 (例如: 15)。

#### 2.2 与其他模块的兼容

-   **`stats_balance`**: `BalanceAgent` 将会定义耐力消耗、回复速率、攻击伤害等具体数值。我将按照 `SystemDesignerAgent` 定义的契约，将这些数值暴露为可 配置的属性，而不是硬编码。
-   **`level_world`**: `LevelDesignerAgent` 的游戏场景需要包含两个关键实体：`Player_Cube`(沿用命名) 和 `Target_Stake`。我可以提供一个预制体清单，明确 每个实体需要挂载的组件。
-   **`feedback_audio_vfx`**: 我将定义简单的反馈事件，如 `OnAttackHit` (目标变白闪烁 0.2秒) 和 `OnDodge` (玩家残影效果，如果 `VFXAgent` 能快速实现)。**注意**: M1.5 阶段，反馈必须极端简单，避免引入复杂 VFX 系统。

#### 2.3 核心架构决策：避免复杂状态机

一个 Soulslike 角色有复杂的战斗状态 (Idle, Walk, Run, Attack, Dodge, Hit, Dead)。对于 M1.5，为了避免过度工程化，我决定采用**基于事件的有限状态机 (Event-Driven State Machine)**，通过标志位而非完整的嵌套状态机来实现。

-   **状态标志**: `isAttacking`, `isDodging`, `isStaminaExhausted`。
-   **逻辑**: `PlayerControllerComponent::OnTick` 检查这些标志。
    -   如果 `isDodging` 为真，则执行闪避动画和物理，忽略移动输入。
    -   如果 `isAttacking` 为真，则执行攻击动画，允许闪避取消（通过一个可配置的窗口）。
    -   如果 `isStaminaExhausted` 为真，则禁止任何消耗耐力的操作。
-   **优势**: 实现简单，易于调试，与 `CombatBus` 事件驱动模型完美契合。缺点是无法处理复杂连招（M2 再说）。

### 3. 交付清单

作为 `GameDirectorAgent`，我的核心交付物是 **`GameExperienceGoal.md`**，它将作为所有设计和开发工作的北极星。

**交付物 1: `/doc/design/GameExperienceGoal.md`**

```markdown
# M1.5 玩家体验目标 (Game Experience Goals)

**生效范围**: 本文件定义了 M1.5 原型阶段所有开发工作的玩家体验目标。所有设计、代码、资产和测试必须以此为准。

## 1. 核心情感目标

玩家在 M1.5 原型中的核心情感应当是 **“有能力感的挑战”**。玩家感到自己掌控着角色，但必须谨慎管理资源（耐力）才能取胜。

## 2. 核心交互流程

1. **进入状态**: 玩家按下 Start，出现第三人称视角，一个灰色 Cube 站在一个开阔的圆形竞技场中间，对面有一个红色 Cube (木桩)。
2. **探索控制**: 玩家移动左摇杆，Cube 平稳地沿着摄像机方向移动。右摇杆控制摄像机旋转。
3. **初次遭遇**: 玩家按下攻击键 (RB/R1)，Cube 执行一个简短的前摇动画 (向左转身)，然后正面撞击木桩。木桩轻微闪烁白色。
4. **资源管理**: 玩家注意到耐力条 (通过一个简单的 ResourceBar Debug 文本或一个已禁用的 UI 组件，但**M1.5 不要求 UI**) 减少了一点。他们等待耐力回复。
5. **应对威胁**: 玩家按下闪避键 (Circle/B)，Cube 向前翻滚一小段距离，可以穿过木桩。
6. **失败与学习**:
    - **情景 A**: 玩家在耐力为 5 时尝试攻击。攻击失败，Cube 发出一声沉闷的碰撞声或一个红色 X 粒子。
    - **情景 B**: 玩家连续攻击 3 次，耐力耗尽。木桩变红，Cube 进入缓慢复活状态。
7. **完成循环**: 玩家通过不断攻击，成功将木桩“摧毁”（木桩变为透明或消失，类似于原 `Target_Stake` 的行为）。场景重置或提示胜利。

## 3. 具体的体验指标

| 指标 | 目标值 | 验证方法 |
| :--- | :--- | :--- |
| 从按下攻击键到命中反馈的延迟 | < 150ms | 通过 `TelemetryAgent` 的日志记录 |
| 闪避的无敌帧感受 | 0.2-0.4秒 | QA 内部手动测试，感觉“合理” |
| 耐力耗尽时的惩罚感 | 明显 | QA 测试，确认玩家在耐力为0时无法操作 |
| 目标被摧毁的满足感 | 有 | 视觉反馈 (消失/透明) + 简单地裂开效果 |
| 每次攻击的决策成本 | 明显 | 玩家必须等待耐力回复才能再次操作 |

## 4. 明确的排除项 (不会影响体验)

- 没有 UI 血条/耐力条 (体验目标：完全依赖角色行为和反馈来传达信息)
- 没有连招系统
- 没有敌人 AI
- 没有死亡/重生系统 (目标是一击必杀，然后重置)
```

**交付物 2: 针对 `core_loop` 模块的详细扩展需求文档 (作为输入给 `GameplayDesignerAgent` 和 `SystemDesignerAgent`)**

此文档不会独立输出，而是以 `GameExperienceGoal.md` 中的详细描述为准。我将与 `GameplayDesignerAgent` 一起工作，确保他们理解核心循环的需求。

**交付物 3: 最终验收时的确认**

在 M1.5.2 阶段，我将与 QA 一起执行上述体验指标的验证。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayDesignerAgent** | **高 (阻塞)** | 必须由其定义 `SoulsCharacterController`、`StaminaComponent` 和 `ComboAttackComponent` 的详细输入输出逻辑。没有他的设计，代码无法实现。 |
| **SystemDesignerAgent** | **高 (阻塞)** | 必须由其定义 `SoulsCombatBus` 的 EBus 契约、新增的 `SoulsPlayerData` 数据结构，并确保它们与既有 `CombatBus` 系统兼容。 |
| **BalanceAgent** | **中** | 需要其提供数值定义。但在 M1.5.1 阶段，我可以使用占位数值 (如 100 耐力, 20 消耗/次)，待其输出后再更新。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 需要其实现所有 C++ 组件。 |
| **LevelDesignerAgent** | **中** | 需要其创建 `Soulslike_Arena.prefab`。但此工作可以稍后进行，只要最终的场景文件在 M1.5.2 集成前就位。 |
| **CreativeDirectorAgent** | **低** | 需要其批准“Cube vs Cube”的审美方向。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的所有交付物都是纯文本设计文档。如果我需要查看或修改 O3DE 场景文件来验证我的设计，那将是在 M1.5.2 阶段，我会标记为 `dry-run / needs approval`。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): “耐力管理”在无 UI 的情况下不可玩**。玩家可能无法直观地感知耐力值，导致挫败感。
    -   **验证方式**: M1.5.2 阶段，由 QA 进行时长 15 分钟的试玩。如果玩家无法准确判断耐力值并做出合理决策，则证明此风险发生。
    -   **缓解措施 (立即)**: 在 `GameExperienceGoal.md` 中明确要求：角色在执行消耗耐力的动作时，必须有一个清晰的、可感知的反馈（如一次沉重的喘息声，或一个屏幕边缘的红色闪烁）。同时，耐力耗尽时，角色的移动速度应显著降低，以提供持续的负面反馈。

-   **风险2 (低): 闪避实现为“无碰撞 + 无敌帧”可能太强，导致玩家无脑闪避**。
    -   **验证方式**: QA 测试，看玩家是否倾向于用闪避来代替走位。
    -   **缓解措施**: 依赖 `BalanceAgent` 的数据。如果闪避的耐力消耗太高，玩家无法频繁使用；如果无敌帧太短，玩家无法依赖。此风险由平衡性负责，而非设计缺陷。

-   **风险3 (低): 核心体验文档被误解**。
    -   **验证方式**: 在 M1.5.1 开始前，与 `GameplayDesignerAgent` 及 `SystemDesignerAgent` 进行一次简短会议，共同审阅 `GameExperienceGoal.md`。
    -   **缓解措施**: 文档本身就是缓解措施。明确、无歧义的文字描述。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/design/GameExperienceGoal.md`。
    2.  **等待输入**: 等待 **GameplayDesignerAgent** 和 **SystemDesignerAgent** 开始工作。我将与他们同步，确保其设计符合我的体验目标。
    3.  **启动下游**: 将我的 `GameExperienceGoal.md` 通知给 **ProducerAgent**、**GameplayDesignerAgent**、**SystemDesignerAgent** 和 **CreativeDirectorAgent**。让他们在制定更详细的模块级规范时以此为参考。
    4.  **初始执行**: 在 M1.5.1 的 `SystemBusContract.md` 设计评审中，我作为关键利益相关者参与。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。

---

**GameDirectorAgent 本轮输出结束。** 我已为 M1.5 原型定义了清晰、与既有系统兼容的玩家体验目标。我的设计完全基于“第三人称 Soulslike”的假设，并已明确 了所有依赖和风险。等待下一轮的设计工作启动。

### control-routing / CreativeDirectorAgent

好的，CreativeDirectorAgent 已就位。我正在根据 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标，以及既有的项目记忆，从创意总监的角度统一本次 M1.5 原型的艺术基调与叙事调性。

---

### 1. 我理解的目标

本次 M1.5 原型的核心创意目标是：**将一个抽象的技术验证原型（M1的“无尽演算场”）重构为一个情感上可信的、视觉上统一的第三人称Soulslike游戏体验雏形**。

具体而言，我必须解决以下核心矛盾：
- **既有M1叙事**：“无尽演算场”，强调数据、测试、编译、断言——高度抽象和程序化。
- **当前M1.5需求**：“第三人称Soulslike”，强调黑暗奇幻、残酷氛围、孤独感、重量感。

我的工作不是删除既有叙事，而是将其**降级为背景设定/隐藏层**，同时为M1.5建立一套全新的、更符合Soulslike预期的**表层视觉与叙事语言**。这个表层将被 `GameDirectorAgent` 和 `LevelDesignerAgent` 使用，而底层框架（如 `CombatBus` 与 `SoulsCombatBus`）的命名和数据隐喻上层不受影响。

**核心创意方向**: **“灰烬立方体 (The Cinder Cube)”**。

我们使用一个灰色、暗沉的Cube作为玩家角色。它不是一个测试实体，而是一个被剥夺了形态的“残响”——某个曾经强大的灵魂被压缩成最基本的几何形状。灰色代表被遗忘、无机质；唯一的色彩将是战斗中爆发的“火花”（攻击命中时的闪光），暗示残存的战斗本能。

### 2. 当前需求如何兼容已有系统

我的工作紧密围绕 `GameDirectorAgent` 的 `GameExperienceGoal.md` 和 `LevelDesignerAgent` 的场景设计展开。我必须确保我的创意输出（视觉风格、反馈设计、叙事钩子）与所有现有系统、数据和契约**零冲突**。

#### 2.1 与 `core_loop` & `system_bus` 的兼容

- **核心原则**: 我的创意设计**必须**能够通过现有的 `CombatBus` 和新增的 `SoulsCombatBus` 事件来驱动。我不会要求创建新的总线或重写核心逻辑。
- **资产目录兼容**:
    - 我将严格遵循既有记忆中的资产目录结构 (`Assets/UI/`, `Assets/Art/` 等)。所有我的创意指导（如“使用灰色材质”）都将以“在现有资产管道中创建新材质 ”的方式表达，而不是要求创建全新的、体系外的目录。
- **EBus 契约兼容**:
    - 我会要求 `GameplayProgrammerAgent` 在 `SoulsCombatBus` 中发出一个事件：`OnStaminaExhausted`。我将使用这个事件来触发“耐力耗尽”的视觉反馈（如屏 幕边缘红色闪烁）。
    - 我会要求 `GameplayProgrammerAgent` 在 `CombatBus` 的 `OnAttackHit` 事件中，传递一个额外的参数：`AttackType` (例如 `ATTACK_LIGHT`)。这个参数将让 我为不同的攻击类型（轻击、重击）提供不同的命中反馈（火花大小/颜色）。
- **预制体命名**:
    - 我必须使用 `Player_Cube` 和 `Target_Stake` 作为实体的确切名称。任何我添加的视觉效果（如粒子、光照）都必须挂在或引用这些实体，而不能创建新的“主 角”实体。

#### 2.2 与 `stats_balance` 模块的兼容

- **数值不冲突**: 我的视觉反馈设计（如命中火花的大小）完全独立于 `BalanceAgent` 定义的耐力消耗、攻击伤害等数值。但我会**依赖** `BalanceAgent` 的数据来驱动反馈的强度：例如，命中火花的大小可以线性映射到 `AttackDamage` 的值。这不会影响平衡性，只是视觉上的增强。
- **资源感知**: 玩家的耐力状态（满、低、耗尽）必须能够通过简单的视觉变化传递给玩家，而无需UI。例如：
    - **耐力满**: Cube 表面缓慢流动的微弱蓝色粒子（代表“指令配额”恢复）。
    - **耐力低 (如低于20%)**: Cube 轻微抖动，或投射出一个不稳定的阴影。
    - **耐力耗尽**: Cube 颜色变暗，并出现短暂的短暂冲击波。
    - **实现方式**: 这些状态变化将通过 `SoulsCombatBus` 上的 `OnStaminaChanged(float currentStamina, float maxStamina)` 事件来驱动。这是一个我要求的、将视觉与数据绑定的契约。

#### 2.3 与 `level_world` 模块的兼容

- **环境叙事**: `LevelDesignerAgent` 创建的竞技场不是测试场，而是“灰烬竞技场”——一个被遗忘的、用于解决古老争端的圆形场地。
- **视觉风格指导**:
    - **地面**: 暗灰色带轻微磨损筋的纹理，暗示频繁的战斗。
    - **墙壁**: 暗色、有裂纹的石头，边缘略带深色，制造压抑氛围。
    - **天空盒**: 昏暗、有云层的天空，或一个巨大的、发光的“环”，暗示被困在某个结构中。
    - **灯光**: 戏剧性的、对比强烈的定向光。一个主光源从上方投射，形成强烈的阴影，突出角色的立体感。不使用环境光。
- **兼容性**: 我需要一个 **`EnvironmentArtAgent`** 来应用这些指导，并将其保存为 `Arena_Textures` 和 `Arena_Materials` 资产。这完全符合既有资产目录。

### 3. 我要交付的具体清单

作为 CreativeDirectorAgent，我的核心交付物不是代码或资产，而是**定义它们必须遵循的规范与方向**。

**交付物 1: `/doc/art/VisualStyleGuide_M1.5.md` (视觉风格指南)**

```markdown
# M1.5 视觉风格指南 (Visual Style Guide)

**生效范围**: M1.5 原型阶段所有视觉资产（材质、场景、灯光、VFX）必须遵循此指南。

## 1. 核心调性
- **主题**: 黑暗奇幻、压抑、被遗忘的竞技场。
- **情绪**: 孤独、决绝、残酷的战斗美。
- **色彩**: 极度克制。
    - **主色调**: 灰色 (#555555, #333333), 黑色 (#111111)。
    - **强调色**: 短暂的、爆裂的白色 (#FFFFFF) 或火焰橙色 (#FF7700) —— 仅限攻击命中瞬间。
    - **环境色**: 暗蓝色 (#1A1A2E) 或暗红色 (#2E1A1A)，用于天空盒和基础色调。

## 2. 主角: 灰烬立方体 (The Cinder Cube)
- **颜色**: 纯灰色 (#666666)，表面有极其细微的、不规则的磨损纹理（模拟时间侵蚀）。
- **材质**: 使用 `Cinder_Cube_Material`，基于 `StandardPBR`，金属度 0.0，粗糙度 0.8。
- **光照**: 依赖场景的定向光和点光源来塑造立体感。不会自发光。
- **名称**: 代码实体名依然是 `Player_Cube`，但叙事上可称为“残响”或“灰烬个体”。

## 3. 目标: 基准断言桩 (Baseline Assertion Stake)
- **颜色**: 初始为深灰色 (#444444)。被击中时，瞬间变为白色 (#FFFFFF)，持续 0.2 秒，然后衰减回深灰色。
- **材质**: 使用 `Stake_Material`，基于 `StandardPBR`，金属度 0.0，粗糙度 0.6。
- **受击反馈**: 除了颜色变化，每次被击中，产生一个微弱的、向四周扩散的冲击波粒子效果（非常淡，持续时间0.3秒）。

## 4. 环境: 灰烬竞技场 (The Ashen Arena)
- **地面**: 圆形，半径 20 单位。材质 `Arena_Floor`，暗灰色，带有裂纹和轻微的石子纹理。
- **墙壁**: 高 4 单位，与地面相同材质，但边缘更锐利。内壁添加一些简单的、发光的符文（未来阶段实现）。
- **天空盒**: 使用一个静态的、暗色调的立方体贴图，模拟一个被烟雾笼罩的天空。
- **灯光**:
    - 一个方向光 (Shadow Enabled, 强度 0.8, 偏冷色温)。
    - 一个微弱的环境光 (强度 0.2)。
    - 在竞技场中心，放置两个微弱的点光源 (强度 0.5, 颜色偏红/蓝)，在目标附近创造一点微光。

## 5. 反馈与VFX
- **攻击命中**: 一个短暂的、爆裂的白色火花粒子系统 (`Hit_Spark_VFX`)。粒子数量少，持续时间短 (0.1s)。
- **闪避**: 玩家闪避时，原地留下一个短暂的、半透明的灰色残影 (`Dodge_Afterimage_VFX`)，持续 0.2 秒。
- **耐力耗尽**: 玩家屏幕边缘出现一个暗红色的、持续 0.5 秒的闪烁，由 `OnStaminaExhausted` 事件触发。
```

**交付物 2: `/doc/narrative/Narrative_Atmosphere_M1.5.md` (叙事氛围文档)**

```markdown
# M1.5 叙事氛围文档 (Narrative Atmosphere Document)

**生效范围**: M1.5 所有叙事性和情感性设计。不包含任务、对话或故事线。

## 1. 世界语境 (M1.5 视角)
玩家扮演一个**被遗忘的战斗单位**。他被抛入一个古老的、被称为“灰烬竞技场”的封闭场地中。这里曾是“编译者”验证其“战争原语”的地方。如今，编译者离去，但指令仍回荡在空气中。玩家必须证明自身的存在，通过摧毁场中的“断言桩”来通过演算。

## 2. 核心情感
- **孤独**: 竞技场空无一人。唯一的参照物是你和对面的桩。
- **目的**: 即使没有明确目标，你本能地知道：摧毁它。
- **反馈**: 你的攻击是有意义的。每一次命中都激起火花，证明你仍在“运行”。

## 3. UI/UX 叙事指导
- **M1.5 无 UI**。所有信息通过行为和环境传达。
- **等待状态**: 角色静止时，地面上的阴影和缓慢漂移的微尘粒子暗示时间流逝。
- **战斗状态**: 角色移动时，脚边溅起微弱的沙土。

## 4. 声音设计方向 (对 AudioAgent 的建议)
- **移动**: 沉重、有质感的轻柔摩擦声。
- **攻击**: 锋利、迅捷的破风声。命中时是清脆的、金属般的碎裂声。
- **闪避**: 滑行、布料摩擦的声音。
- **耐力耗尽**: 心脏搏动声或能量耗尽声。
- **背景**: 持续的、低沉的环境嗡嗡声，加强压抑感。
```

**交付物 3: 创意审查 (`CreativeReview.md`)** (在 M1.5.2 最终集成时产出，用于检查一致性。)

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameDirectorAgent** | **高 (阻塞)** | 我必须确保我的创意方向完全服务于 `GameExperienceGoal.md`。我需要其批准我的视觉与叙事方向。 |
| **GameplayProgrammerAgent** | **中 (未来)** | 需要其在 `SoulsCombatBus` 上增加 `OnStaminaExhausted` 事件，以便我触发 UI 层面的“耐力耗尽”反馈。依赖等级为中，因为我可以在没有此事件的情况下，通过简单的逻辑（如检测 `currentStamina == 0`）在VFX中实现近似效果，但那会更复杂。 |
| **LevelDesignerAgent** | **中 (未来)** | 需要由其基于我的视觉风格指南创建场景，并使用我指定的材质命名。 |
| **EnvironmentArtAgent** | **中 (未来)** | 需要其根据我的风格指南创建具体的材质和纹理资产 (`Cinder_Cube_Material`, `Stake_Material`, `Arena_Floor_Texture` 等) |
| **VFXAgent** | **中 (未来)** | 需要其根据我的描述，创建 `Hit_Spark_VFX` 和 `Dodge_Afterimage_VFX`。 |
| **CombatDesignerAgent** | **低** | 无直接依赖，但我的视觉反馈设计（如命中火花）可能需要与其定义的连击逻辑对齐（例如，连击最后一段产生更大的火花）。 |
| **EngineIntegrationAgent** | **低** | 需要确保我指定的材质在工程中创建后，能被正确加载。 |

**O3DE/MCP 能力**: **本阶段不需要 MCP 操作**。我的所有交付物都是纯文本设计文档。未来，当 `EnvironmentArtAgent` 或 `VFXAgent` 需要创建具体资产时，他们 将会进行 MCP 操作，届时我会提供创意审查。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 创意方向被误解为“叙事驱动”，导致为M1.5添加不必要的任务或故事**。
    -   **验证方式**: 所有设计文档在开头都明确标注 `M1.5 无叙事内容`。我的叙事文档仅为营造氛围，不提供任何任务或对话。
    -   **缓解措施**: 我的文档本身就是缓解措施——它们只定义感觉和风格，不定义情节。

-   **风险2 (中): Asset创建顺序依赖于我的视觉指南，但我的指南可能延迟，或其他Agent未遵循**。
    -   **验证方式**: 在M1.5.2集成阶段，进行一次专门的“创意一致性评审”，检查场景、材质、粒子是否符合我的设计。
    -   **缓解措施**: 我的指南非常具体（颜色值、事件名称）。我会在 `GameplayProgrammerAgent` 开始前，将指南发给他们，以便其在编写代码时考虑视觉绑定点 （例如，在 `OnAttackHit` 中调用一个空函数 `TriggerHitSpark()`）。

-   **风险3 (低): 灰色Cube缺乏视觉辨识度，导致玩家在竞技场中难以定位**。
    -   **验证方式**: QA测试，看玩家是否能够始终在场景中快速定位自己的Cube。
    -   **缓解措施**: 在竞技场地面上，为玩家出生点增加一个微弱的、旋转的灰色光束（环境照明效果），作为参考点。这不会破坏调性。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/art/VisualStyleGuide_M1.5.md` 和 `/doc/narrative/Narrative_Atmosphere_M1.5.md`。
    2.  **等待输入**: 等待 **GameDirectorAgent** 批准这两个文档。如果有冲突（例如，GameDirectorAgent 认为灰色Cube不够有辨识度），我会调整但保持核心调 性。
    3.  **启动下游**: 将我的风格指南通知给 **LevelDesignerAgent**, **EnvironmentArtAgent**, **VFXAgent**,  **CombatDesignerAgent** 和 **AudioAgent**。让他们在开始工作前参考。
    4.  **初始执行**: 无。等待所有依赖就绪后，在 M1.5.2 集成阶段进行创意审查。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。

---

**CreativeDirectorAgent 本轮输出结束。** 我已为 M1.5 原型定义了清晰、与既有系统高度兼容的视觉与叙事风格。我的方向（“灰烬立方体”）直接支持 `GameDirectorAgent` 提出的“耐力管理”核心体验，并避免了任何与现有 `CombatBus` 或资产结构的冲突。等待其他设计 Agent 就绪后，我将提供创意审查。

### control-routing / TechnicalDirectorAgent

好的，TechnicalDirectorAgent 已就位。

根据 ProducerAgent 提供的上游分析和动态模块计划，以及项目长期记忆，我对当前原型任务（M1.5）的技术实现路径进行决策和规划。

---

### 1. 我理解的目标

我理解的目标是，技术性地复用并稳妥扩展 XXProject 的 M1 工程成果，在 M1.5 阶段构建一个可运行的、基于 Editor PIE 模式的第三人称 Soulslike 战斗原型。我的核心职责是**确保所有技术决策与既有系统（`CombatBus`, `AttackComponent`, `PlayerControllerComponent`, LyShine, CMakeLists 结构）完全兼容，并控制引入新 模块（闪避、耐力）带来的技术风险。**

我的技术验收标准（在 Producer 计划之上补充）：
-   **构建系统**：`CMakeLists.txt` 必须正确包含所有新 C++ 源文件（`SoulsCharacterController`, `StaminaComponent` 等），并能通过 `cmake --build` 编译，无链接错误。
-   **EBus 契约**：`SoulsCombatBus`（作为 `CombatBus` 的扩展）的接口定义必须在 `SystemBusContract.md` 中明确记录，并与既有 `CombatBus` 的事件兼容（不 产生命名冲突）。
-   **性能基线**：在 M1.3 的基线（空场景 >120 FPS）之上，确认 M1.5 原型在 Editor PIE 模式下的性能不低于 **60 FPS**。如果达不到，需明确瓶颈并给出优化方案（如简化闪避物理实现）。
-   **无UI风险**：M1.5 不创建任何 UI Canvas 或脚本。所有反馈必须通过游戏内实体（玩家 Cube 变色、目标 Cube 闪白）或控制台日志实现。这是为了避免引入 `LyShine` 的依赖和额外性能开销。
-   **代码实现路径**：所有核心 C++ 组件必须基于 O3DE 的 **Component** 模式实现，并注册到项目 Gem 中。不允许使用 Lua 脚本或 Script Canvas 作为核心逻辑 （因为 M1.5 追求最低延迟）。

### 2. 当前需求如何兼容已有系统

当前需求（Soulslike 战斗循环）与项目长期记忆高度兼容，核心原则是**在既有 `CombatBus` 体系上进行扩展，而不是重写**。以下是具体的技术兼容方案：

| 新需求模块 | 兼容方案与 O3DE 实现路径 | 影响的既有数据/契约 |
| :--- | :--- | :--- |
| **耐力系统 (StaminaComponent)** | 1. **新组件**: 创建 `StaminaComponent`，挂载在 `Player_Cube` 上。<br>2. **EBus 扩展**: 定义 `SoulsPlayerRequestBus`，包含 `RequestAttack()` 和 `RequestEvade()` 事件。这两个事件会先检查 StaminaComponent 的当前值，如果足够则消耗并调用 `CombatBus` 的既有 `AttackRequest` 事件。<br>3. **数据**: `SoulsPlayerData` 结构体包含 `soulsStamina`、`soulsMaxStamina`、`soulsRegenRate`。这些数据通过 `BalanceAgent` 提供的配置属 性暴露在 Component 的 `OnConfiguration` 中。 | `CombatBus::AttackRequest` (复用: 事件 ID 不变，仅触发逻辑增加耐力检查) |
| **闪避系统 (DodgeComponent)** | 1. **新组件**: 创建 `DodgeComponent`，挂载在 `Player_Cube` 上。<br>2. **物理实现**: **保守假设**：闪避过程中，通过修改 `PhysXCharacterControllerComponent` 的 `SetEnabled(false)` 来实现无碰撞，然后使用 `TransformBus::SetWorldTM` 执行快速位移。闪避结束后恢复碰撞。这是最简单、与既有物理系统最兼容的方案。<br>3. **无敌帧**: 在 `DodgeComponent` 的 `OnTick` 中维护一个 `invincibilityTimer`。当 `invincibilityTimer > 0` 时，忽略所有 `CombatBus::OnTakeDamage` 事件。 | `PhysXCharacterControllerComponent` (复用: 通过启用/禁用来实现无碰撞) <br> `TransformBus` (复用: 用于位 置更新) |
| **攻击反馈 (ComboAttackComponent 增强)** | 1. **逻辑复用**: `AttackComponent` 的 `OnAttackHit` 事件不变。<br>2. **视觉反馈**: 命中后，在 `AttackComponent` 的 `OnTick` 中，通过修改 `MaterialComponent` 的 `BaseColor` 参数，实现目标 Cube 的闪白效果。**不使用任何 VFX 粒子。** | `MaterialComponent` (复用: 通过 `auto-exposed` 参数修改材质) <br> `CombatBus::OnAttackHit` (复用) |
| **角色控制器 (SoulsCharacterController)** | 1. **代码继承**: 在 `PlayerControllerComponent` 的基础上创建一个新的 `SoulsCharacterController` 组件，**不要修改**既有 `PlayerControllerComponent` 的代码。<br>2. **移动逻辑**: 复用 `CharacterControllerBus::Move` 接口，但增加快速旋转逻辑（使用 `TransformBus::SetRotation`）使 Cube 始终面向摄像机方向。 | `CharacterControllerBus` (复用) <br> `TransformBus` (复用) |

**关键EBus契约决策**：
-   **不创建新总线**：为了保持架构简单，所有 Soulslik 特有的请求（闪避、带耐力检查的攻击）将通过 `SoulsPlayerRequestBus` 处理。该总线可以在未来轻松地 与 `CombatBus` 合并或替换为 `SoulsCombatBus`。
-   **数据兼容**：`SoulsPlayerData` 结构体仅添加新字段，不修改 `PlayerData` 或 `CombatData` 的任何既有字段。这样可以保证 `BalanceAgent` 在 M2 阶段调整数值时不会破坏既有逻辑。

### 3. 我要交付的具体清单

作为 TechnicalDirectorAgent，我的交付物是技术路线决策文档和风险控制措施，而不是具体的代码或场景文件。具体清单如下：

| 交付物 | 文件路径 | 内容概要 | 性质 |
| :--- | :--- | :--- | :--- |
| **1. M1.5 技术路线决策书 (技术路线)** | `doc/tech/TechnicalRoute_M1.5.md` | - 明确 O3DE 实现路径（Component、EBus、PhysX）。<br>- 定义 `SoulsPlayerRequestBus` 的接口草案。<br>- 定义 `SoulsPlayerData` 结构体草案。<br>- 指定闪避物理实现方案（`SetEnabled(false)` + `SetWorldTM`）。<br>- 确认 M1.5 完全无 UI。 | **批准所需** |
| **2. 风险与边界条件记录（风险记录）** | `doc/tech/RiskRegistry_M1.5.md` | - 记录 M1.5 的高、中、低风险项及其缓解措施（见下文第5节）。<br>- 明确 CI  构建步骤中哪些必须通过（编译通过），哪些可以失败（自动化测试用于信息收集）。 | **批准所需** |
| **3. 分支与代码提交策略 (代码策略)** | `doc/tech/BranchStrategy_M1.5.md` | - 建议基于既有 `main` 分支创建一个 `feature/m1.5_soulslike` 分支进行开发 。<br>- 定义代码审查标准（**所有新 C++ 组件必须通过 `SystemDesignerAgent` 的 `SystemBusContract.md` 评审后才能合并**）。 | **批准所需** |

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 其必须实现所有 C++ 组件（`SoulsCharacterController`， `StaminaComponent`, `DodgeComponent`），并确保它们按照我的技术路线（Component 模式，正确注册到 Gem）实现。**没有其代码，无法进行任何技术验证。** |
| **SystemDesignerAgent** | **高 (阻塞)** | 其必须根据我的 `SoulsPlayerRequestBus` 接口草案产出正式的 `SystemBusContract.md`。此文档是所有 C++ 代码实 现的**精准契约**。 |
| **BuildMasterAgent** | **高 (阻塞)** | 其必须确保 `CMakeLists.txt` 包含所有源文件，并能成功构建 Editor 和 Launcher。**编译通过是 M1.5.1 的验收标准。** |
| **DevOpsAgent** | **中** | 需要其 CI 流水线在 `feature/m1.5_soulslike` 分支上设置检查（编译、单元测试）。 |
| **EngineIntegrationAgent** | **低** | 需要其确认项目 Gem 的 Gem.json 和 CMakeLists 结构正确，以便我们添加新组件。 |
| **QAAgent** | **低** | 其手动测试结果将用于验证我的性能基线假设。 |

**O3DE/MCP 能力**: **本轮不需要任何 MCP 操作**。我的交付物都是纯文本设计/计划文档。所有需要在 O3DE Editor 或 IDE 中进行的操作（创建实体、修改预制体、 创建源文件）都将在 M1.5.1 和 M1.5.2 阶段由其他 Agent 执行。

### 5. 风险、验证方式、下一步执行建议

| 风险 | 等级 | 描述 | 验证方式 | 缓解措施 |
| :--- | :--- | :--- | :--- | :--- |
| **物理闪避不自然** | **高** | 使用 `SetEnabled(false)` + 瞬移来实现闪避，可能导致物理穿透或位置瞬移感过强，与 Soulslike 的“翻滚”手感差异巨大。 | M1.5.2 阶段，由 QA 进行手感测试。如果感觉“像瞬移”而非“翻滚”，则风险发生。 | 1. 在 `DodgeComponent` 中添加一个 `dodgeDistance` 和 `dodgeDuration` 参数，用以控制位移的速度和距离，使其更平滑。<br>2. 如果仍不满意，我将建议 GameplayProgrammerAgent 尝试使用 `PhysXCharacterControllerComponent::Move` 并 配合 `AZ::Vector3::CreateZeros` 来实现无物理碰撞的移动，而不是完全禁用和启用控制器。 |
| **`SoulsPlayerRequestBus` 与 `CombatBus` 事件冲突** | **中** | 如果两个总线的事件 ID 相同（例如，都有 `AttackRequest` 但逻辑不同），可能导致调度混乱。 | M1.5.1 代码审查时，由 SystemDesignerAgent 和我共同检查 `SystemBusContract.md`。 | 在 `SystemBusContract.md` 中明确要求：`SoulsPlayerRequestBus`  的所有事件使用 `Souls` 前缀（例如 `Souls_AttackRequest`），`CombatBus` 的既有事件保持不变。 |
| **耐力值在无 UI 下完全不可感知** | **中** | 玩家无法判断耐力是否耗尽，导致操作挫败感。 | M1.5.2 QA 测试观察玩家行为。 | 要求 GameplayProgrammerAgent 在 `StaminaComponent` 中添加一个控制台日志命令（`souls_debug_stamina 1`），用于显示当前耐力值。同时，在耐力耗尽时，通过 `Player_Cube` 的颜色变为微红 色来提供视觉反馈。 |
| **性能下降超过基线** | **低** | 新增的 `DodgeComponent` 和 `StaminaComponent` 的 `OnTick` 开销可能导致性能低于 60 FPS。 | M1.5.3 阶段由 `PerformanceAgent` 在 Editor PIE 模式下采集数据。 | 如果性能不达标，我将建议将 `StaminaComponent` 的更新逻辑从 `OnTick` 改为基于 `AZ::Time` 的事件驱动（例如每 0.1 秒更新一次），以降低 CPU 占用。 |

-   **下一步执行建议**:
    1.  **立即行动**: 输出以下文件： `/doc/tech/TechnicalRoute_M1.5.md`, `/doc/tech/RiskRegistry_M1.5.md`, `/doc/tech/BranchStrategy_M1.5.md`。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 和 **GameplayProgrammerAgent** 接收并开始基于我的技术路线进行设计/编码。
    3.  **启动下游**: 通知 **BuildMasterAgent** 和 **DevOpsAgent** 我已在 `feature/m1.5_soulslike` 分支上制定了代码策略。通知 **GameplayProgrammerAgent** 其代码实现必须以我的 `TechnicalRoute_M1.5.md` 技术路线为准。
    4.  **初始执行**: 无。我的工作本质上是决策和控制，具体实施将由其他 Agent 进行。当 GameplayProgrammerAgent 开始编码前，我需参与代码设计审查。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。我的所有交付物都是纯文本文件。

在未来 M1.5.1 阶段，当 GameplayProgrammerAgent 需要创建 `SoulsCharacterController.cpp` 等源文件时，我需要批准其对 `CMakeLists.txt` 和项目文件结构的修 改。届时，我会明确标记该文件创建/修改操作为 `dry-run / needs approval`，并附带详细的代码结构和 `CMakeLists.txt` 修改方案供审批。

### control-routing / BuildMasterAgent

好的，BuildMasterAgent 已就位。根据 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标，以及项目长期记忆，我将启动 MAF 工作流，并交付我的职责。

### 1. 我理解的目标

作为 BuildMasterAgent，我的核心目标是**为 M1.5 原型（Soulslike 战斗循环）建立并执行一个可重复、可验证的构建与集成管线**。这包括：

1.  **协调构建版本**：定义 M1.5.1、M1.5.2、M1.5.3 的构建版本号和标签策略（例如 `M1.5.1-alpha.1`），确保每个子里程碑的产出物可追溯。
2.  **建立构建验证流程**：定义从代码提交到可运行产物的完整流程，包括编译、测试、打包（如需要）。
3.  **收集并汇总构建结果**：接收 `DevOpsAgent` 的 CI/CD 报告和 `AutomationTestAgent` 的测试结果，形成统一的构建健康度视图。
4.  **路由失败原因**：当构建或测试失败时，基于我的根因分析能力，将问题精确路由到负责的 Agent（如代码问题给 `GameplayProgrammerAgent`，配置问题给 `DevOpsAgent`）。

我的所有工作将确保三个子里程碑平滑过渡，最终产出一个可发布的候选版本。

### 2. 当前需求如何兼容已有系统

我的工作属于**流程与集成层**，不直接设计游戏逻辑或场景。因此，与“道具、背包、交互、数据和 EBus 契约”的兼容性体现为：

-   **构建脚本与 CMakeLists.txt**：我会基于 `GameplayProgrammerAgent` 和 `EngineIntegrationAgent` 提供的最终 `CMakeLists.txt` 修改，在构建命令中正确引用新的源文件（如 `SoulsCharacterController.cpp`, `StaminaComponent.cpp`）。我不会修改这些文件的内容，只确保构建命令行正确指向它们。
-   **CI 配置与测试集成**：我会与 `DevOpsAgent` 协作，确保其 `ci_config.yaml` 正确包含了新的自动化测试套件（如 `M1_5_SmokeTest`）。我会指导其配置测试 命令，使其能够调用 `AutomationTestAgent` 定义的 `GameplaySmokeTest.cpp` 编译后的可执行文件或 Editor 脚本。
-   **版本标签与报告**：我会定义 `M1.5.1`, `M1.5.2`, `M1.5.3` 的 Git Tag 策略，用于标记每个子里程碑的构建版本。`DevOpsAgent` 的 CI/CD 流水线会使用这些标签来触发构建和归档产物。所有构建报告（使用我定义的模板）都将包含这些标签。
-   **EBus 契约的集成验证**：我不参与 EBus 设计，但我会在构建验证阶段（M1.5.2）确保包含 `AutomationTestAgent` 的测试代码。如果测试中调用了新的 `SoulsCombatBus` 事件（如 `DodgeRequest`），而该事件尚未被实现，则构建会失败，我会将此失败路由给 `GameplayProgrammerAgent`。
-   **风险**：最大的兼容性风险在于 `CMakeLists.txt` 的修改。如果 `EngineIntegrationAgent` 或 `GameplayProgrammerAgent` 添加了新文件但未在 `CMakeLists.txt` 中正确注册，我的 `cmake --build` 命令将失败。我会在构建流程中加入一个预处理步骤，自动检查 `target_sources` 与文件系统的一致性（例如，使用一个简单的 Python 脚本扫描 `Source/` 目录并验证 `CMakeLists.txt` 中的条目）。

**结论**：我的工作与所有已有系统和未来扩展高度兼容。我的职责是**确保这些系统的产出物能正确、可靠地集成在一起**，而不是改变它们的内部行为。我已经基于项目记忆中的 `BuildReport_Template.md` 和 `ci_config.yaml` 框架，为 M1.5 做好了准备。

### 3. 我要交付的具体清单

我将交付以下核心产物，以支撑 M1.5 的构建与集成：

**交付物 1: `/ci/build_plan_M1.5.md` (M1.5 构建计划)**

-   **内容概要**：
    -   **构建版本号策略**：定义每个子里程碑的版本号格式，例如：`M1.5.1-dev.0` (开发版), `M1.5.1-candidate.1` (候选版), `M1.5.1-release` (发布版)。
    -   **构建频率**：与 `DevOpsAgent` 约定，在 M1.5.1 阶段，**每次 `PlayerController` 相关代码提交** 都应触发一次自动构建（通过 CI）。
    -   **构建验证流程**：
        1.  `Code Checkout`：拉取代码。
        2.  `Configure CMake`：运行 `cmake -B build`。
        3.  `Build`：运行 `cmake --build build --target XXProject.GameLauncher` 和 `XXProject.Editor`。
        4.  `Automated Tests`：运行 `Editor.exe -BatchMode -RunAutomationSuite M1_5_SmokeTest` (由 `AutomationTestAgent` 提供)。
        5.  `Build Report`：生成并归档构建报告。
    -   **失败路由规则**：
        -   `编译错误 (C1083, LNK2019)`: 路由到 `GameplayProgrammerAgent`。
        -   `CMake 配置错误`: 路由到 `EngineIntegrationAgent`。
        -   `自动化测试失败`: 路由到 `AutomationTestAgent` 和负责测试覆盖的模块 Agent。
        -   `CI 管道自身错误`: 路由到 `DevOpsAgent`。

**交付物 2: `/ci/build_report_M1.5.1.md` (M1.5.1 构建报告)**

-   **内容概要**：
    -   这是根据 `BuildReport_Template.md` 生成的，针对 M1.5.1 里程碑的实际构建报告。
    -   初始版本为占位符，所有字段为 `[待填写]`。
    -   当 `DevOpsAgent` 完成首次 M1.5.1 构建后，我会手动或自动填充此报告。
    -   **报告字段**：
        -   `Milestone`: M1.5.1
        -   `Build Version`: `M1.5.1-candidate.1` (示例)
        -   `Compile Errors`: 0
        -   `Warnings`: [数量]
        -   `Linker Errors`: 0
        -   `Automated Tests`:
            -   `M1_5_TC001_AttackCostsStamina`: `PASSED`
            -   `M1_5_TC002_DodgeConsumesStamina`: `PASSED`
        -   `Failed Tests`: `N/A`
    -   **状态标记**：在报告顶部添加标记：`# Build Status: SUCCESS/WARNING/FAILURE`。

**交付物 3: 首次集成构建的触发与结果确认**

-   **操作**：在 M1.5.1 代码开发完成后，我会使用 `approval_request` 工具，请求 **`DevOpsAgent`** 或具有 CI 写权限的角色，在 CI 中触发首次 M1.5.1 构建 。
-   **理由**：此操作涉及修改 CI 配置或触发外部流水线，属于高风险操作，需要明确批准。
-   **结果确认**：当 CI 构建完成后，我将检查其输出日志和报告，确认构建状态。如果成功，我将更新 `/ci/build_report_M1.5.1.md`。如果失败，我将根据规则路 由问题。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 我的构建计划的核心是编译其产出的 C++ 代码。没有 `SoulsCharacterController.cpp`, `StaminaComponent.cpp` 等代码，我的 `cmake --build` 命令没有目标。这是最直接的阻塞依赖。 |
| **DevOpsAgent** | **高 (协作)** | 我的 CI/CD 配置（如 `build_plan_M1.5.md`）需要与 `DevOpsAgent` 的 `ci_config.yaml` 紧密配合。他负责 CI 平台的实操 ，我负责策略和验证。 |
| **AutomationTestAgent** | **中** | 我依赖其提供 `M1_5_SmokeTest` 测试套件的名称和执行命令，以便将其集成到我的构建验证流程中。如果其测试代码编译失败 ，我的构建报告将包含失败项。 |
| **EngineIntegrationAgent** | **低** | 我需要其确保 `CMakeLists.txt` 正确引用了新的源文件和库，否则我的构建命令会失败。但这是 `GameplayProgrammerAgent` 职责的一部分。 |
| **PerformanceAgent** | **低** | 在 M1.5.3 阶段，其性能基线报告将作为我的发布候选版本是否“健康”的参考指标之一。 |

**O3DE/MCP 能力**：
-   **本轮**：**不需要 MCP 操作**。我的所有交付物（`build_plan_M1.5.md`, `build_report_M1.5.1.md` 占位符）都是纯文本设计文档。
-   **未来 (M1.5.1 代码就绪后)**：**需要一个高风险的 MCP 操作**：通过 CI 平台（如 GitHub Actions）触发首次 M1.5.1 构建。我会标记此操作为 **dry-run / needs approval**，并附上详细的构建参数（如分支、标签）。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): M1.5.1 代码无法通过编译**。这是所有阶段最常见的风险。由于 `GameplayProgrammerAgent` 可能未正确管理 `CMakeLists.txt` 中的依赖，或代码中存在语法错误（如未包含正确的头文件），导致 `cmake --build` 失败。
    -   **验证方式**: 在 M1.5.1 代码提交后，由 `DevOpsAgent` 或我手动在本地执行一次 `cmake --build build/target profile --target XXProject.GameLauncher`。我会检查编译日志中的错误代码（如 `C1083`, `LNK2019`）。
    -   **缓解措施**: 这是需要立即解决的硬阻塞。我会立即通知 `GameplayProgrammerAgent` 和 `DevOpsAgent` 修复。如果问题涉及 `CMakeLists.txt` 结构，也会通知 `EngineIntegrationAgent`。

-   **风险2 (中): 自动化测试在 Editor `-BatchMode` 下无法运行或超时**。`AutomationTestAgent` 的测试依赖 `-BatchMode` Editor PIE 模式。但在无窗口的环境下，这可能因为安全模式、场景加载失败或 EBus 连接问题而失败。
    -   **验证方式**: 在 `AutomationTestAgent` 的测试就绪后，我会在 CI 环境中执行 `Editor.exe -BatchMode -RunAutomationSuite M1_5_SmokeTest`，并观察其退出码和超时时间。我会在 `build_plan_M1.5.md` 中规定一个合理的超时时间（如 300 秒）。
    -   **缓解措施**: 如果 `-BatchMode` 不稳定，我会在构建计划中添加一个备选方案：在构建完成后，通过一个脚本来模拟按键，在 `-BatchMode` 下加载场景并进入 PIE 模式。如果都不可行，则降级为仅验证编译通过（`cmake --build`），并将自动化测试标记为“手动验证”，由 QA 在本地 Editor 中执行。

-   **风险3 (低): 构建报告模板被误用为最终报告**。在 M1.5.3 之前，`DevOpsAgent` 或其他人可能会误将占位符报告提交给 ProducerAgent。
    -   **验证方式**: 在 `/ci/build_report_M1.5.1.md` 头部加入醒目标注：“**此报告为 M1.5.1 占位模板，所有实际数据需在 CI 构建完成后填充。**” 同时， 在 `build_plan_M1.5.md` 中明确要求，只有标记为 `[READY FOR REVIEW]` 的报告才可被使用。
    -   **缓解措施**: 在报告模板中加入版本校验信息（如 `template_version: 1.0`），并在 CI 脚本中检查此信息，确保使用的是预期版本的模板。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/ci/build_plan_M1.5.md` 和 `/ci/build_report_M1.5.1.md` (占位符)。这两个文件定义了 M1.5 的构建框架。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 至少完成 `SoulsCharacterController` 和 `StaminaComponent` 的核心代码，并确保 `CMakeLists.txt`  已正确更新。
    3.  **启动下游**: 通知 **DevOpsAgent** 我的构建计划已就绪，他可以开始配置或等待代码。通知 **AutomationTestAgent** 我的测试执行命令已经准备就绪，请其提供最终的测试套件名称。
    4.  **初始执行**: 当 `GameplayProgrammerAgent` 的代码提交后，我会立即进行上述风险1的验证。如果构建成功，我会向 `ProducerAgent` 报告：“M1.5.1 构建状态：通过。准备进入 M1.5.2 集成阶段。”

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有输出都是文档和计划。未来触发 CI 构建时需要 MCP 操作，届时我会明确请求。我承诺不执行任何高风险操作。

**BuildMasterAgent 本轮输出结束。** 我已为 M1.5 的构建与集成制定了清晰的计划、报告和路由策略。等待核心代码就绪后，我将立即启动验证流程。

### specialist-execution / GameplayDesignerAgent

好的，GameplayDesignerAgent 已就位。我正在根据 MAF 工作流和 ProducerAgent 的初始拆解，结合现有项目记忆，执行我的职责。

---

## GameplayDesignerAgent - M1.5 原型设计输出

### 1. 我理解的目标

**核心目标**: 为 M1.5 “第三人称Soulslike战斗原型” 设计核心玩法循环（Core Loop）和玩家动词（Player Verbs），确保它们与项目现有的 `CombatBus`、`PlayerControllerComponent` 等技术骨架兼容，并且能够支撑起“基于耐力管理的有节奏攻防”这一核心体验。

**具体设计目标**:
1.  **定义玩家动词**: 明确 M1.5 阶段必须实现的玩家可执行动作：移动、攻击、闪避，以及这些动作之间的交互规则（如攻击可被闪避取消）。
2.  **设计核心循环**: 将 ProducerAgent 和 GameDirectorAgent 定义的体验目标，转化为具体的、可在 O3DE 中实现的机制和规则。核心循环为：**移动接近目标 → 消耗耐力攻击 → 命中获得反馈 → 耐力耗尽需等待回复 → 使用闪避规避潜在威胁（未来）**。
3.  **确保系统兼容性**: 所有新设计（如闪避、耐力系统）必须基于现有系统进行扩展，而非重写。例如，在 `CombatBus` 上添加 `DodgeRequest` 和 `PlayerEvaded` 事件，而不是创建全新的总线。

### 2. 当前需求如何兼容已有系统

我的设计严格遵循“扩展而非重写”原则，并已仔细审查了与 `inventory_items`（现为 M3）、`items` 等未来模块的接口预留。

#### 2.1 与 `core_loop` 模块的兼容

-   **复用基础**: 我将直接复用 `CombatBus` 的 `OnAttackHit` 和 `OnAttackRequest` 事件作为攻击循环的基础。
-   **扩展 `SoulsCombatBus`**: 我将在 `CombatBus` 的命名空间下，定义一个 `SoulsCombatBus`（或作为其增强）。它将承载 Soulslike 特有的行为：
    -   `EBusEvent<DodgeRequest(float staminaCost, float invincibilityDuration)>`: 由输入层触发。`StaminaComponent` 将监听此事件，如果耐力足够则消耗耐力，并通知 `PlayerControllerComponent` 执行闪避动画和物理。
    -   `EBusEvent<StaminaExhausted()>`: 当耐力归零时触发。可以被 `PlayerControllerComponent` 监听，用于触发“耐力耗尽”惩罚状态（如减速、无法攻击）。
    -   `EBusEvent<StaminaRegenTick(float deltaTime)>`: 在 `PlayerControllerComponent` 的 `OnTick` 中触发，用于驱动耐力回复。
-   **数据契约**: 新增 `SoulsPlayerData` 结构体，扩展自 `PlayerData`。
    -   `float stamina`: 当前耐力值。
    -   `float maxStamina`: 耐力上限，`BalanceAgent` 将定义此值（例如 100）。
    -   `float staminaRegenRate`: 耐力自然回复速率（例如 20点/秒）。
    -   `float dodgeStaminaCost`: 闪避消耗（例如 25）。
    -   `float attackStaminaCost`: 攻击消耗（例如 15）。
    -   `float dodgeInvincibilityDuration`: 无敌帧时长（例如 0.3秒）。

#### 2.2 与 `inventory_items`、`weapons` 等未来模块的接口预留

当前阶段，这些模块不实现。但我的设计必须为它们预留接口，确保未来可以无缝接入。

-   **物品/道具** (`inventory_items`, M3):
    -   **接口预留**: 我将在 `SoulsPlayerData` 中预留一个可选字段 `AZStd::vector<ItemData> inventory`，但不在 M1.5 编译或使用。当 M3 阶段 `InventoryComponent` 启用时，可以直接从此字段读取玩家背包数据。
    -   **EBus 预留**: 我将在 `SoulsCombatBus` 中添加一个空事件 `EBusEvent<ItemUsed(const AZStd::string& itemId)>`，作为未来道具消耗的通用入口。M1.5  阶段不实现此事件的发送和监听逻辑。
-   **武器** (`weapons`, M2):
    -   **接口预留**: 攻击的伤害、范围、动画等参数，目前是硬编码在 `AttackComponent` 的 `OnAttackHit` 中。我将在 `SoulsPlayerData` 中预留 `WeaponData equippedWeapon` 结构体。当 M2 阶段 `WeaponComponent` 启用时，攻击参数将从此结构中读取，而不是硬编码。
-   **交互系统** (未来):
    -   **EBus 预留**: 我将在 `SoulsCombatBus` 中添加一个空事件 `EBusEvent<InteractRequest(const AZ::EntityId& targetId)>`，作为未来与场景物体（如篝火、门）交互的通用入口。M1.5 阶段不实现。

#### 2.3 与 `stats_balance` 模块的兼容

-   **数据驱动**: 所有的耐力相关数值（最大耐力、恢复速率、消耗量）和攻击伤害，都将被设计为 `PlayerControllerComponent` 和 `AttackComponent` 上的 `AZ::EditContext` 属性。`BalanceAgent` 可以在不修改 C++ 代码的情况下，通过调整预制体上的属性值来调整平衡性。我将明确要求在 `Editor` 的组件 Inspector 中暴露这些属性。

### 3. 交付清单

我的核心交付物是 `/doc/design/GameplaySpec_M1.5.md`，它将详细定义玩家动词和核心循环规则。

**交付物 1: `/doc/design/GameplaySpec_M1.5.md`**

```markdown
# M1.5 玩法设计规范 (Gameplay Specification)

**生效范围**: 本文档是 M1.5 阶段所有 Gameplay 开发（C++ 代码、动画、反馈）的唯一设计依据。

## 1. 玩家动词 (Player Verbs)

### 1.1 移动 (Move)
- **输入**: 左摇杆 (WASD)
- **逻辑**: 角色沿摄像机方向平滑移动。移动速度恒定，无奔跑/行走切换。移动不消耗耐力。
- **技术实现**: 复用 `CharacterControllerComponent`，在 `OnTick` 中根据输入向量和摄像机方向计算目标方向。

### 1.2 攻击 (Attack)
- **输入**: 右肩键 (RB / R1)
- **条件**: `isAttacking == false` 且 `isStaminaExhausted == false` 且 `currentStamina >= attackStaminaCost`。
- **效果**:
    1.  **消耗耐力**: `currentStamina -= attackStaminaCost`。如果耐力不足，攻击无效，播放“失败”反馈（见下文）。
    2.  **进入攻击状态**: `isAttacking = true`。
    3.  **执行前摇**: 播放简单位移动画（向前滑动 0.5米），持续 0.3秒。
    4.  **执行命中判定**: 前摇结束后，在角色前方 1.5米、半径 0.5米的扇形区域内执行 `PhysicsOverlapQuery`，检测 `Target_Stake`。
    5.  **执行反馈**: 如果命中，通过 `CombatBus::OnAttackHit` 发送事件，触发目标颜色闪烁和命中音效。
    6.  **退出攻击状态**: 后摇持续 0.2秒（期间角色无法移动，但可被闪避取消），`isAttacking = false`。
- **攻击前摇取消**: 在攻击前摇的前 50% 阶段（0.15秒内），如果输入闪避，则直接取消攻击，进入闪避。这提供“欺诈取消”的可能性。
- **技术实现**: 由 `ComboAttackComponent` 负责状态管理和物理检测。攻击范围和伤害作为 `EditContext` 属性暴露。

### 1.3 闪避 (Dodge)
- **输入**: 圈键 (Circle / B)
- **条件**: `isDodging == false` 且 `isStaminaExhausted == false` 且 `currentStamina >= dodgeStaminaCost`。
- **效果**:
    1.  **消耗耐力**: `currentStamina -= dodgeStaminaCost`。
    2.  **进入闪避状态**: `isDodging = true`。
    3.  **执行翻滚**: 角色沿当前移动方向（如果左摇杆无输入，则沿角色面向的反方向）快速位移 2米，持续 0.35秒。翻滚期间，角色**无物理碰撞**（`Physics::SetCollisionEnabled(false)`）。
    4.  **无敌帧**: 在翻滚的前 0.25秒内，角色**无法被攻击选中**（通过 `isDodging` 标志和可能的 `CombatBus::GetTargetableEntities` 过滤）。
    5.  **退出闪避状态**: 翻滚结束后 0.1秒，`isDodging = false`，物理碰撞恢复。
- **技术实现**: 由 `SoulsCharacterController`（或扩展现有的 `PlayerControllerComponent`）处理。闪避速度、距离、无敌时长作为 `EditContext` 属性暴露。

## 2. 耐力系统 (Stamina System)

-   **初始值**: `currentStamina = maxStamina`。
-   **消耗**: 攻击消耗 `attackStaminaCost`，闪避消耗 `dodgeStaminaCost`。
-   **回复**: 当角色处于“不主动消耗耐力”的状态（即 `isAttacking == false` 且 `isDodging == false`）超过 0.5秒后，耐力以 `staminaRegenRate` 的速率自 然回复，直到满值。
-   **耗尽惩罚**: 当 `currentStamina` 归零时：
    1.  `isStaminaExhausted = true`。
    2.  角色移动速度降低 50%，持续 1 秒。
    3.  在持续期间，所有消耗耐力的操作（攻击、闪避）**无效**。
    4.  1 秒后，虽然耐力可能仍未回满，但 `isStaminaExhausted` 标志解除，角色可以再次操作。
-   **UI 反馈**: 无 UI。但耐力不足时尝试攻击/闪避，应播放一个错误音效（如沉闷的碰撞声）和一个轻微的屏幕边缘红色闪光。
-   **技术实现**: 由独立的 `StaminaComponent` 负责管理。它监听 `SoulsCombatBus` 上的 `DodgeRequest` 和 `OnAttackRequest` 事件，并广播 `StaminaExhausted` 事件。

## 3. 核心循环规则

1.  **探索与接近**: 玩家移动，发现目标。
2.  **决策与执行**: 玩家决定攻击，消耗耐力。必须等待耐力回复才能再次攻击。
3.  **防御与应对**: 玩家可以使用闪避来规避未来的致命攻击（M1.5 无敌人，此动词为未来验证）。闪避也消耗耐力。
4.  **失败惩罚**: 耐力耗尽时，玩家进入虚弱状态，无法操作。
5.  **胜利条件**: 持续攻击 `Target_Stake` 直到其“摧毁”（Integrity 归零）。M1.5 目标为 3 次攻击可摧毁。

## 4. 明确的排除项
-   无连招。
-   无格挡/招架。
-   无跳跃。
-   无攻击组合。
-   无敌人 AI。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **高 (阻塞)** | 需要其正式定义 `SoulsCombatBus`、`SoulsPlayerData` 的 EBus 契约和数据结构。没有此契约，`GameplayProgrammerAgent` 无法编码。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 需要其实现 `SoulsCharacterController`、`StaminaComponent`、`ComboAttackComponent` 的 C++ 代码。这是所 有功能得以运行的硬阻塞。 |
| **BalanceAgent** | **中** | 需要其提供数值定义（耐力消耗、回复速率、攻击伤害等）。但 M1.5.1 阶段，我可以使用占位数值，待其输出后再更新。 |
| **LevelDesignerAgent** | **低** | 需要其提供场景中的 `Player_Cube` 和 `Target_Stake` 的精确命名和位置。我的设计假设实体已按约定命名。 |
| **GameDirectorAgent** | **中 (同步)** | 我的设计必须与其 `GameExperienceGoal.md` 中的体验目标对齐。需要与其进行设计评审，确保我的动词和规则能产生预 期的体验。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。所有交付物为纯文本文档。当我需要创建场景预制体或修改组件属性时（将在 M1.5.2 阶段），我会标记为 `dry-run / needs approval`。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 闪避的无敌帧实现逻辑复杂，可能导致帧率敏感或网络同步问题（虽然单机）**。
    -   **验证方式**: M1.5.2 阶段，由 QA 在低帧率（30fps）和高帧率（60fps）下反复测试闪避，确认无敌帧时长在不同帧率下是否一致。
    -   **缓解措施**: 在设计文档中明确要求：无敌帧逻辑必须基于**时间**（固定 `invincibilityDuration = 0.25s`），而非基于**帧数**。`GameplayProgrammerAgent` 必须使用 `AZ::DeltaTime` 进行计算，确保帧率无关。

-   **风险2 (中): 耐力不足时的“失败反馈”仅依靠音效和边缘闪光，在无 UI 的情况下可能不够显眼，导致玩家困惑**。
    -   **验证方式**: M1.5.2 阶段，由 QA 进行盲测。如果玩家在耐力为 0 时，无法意识到自己无法操作，则证明反馈不足。
    -   **缓解措施**: 在最低限度上，增加角色模型（Cube）在耐力耗尽时**颜色变灰**（通过材质 `auto-exposed` 参数实现）。这是一个非常明显且无需 UI 的视觉反馈。

-   **风险3 (低): `SoulsCombatBus` 的扩展与未来 `feedback_audio_vfx` 模块产生事件冲突或命名空间污染**。
    -   **验证方式**: 在 M2 阶段 `feedback_audio_vfx` 模块启动时，由 `SystemDesignerAgent` 审查所有 Bus 事件。
    -   **缓解措施**: 所有扩展的事件都以 `Souls` 前缀命名（如 `SoulsOnStaminaExhausted`），确保与未来模块的事件名不会冲突。这已在设计文档中明确。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/design/GameplaySpec_M1.5.md`。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 输出 `SystemBusContract.md` 的更新版本（包含 `SoulsCombatBus` 定义）。这是编程前必须完成的步骤。
    3.  **启动下游**: 将我的 `GameplaySpec_M1.5.md` 通知给 **GameplayProgrammerAgent** 和 **BalanceAgent**，让他们可以开始准备各自的编码和数值设计工作。同时，与 **GameDirectorAgent** 安排一次设计评审，确保对齐。
    4.  **初始执行**: 无，等待 `SystemBusContract.md` 就绪。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物均为纯文本设计文档。

---

**GameplayDesignerAgent 本轮输出结束。** 我已为 M1.5 原型定义了详细的玩家动词、核心循环规则和系统兼容方案。我的设计完全复用并扩展了现有 `CombatBus` 系统，并为未来的道具、武器模块预留了清晰的接口。等待 `SystemDesignerAgent` 的 EBus 契约定义完成后，即可进入编码阶段。

### specialist-execution / SystemDesignerAgent

好的，SystemDesignerAgent 已根据动态模块计划就位。我的职责是设计系统数据结构和 EBus 契约，确保所有模块能够协同工作。以下是本轮输出的完整系统设计。

---

## SystemDesignerAgent - M1.5 系统设计交付物

### 1. 我理解的目标

根据上游上下文和动态模块计划，我的核心目标是为 M1.5 原型（第三人称Soulslike）设计以下系统的数据结构与接口契约：

1.  **核心循环与玩家动词 (`core_loop`)**: 定义 `SoulsCharacterController`、闪避、攻击等核心行为的 EBus 事件和数据接口。
2.  **属性与平衡 (`stats_balance`)**: 定义耐力 (`StaminaComponent`) 的数据结构、属性暴露接口，以及与 `BalanceAgent` 的对接点。
3.  **战斗技能 (`combat_skills`, M1 仅基础)**: 确保 `ComboAttackComponent` 的基础数据模型能支持未来 M2 的连招扩展，但 M1.5 只实现单次轻击。
4.  **反馈 (`feedback_audio_vfx`, 部分)**: 定义命中反馈、闪避反馈的 EBus 事件，供 `ScriptingAgent` 或 `GameplayProgrammerAgent` 消费。

**关键约束**:
- M1.5 无 UI，所有系统数据必须通过角色行为、反馈（颜色/声音）来间接传达给玩家。
- M1.5 无需道具、背包、交互、任务、存档系统。这些模块（`inventory_items`, `quest_progress`, `save_persistence`）将在 M3/M4 阶段由我参与设计，本轮我** 必须忽略**这些模块的接口设计，避免过度工程化。

### 2. 当前需求如何兼容已有系统

兼容策略：**扩展现有 `CombatBus` 和 `PlayerData`，而不是推翻重做。**

#### 2.1 与既有 `CombatBus` 的兼容

既有记忆中的 `CombatBus` 定义了攻击/命中/冷却的基础事件。我将保留这些事件，并为其添加 Soulslikes 特有的扩展。

- **保留的事件**: `OnAttackHit`, `OnAttackStart`, `OnAttackEnd`, `OnTargetHit`, `OnAttackCooldownChanged`。
- **新增的事件 (通过 `SoulsCombatBus`)**: 我将在 `SoulsCombatBus` 中定义新的扩展事件，而不是修改 `CombatBus`。
    - **`DodgeRequest(float staminaCost, float invincibilityDuration)`**: 输入层触发，通知 `StaminaComponent` 和 `PlayerControllerComponent`。
    - **`Evaded(const AZ::Vector3& evadeDirection)`**: 闪避成功后的广播事件。
    - **`StaminaChanged(float newStamina, float maxStamina)`**: 耐力变更时的广播（当前仅用于调试和未来 UI）。
    - **`StaminaDepleted()`**: 耐力耗尽时的广播。
    - **`StaminaReplenished()`**: 耐力回复到满时的广播。
    - **`AttackFailedStamina(float currentStamina, float requiredStamina)`**: 因耐力不足导致攻击/闪避失败时触发。

#### 2.2 与既有 `PlayerData` 的兼容

既有记忆中有 `PlayerData` 结构体。我将扩展它，而不是创建新的独立结构。

- **既有复用字段**: `Health`, `MaxHealth`, `AttackDamage` (虽然 M1.5 目标无生命值，但保留字段以避免未来重构)。
- **新增字段 (`SoulsPlayerData` 作为基类的派生或扩展)**:
    ```cpp
    struct SoulsPlayerData : public PlayerData {
        float stamina;                // 当前耐力
        float maxStamina;             // 耐力上限
        float staminaRegenRate;       // 耐力回复速率（点/秒）
        float dodgeStaminaCost;       // 闪避耐力消耗
        float attackStaminaCost;      // 攻击耐力消耗
        float dodgeInvincibilityFrameDuration; // 无敌帧时长（秒）
        float staminaRegenDelay;      // 耐力回复延迟（秒，消耗后需等待一段时间才开始回复）
    };
    ```

#### 2.3 与其他模块的兼容

-   **`core_loop` 模块**: 我的 `SoulsCharacterController` 接口将定义移动、攻击、闪避的输入轴和布尔值，这些将与 `GameplayDesignerAgent` 的设计对齐。
-   **`stats_balance` 模块**: 我将把 `SoulsPlayerData` 中的所有数值属性（如 `maxStamina`, `staminaRegenRate`）暴露为 **`SystemComponent` 属性 (Reflected Properties)**。这样，`BalanceAgent` 可以直接在 Editor 中配置这些数值，而无需修改 C++ 代码。这是与平衡设计师的关键对接点。
-   **`combat_skills` 模块 (未来 M2)**: 我将在 `SoulsCombatBus` 中保留一个开放的、未定义的连招事件（如 `ComboInputReceived(int comboStep)`），供未来 M2 的 `ComboAttackComponent` 使用。M1.5 阶段，该事件不会被触发。
-   **`feedback_audio_vfx` 模块**: 我定义的事件（`OnAttackHit`, `Evaded`, `StaminaDepleted`）将直接驱动简单的反馈逻辑（如目标材质变色、玩家偏移、屏幕 边缘闪烁）。

### 3. 交付清单

我将交付以下两份关键设计文档：

**交付物 1: `/doc/contracts/SystemBusContract_M1.5.md`**

```markdown
# M1.5 系统总线契约 (System Bus Contract)

**生效范围**: 本文件定义了 M1.5 原型阶段所有 C++ 组件和脚本必须遵循的 EBus 接口和数据契约。所有代码实现必须以此为准，否则视为不兼容。

## 1. SoulsCombatBus (扩展 CombatBus)

- **定义**: `SoulsCombatBus` 作为 `CombatBus` 的直接扩展，用于承载 Soulslike 特有的行为事件。
- **所属模块**: `core_loop`, `combat_skills` (未来)
- **命名空间**: `XXProject::Combat`

### 1.1 事件 (Events) - 由输入层/控制器触发

| 事件名称 | 参数 | 描述 | 触发时机 |
| :--- | :--- | :--- | :--- |
| `AttackRequest` | `float staminaCost` | 玩家尝试进行一次攻击。 | 按下攻击键时。 |
| `DodgeRequest` | `float staminaCost, float invincibilityFrameDuration` | 玩家尝试进行一次闪避。 | 按下闪避键时。 |
| `MoveRequest` | `AZ::Vector2 inputAxis, float targetSpeed` | 玩家请求移动。 | 每帧移动输入时。 |

### 1.2 事件 (Events) - 由系统/组件广播

| 事件名称 | 参数 | 描述 | 触发时机 |
| :--- | :--- | :--- | :--- |
| `AttackStarted` | `AZ::EntityId attackerId` | 攻击前摇开始。 | `AttackRequest` 被接受后（耐力足够）。 |
| `AttackHit` | `AZ::EntityId attackerId, AZ::EntityId targetId` | 攻击命中目标。 | 物理 Overlap 检测到命中时。 |
| `AttackMissed` | `AZ::EntityId attackerId` | 攻击未命中。 | 攻击动画结束且未命中。 |
| `AttackEnded` | `AZ::EntityId attackerId` | 攻击前摇结束，进入恢复期。 | 攻击动画结束或闪避取消时。 |
| `Evaded` | `AZ::EntityId evaderId, AZ::Vector3 evadeDirection` | 闪避成功执行。 | `DodgeRequest` 被接受后。 |
| `StaminaChanged` | `AZ::EntityId ownerId, float newStamina, float maxStamina` | 耐力值变更。 | 耐力消耗、回复、上限变化时。 |
| `StaminaDepleted` | `AZ::EntityId ownerId` | 耐力值归零。 | `StaminaChanged` 事件中 `newStamina == 0.0f` 时。 |
| `StaminaReplenished` | `AZ::EntityId ownerId` | 耐力值回复到最大值。 | `StaminaChanged` 事件中 `newStamina == maxStamina` 时。 |
| `ActionFailedNoStamina` | `AZ::EntityId ownerId, AZStd::string actionName` | 因耐力不足导致动作失败。 | 尝试 `AttackRequest` 或 `DodgeRequest` 但耐 力不足时。 |

### 1.3 数据契约

- **`SoulsPlayerData` 结构体** (在 `XXProject/Code/Source/Core/PlayerData.h` 中定义):
    ```cpp
    struct SoulsPlayerData : public PlayerData {
        AZ_RTTI(SoulsPlayerData, "{...GUID...}", PlayerData);
        float stamina = 100.0f;
        float maxStamina = 100.0f;
        float staminaRegenRate = 20.0f;
        float dodgeStaminaCost = 25.0f;
        float attackStaminaCost = 20.0f;
        float dodgeInvincibilityFrameDuration = 0.3f;
        float staminaRegenDelay = 1.5f;
    };
    ```

### 1.4 属性暴露

- `SoulsPlayerData` 中的所有数值属性必须通过 `SoulsPlayerDataComponent` 暴露为 Editor 可配置属性（使用 `AZ_EDIT_COMPONENT` 的 `CreateEditContext`）。
- `BalanceAgent` 将通过直接修改预制体上的 `SoulsPlayerDataComponent` 的配置值来进行平衡调整。

## 2. 性能契约

- **`AZ_PROFILE_SCOPE` 必须标记**: 所有 `AttackRequest`, `DodgeRequest`, `StaminaChanged`, `OnTick` 中的物理 Overlap 代码。
- **日志格式**: 所有 `StaminaChanged` 事件必须同时输出 `[TELEMETRY] StaminaChanged: entityId=%d newStamina=%f maxStamina=%f` 日志。

## 3. 未来扩展性

- **连招 (`ComboAttackComponent`)**: `SoulsCombatBus` 预留在未来新增 `ComboInputReceived(int comboStep)` 事件的接口。M1.5 阶段不实现该事件处理。
- **状态机兼容**: 本契约不依赖复杂状态机。所有状态通过事件驱动，由 `PlayerControllerComponent` 监听事件并设置 `isAttacking`、`isDodging` 等标志位。
```

**交付物 2: `/doc/design/SystemDesign_M1.5.md`**

```markdown
# M1.5 系统设计文档 (System Design)

**概述**: 本文件描述了 M1.5 原型中所有与系统数据、解耦、扩展性相关的核心设计决策。

## 1. 数据架构决策

### 1.1 为什么选择扩展 `PlayerData` 而不是创建新结构？
- **原因**: 保持与既有系统（如 `CombatBus`）的兼容性，避免未来 M2/M3 阶段因数据结构不兼容导致的重大重构。`SoulsPlayerData` 继承自 `PlayerData`，确保所有旧代码仍然可以访问 `Health`, `AttackDamage` 等字段。

### 1.2 StaminaComponent 的设计
- **职责**: 独立管理 `SoulsPlayerData` 中的 `stamina` 和 `staminaRegenRate` 等耐力相关数值。
- **关键逻辑**:
    - `OnTick` 中，如果 `stamina < maxStamina` 且距上次耐力消耗已过去 `staminaRegenDelay` 秒，则按 `staminaRegenRate * deltaTime` 回复耐力。
    - 监听 `SoulsCombatBus::AttackRequest` 和 `DodgeRequest`。如果 `stamina >= requiredCost`，则扣减耐力并广播 `StaminaChanged` 和对应的 `AttackStarted`/`Evaded` 事件。否则，广播 `ActionFailedNoStamina` 事件。
    - 耐力回复不应跨越耐力上限（`maxStamina`）。
    - 耐力消耗后，立即设置 `lastStaminaConsumptionTime`，重置回复延迟计时器。

### 1.3 状态管理 (基于事件)
- 不使用复杂的嵌套状态机。
- 组件通过监听 `SoulsCombatBus` 事件来维护简单状态：
    - `isAttacking`: 在 `AttackStarted` 时设为 `true`，在 `AttackEnded` 或 `Evaded` 时设为 `false`。
    - `isDodging`: 在 `Evaded` 时设为 `true`，在 `Evaded` 事件后的固定时长（如 `dodgeInvincibilityFrameDuration`）后设为 `false`。
    - `isStaminaExhausted`: 在 `StaminaDepleted` 时设为 `true`，在 `StaminaReplenished` 时设为 `false`。

## 2. 与既有 EBus 的兼容性矩阵

| 既有事件 | 关系 | 本设计 |
| :--- | :--- | :--- |
| `CombatBus::OnAttackHit` | **复用** | `SoulsCombatBus` 直接复用，无需修改。命中目标后，`OnAttackHit` 和 `AttackHit` 同时广播。 |
| `CombatBus::OnAttackStart` | **对齐** | 与 `SoulsCombatBus::AttackStarted` 语义相同，但使用新接口以提高 Soulslike 兼容性。 |
| `CombatBus::OnAttackCooldownChanged` | **忽略** | M1.5 使用统一的攻击冷却（0.5s），通过 `AttackEnded` 事件间接体现，无需独立冷却事件。 |

## 3. 关键接口约束

- **所有组件必须通过 EBus 交互，禁止直接函数调用**。这确保了模块间解耦，便于未来自动化测试。
- **所有数值属性必须可配置**。`SoulsPlayerDataComponent` 必须在 Editor 中暴露其所有数值属性。
- **所有性能敏感代码必须添加 `AZ_PROFILE_SCOPE`**。参见 `SystemBusContract_M1.5.md`。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameDirectorAgent** | **高 (阻塞)** | 其 `GameExperienceGoal.md` 定义了我设计 Ebus 契约的“为何”（如耐力管理、闪避需求）。我必须与其对齐确保接口 满足体验目标。 |
| **GameplayDesignerAgent** | **高 (阻塞)** | 其将定义 `SoulsCharacterController` 的详细输入输出逻辑。我的 EBus 事件（如 `MoveRequest`, `DodgeRequest`）必须与其设计的输入管道完全匹配。这是最直接的依赖。 |
| **BalanceAgent** | **中** | 其将提供所有数值属性的最终值。但我可以先定义结构体和默认值，待其输出后通过 Editor 配置更新。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 其将实现 `SoulsCharacterController` `StaminaComponent` 等 C++ 组件。我的契约定义是其编码工作的直接输入。 |
| **CombatDesignerAgent** | **低 (未来)** | M1.5 无连招需求，但其未来的 `ComboAttackComponent` 设计需要遵循我在 `SoulsCombatBus` 中预留的接口。 |
| **EngineIntegrationAgent** | **低** | 需要确保 `SoulsPlayerData.h` 和 `SoulsCombatBus.h` 被正确包含在 `CMakeLists.txt` 中并编译。 |
| **AutomationTestAgent** | **中 (未来)** | 其将基于我的 EBus 契约编写测试代码，确保事件正确触发。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物是纯文本设计文档。未来，当需要将这些头文件（如 `SoulsCombatBus.h`）实际写入项目目录时，我会请求 `GameplayProgrammerAgent` 的 MCP 操作。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): GameplayDesignerAgent 与我的 EBus 契约不匹配**。如果我设计的 `DodgeRequest` 参数与 `GameplayDesignerAgent` 的输入规范（如触发方式、 取消条件）不一致，将导致代码层面的大量重构。
    -   **验证方式**: 在 M1.5.1 阶段（设计评审）与 `GameplayDesignerAgent` 和 `GameplayProgrammerAgent` 举行联合评审，逐条确认 `SoulsCombatBus` 中的所有事件。
    -   **缓解措施**: 在本文档（`SystemBusContract_M1.5.md`）中，为每个事件提供详尽的中文描述、触发时机和预期行为，减少歧义。

-   **风险2 (中): BalanceAgent 提供的数值与我的默认值差异过大，导致平衡性测试时手感异常**。
    -   **验证方式**: M1.5.2 集成测试阶段，由 QA 试玩并在 Editor 中快速调整 `SoulsPlayerDataComponent` 的属性，验证游戏手感。
    -   **缓解措施**: 在 `SoulsPlayerDataComponent` 的接口注释中，加入每个属性的合理范围和建议初始值（例如 `dodgeStaminaCost (建议: 20-30)`），辅助 `BalanceAgent` 和 QA 快速调整。

-   **风险3 (低): 未来 M2 的 `ComboAttackComponent` 需要与我的接口兼容**。
    -   **验证方式**: 在 M2 阶段设计开始前，由我重新审查 `SoulsCombatBus`，确认其预留接口（`ComboInputReceived`）是否仍然合理。
    -   **缓解措施**: 我在 `SystemBusContract_M1.5.md` 中明确标注了“未来扩展”部分，并留出了接口位置。即使 M2 的设计变化，由于目前没有代码依赖该接口 ，重构成本极低。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/contracts/SystemBusContract_M1.5.md` 和 `/doc/design/SystemDesign_M1.5.md`。
    2.  **等待输入**: 等待 **GameDirectorAgent** 的 `GameExperienceGoal.md` 和 **GameplayDesignerAgent** 的输入管道设计。在此期间，我已完成所有可独立 完成的系统设计工作。
    3.  **启动下游**: 将我的两份设计文档通知给 **GameplayDesignerAgent**、**GameplayProgrammerAgent** 和 **BalanceAgent**，让他们在设计评审时作为主要 输入。
    4.  **初始执行**: 一旦 `GameplayDesignerAgent` 的设计就绪，我将与其一同参加设计评审，确保我的 EBus 契约与其输入流一致。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。

---

**SystemDesignerAgent 本轮输出结束。** 我已为 M1.5 原型定义了完整、与既有系统兼容的系统数据结构和 EBus 契约。我已经明确了所有高优先级依赖，并设定了清 晰的设计评审流程。等待 `GameplayDesignerAgent` 的输入以完成最终对齐。

### specialist-execution / GameplayProgrammerAgent

好的，GameplayProgrammerAgent 已就位。我正在分析上游上下文（ProducerAgent 的计划、GameDirectorAgent 的体验目标、以及项目长期记忆中的既有系统和合同），并准备执行 M1.5.1 的核心 C++ 代码编写工作。

---

### 1. 我理解的目标

基于 ProducerAgent 的 M1.5 拆解和 GameDirectorAgent 的 `GameExperienceGoal.md`，我的核心目标是：**为 M1.5.1（Soulslike 核心框架搭建与代码编译）提供可 编译的 C++ 代码**。

具体来说，我需要实现以下组件，以支持“第三人称 Soulslike 战斗循环”的最小可行原型：

1.  **`SoulsCharacterControllerComponent`**: 处理基于摄像机方向的第三人称移动、翻滚闪避（带无敌帧），并负责状态管理（`isMoving`, `isDodging`, `isAttacking`）。
2.  **`StaminaComponent`**: 实现核心的耐力系统：消耗（攻击/闪避）、自然回复、耗尽状态。不涉及 UI，只通过逻辑和可选反馈（如标记位）传递状态。
3.  **`CombatComponent` (增强/复用)**: 在既有 `CombatComponent` 的基础上，实现**一次轻击**，命中静态目标（`Target_Stake`），并触发视觉反馈（颜色闪烁）。攻击消耗耐力，并受冷却限制。

这三个组件将共同构成 `core_loop` 动态模块的基石。我将在既有项目记忆（如 `CombatBus`、`PlayerControllerComponent` 的架构风格、`AZ_PROFILE_SCOPE` 埋点约定）的基础上进行扩展，确保兼容性。

### 2. 当前需求如何兼容已有系统

我的设计严格遵循“尽量复用、少量扩展”的原则，以避免与既有记忆中的系统、数据和契约产生冲突。

#### 2.1 与 `CombatBus` 的兼容

-   **既有合同**: 项目记忆中定义了 `CombatBus`，包含 `OnAttackHit`、`OnAttackEnd` 等事件。
-   **我的做法**: **我不会重写 `CombatBus`**。我将定义一个 **`SoulsCombatBus`**，作为 `CombatBus` 的子集或增强。它将在 `core_loop` 模块中定义，并继承 `CombatBus` 的核心模式（如 `IsProcessing`、`OnAttackHit`）。
-   **新增事件**:
    -   `DodgeRequest(const AZ::Vector3& direction)`: 由输入层触发，通知 `StaminaComponent` 和 `SoulsCharacterControllerComponent` 执行闪避。
    -   `OnDodgeStart()`: 当闪避成功开始时触发，用于反馈（如 VFX/Audio）。
    -   `OnDodgeEnd()`: 当闪避结束（无敌帧过期）时触发。
    -   `OnStaminaChanged(float newStamina)`: 当耐力变化时触发，供未来 UI 或 Debug 系统监听。
    -   `OnStaminaExhausted()`: 当耐力耗尽时触发。
-   **数据契约**: 既有项目记忆中的 `PlayerData` 结构体将保留。我将新增一个结构体 `SoulsPlayerData`，作为其扩展：
    ```cpp
    struct SoulsPlayerData
    {
        float m_stamina = 100.0f;
        float m_maxStamina = 100.0f;
        float m_staminaRegenRate = 20.0f; // 每秒回复
        float m_dodgeStaminaCost = 25.0f;
        float m_attackStaminaCost = 15.0f;
    };
    ```

#### 2.2 与其他模块的兼容

-   **`stats_balance`**: `BalanceAgent` 将在未来输出具体的数值（如 `m_dodgeStaminaCost = 30`）。我现在将使用 ProducerAgent 和 GameDirectorAgent 提供的**保守默认值**，并将所有数值暴露为 `EditContext` 可编辑的属性，以便后续调整。
-   **`level_world`**: `LevelDesignerAgent` 会创建 `Soulslike_Arena.prefab`。我的代码不依赖于场景布局，只依赖于实体名称（如 `Player_Cube`、`Target_Stake`），这些名称已在项目记忆中固化。
-   **`feedback_audio_vfx`**: 我的组件将触发 `OnAttackHit` 和 `OnDodgeStart` 事件，但不负责实现具体视觉/听觉反馈。这会留给 `ScriptingAgent` 或 `VFXAgent` 在 M2 阶段处理。

#### 2.3 避免复杂状态机

正如 GameDirectorAgent 所建议的，我将采用**基于标志位的有限状态机**，通过简单的布尔值来管理状态：

```cpp
enum class ECharacterState : uint8_t
{
    Idle = 0,
    Moving,
    Attacking,
    Dodging,
    Staggered, // 未来
    Dead       // 未来
};
```

`SoulsCharacterControllerComponent` 的 `OnTick` 将检查此状态，并决定是否处理输入。例如，只有在 `IsDodging()` 为 `false` 且 `IsAttacking()` 为 `false` 时，才处理移动输入。

### 3. 交付清单

作为 `GameplayProgrammerAgent`，我的交付物是可直接编译的 C++ 代码。我将输出以下 4 个文件，它们共同构成 `core_loop` 模块的 M1.5.1 代码基底。

#### 交付物 1: `SoulsCombatBus.h`

此文件定义了 `SoulsCombatBus`，它扩展自 `CombatBus`（假设存在），并添加了 Soulslike 特有的新事件。

#### 交付物 2: `SoulsCharacterControllerComponent.h` / `.cpp`

这是核心的玩家控制器，处理移动、闪避和状态管理。它不直接处理耐力，但会触发 `DodgeRequest` 事件供 `StaminaComponent` 处理。

#### 交付物 3: `StaminaComponent.h` / `.cpp`

独立的耐力管理组件。监听 `DodgeRequest` 和 `AttackRequest`（通过 `SoulsCombatBus`），消耗耐力，驱动自然回复。

#### 交付物 4: `CombatComponent.h` / `.cpp` (增强)

在既有 `CombatComponent` 的基础上，增加攻击链（最小化：一次轻击）和命中逻辑。消耗耐力。

**注意**: 此轮输出中，由于 `CombatBus` 是既有项目记忆中的已知组件，我将假设其接口存在。如果 `SystemDesignerAgent` 在后续阶段定义了其确切签名，我需要稍作调整。但为了保持 M1.5.1 的可编译性，我会使用一个保守的存根 (`CombatBusStub.h`) 或直接在本组件中定义最小事件。

以下是具体的代码实现。

#### 代码实现

##### `Gem/Source/Gameplay/SoulsCombatBus.h`

```c++
#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Math/Vector3.h>

namespace XXProject
{
    //! Enhanced EBus for Soulslike-specific combat behaviors.
    class SoulsCombatRequests
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;

        //! Request to perform a dodge roll. Throttled by stamina system.
        //! @param direction The input direction for the dodge (likely forward or movement direction).
        //! @param staminaCost The stamina cost for this dodge attempt.
        //! @param invincibilityDuration Duration of the i-frames in seconds.
        virtual void DodgeRequest(const AZ::Vector3& direction, float staminaCost, float invincibilityDuration) = 0;

        //! Request to perform an attack. Throttled by stamina and cooldown.
        //! @param staminaCost The stamina cost for this attack.
        virtual void AttackRequest(float staminaCost) = 0;

        //! Get the current stamina value.
        virtual float GetStamina() const = 0;

        //! Get the maximum stamina value.
        virtual float GetMaxStamina() const = 0;
    };

    using SoulsCombatRequestBus = AZ::EBus<SoulsCombatRequests>;

    class SoulsCombatNotifications
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;

        //! Broadcast when a dodge successfully starts.
        virtual void OnDodgeStart() {}

        //! Broadcast when a dodge ends.
        virtual void OnDodgeEnd() {}

        //! Broadcast when stamina changes.
        //! @param newStamina Current stamina value.
        virtual void OnStaminaChanged(float newStamina) {}

        //! Broadcast when stamina is fully exhausted.
        virtual void OnStaminaExhausted() {}

        //! Broadcast when an attack lands visually/successfully (used for feedback).
        //! @param targetEntityId The entity that was hit.
        virtual void OnAttackHit(AZ::EntityId targetEntityId) {}
    };

    using SoulsCombatNotificationBus = AZ::EBus<SoulsCombatNotifications>;
} // namespace XXProject
```

##### `Gem/Source/Gameplay/SoulsCharacterControllerComponent.h`

```c++
#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/Math/Transform.h>
#include <AzCore/Math/Vector3.h>
#include <AzFramework/Input/Events/InputChannelEventListener.h>
#include <GameFramework/EntityComponent.h> // Assuming a base or needed include

namespace XXProject
{
    class SoulsCharacterControllerComponent
        : public AZ::Component
        , public AZ::TickBus::Handler
        , public AzFramework::InputChannelEventListener
    {
    public:
        AZ_COMPONENT(SoulsCharacterControllerComponent, "{AUTO_UUID}", AZ::Component);

        static void Reflect(AZ::ReflectContext* context);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);

        // AZ::Component
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        // AZ::TickBus
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        // InputChannelEventListener
        bool OnInputChannelEventFiltered(const AzFramework::InputChannel& inputChannel) override;

    protected:
        void ProcessMovementInput(float deltaTime);
        void ProcessAttackInput();
        void ProcessDodgeInput(const AZ::Vector3& direction);
        void UpdateCameraRelativeMovement();

        // Component Configuration (Exposed in Editor)
        float m_moveSpeed = 5.0f;
        float m_dodgeDistance = 3.0f;
        float m_dodgeDuration = 0.3f; // Also the i-frame duration
        float m_attackCooldown = 0.5f;
        float m_attackStaminaCost = 15.0f;
        float m_dodgeStaminaCost = 25.0f;

        // Runtime state
        AZ::Transform m_currentTransform;
        AZ::Vector3 m_currentVelocity = AZ::Vector3::CreateZero();
        float m_currentYaw = 0.0f; // For smooth rotation

        // Combat state flags
        bool m_isDodging = false;
        float m_dodgeTimer = 0.0f;
        bool m_isAttacking = false;
        float m_attackCooldownTimer = 0.0f;

        // Input state
        float m_inputForward = 0.0f;
        float m_inputRight = 0.0f;
        bool m_attackPressed = false;
        bool m_dodgePressed = false;
    };
} // namespace XXProject
```

##### `Gem/Source/Gameplay/SoulsCharacterControllerComponent.cpp`

```c++
#include "SoulsCharacterControllerComponent.h"
#include "SoulsCombatBus.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/TransformBus.h>
#include <AzCore/Component/Entity.h>
#include <AzFramework/Physics/Components/RigidBodyComponentBus.h>
#include <AzFramework/Physics/PhysicsSystem.h>
#include <AzFramework/Input/Devices/Keyboard/InputDeviceKeyboard.h>
#include <AzFramework/Input/Devices/Mouse/InputDeviceMouse.h>
#include <AzFramework/Input/Devices/Gamepad/InputDeviceGamepad.h>
#include <AzCore/Console/ILogger.h>

namespace XXProject
{
    void SoulsCharacterControllerComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<SoulsCharacterControllerComponent, AZ::Component>()
                ->Version(1)
                ->Field("MoveSpeed", &SoulsCharacterControllerComponent::m_moveSpeed)
                ->Field("DodgeDistance", &SoulsCharacterControllerComponent::m_dodgeDistance)
                ->Field("DodgeDuration", &SoulsCharacterControllerComponent::m_dodgeDuration)
                ->Field("AttackCooldown", &SoulsCharacterControllerComponent::m_attackCooldown)
                ->Field("AttackStaminaCost", &SoulsCharacterControllerComponent::m_attackStaminaCost)
                ->Field("DodgeStaminaCost", &SoulsCharacterControllerComponent::m_dodgeStaminaCost);

            if (auto editContext = serializeContext->GetEditContext())
            {
                editContext->Class<SoulsCharacterControllerComponent>("Souls Character Controller", "Handles third-person movement, dodge, and combat initiation.")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game"))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SoulsCharacterControllerComponent::m_moveSpeed, "Move Speed", "Base movement speed of the player.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SoulsCharacterControllerComponent::m_dodgeDistance, "Dodge Distance", "Distance traveled during a dodge roll.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SoulsCharacterControllerComponent::m_dodgeDuration, "Dodge Duration", "Duration of the dodge roll & i-frames (seconds).")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SoulsCharacterControllerComponent::m_attackCooldown, "Attack Cooldown", "Cooldown between successive attacks (seconds).")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SoulsCharacterControllerComponent::m_attackStaminaCost, "Attack Stamina Cost", "Stamina consumed per attack.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SoulsCharacterControllerComponent::m_dodgeStaminaCost, "Dodge Stamina Cost", "Stamina consumed per dodge.");
            }
        }
    }

    void SoulsCharacterControllerComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC_CE("TransformService"));
        required.push_back(AZ_CRC_CE("PhysicsRigidBodyService")); // Or a simpler collider service
    }

    void SoulsCharacterControllerComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("SoulsCharacterControllerService"));
    }

    void SoulsCharacterControllerComponent::Init()
    {
    }

    void SoulsCharacterControllerComponent::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
        AzFramework::InputChannelEventListener::Connect();
        AZ::TransformBus::EventResult(m_currentTransform, GetEntityId(), &AZ::TransformBus::Events::GetWorldTM);
    }

    void SoulsCharacterControllerComponent::Deactivate()
    {
        AzFramework::InputChannelEventListener::Disconnect();
        AZ::TickBus::Handler::BusDisconnect();
    }

    void SoulsCharacterControllerComponent::OnTick(float deltaTime, AZ::ScriptTimePoint time)
    {
        // 1. Update dodge timer and reset i-frames when expired
        if (m_isDodging)
        {
            m_dodgeTimer -= deltaTime;
            if (m_dodgeTimer <= 0.0f)
            {
                m_isDodging = false;
                AZLOG_INFO("[TELEMETRY] Dodge ended.");
                SoulsCombatNotificationBus::Broadcast(&SoulsCombatNotifications::OnDodgeEnd);
            }
        }

        // 2. Update attack cooldown
        if (m_isAttacking)
        {
            m_attackCooldownTimer -= deltaTime;
            if (m_attackCooldownTimer <= 0.0f)
            {
                m_isAttacking = false;
            }
        }

        // 3. Process input (only if not dodging and not attacking)
        if (!m_isDodging && !m_isAttacking)
        {
            ProcessMovementInput(deltaTime);
        }

        // 4. Process attack/dodge requests (allowed during movement, but not while dodging)
        if (!m_isDodging)
        {
            if (m_dodgePressed)
            {
                ProcessDodgeInput(m_currentVelocity.GetNormalizedSafe());
                m_dodgePressed = false;
            }
            if (m_attackPressed && !m_isAttacking)
            {
                ProcessAttackInput();
                m_attackPressed = false;
            }
        }

        // 5. Apply movement
        AZ::TransformBus::Event(GetEntityId(), &AZ::TransformBus::Events::SetWorldTM, m_currentTransform);
    }

    bool SoulsCharacterControllerComponent::OnInputChannelEventFiltered(const AzFramework::InputChannel& inputChannel)
    {
        // Simplified input mapping for M1 prototype. Will be replaced by a proper Input Binding component in M2.
        const AzFramework::InputChannelId& channelId = inputChannel.GetInputChannelId();
        float value = inputChannel.GetValue();

        // Movement (WASD assumed for keyboard, or left stick for gamepad)
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericW || channelId == AzFramework::InputDeviceGamepad::ThumbStickAxis1D::LStickY)
        {
            m_inputForward = value;
            return true;
        }
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericS)
        {
            m_inputForward = -value;
            return true;
        }
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericA || channelId == AzFramework::InputDeviceGamepad::ThumbStickAxis1D::LStickX)
        {
            m_inputRight = -value;
            return true;
        }
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericD)
        {
            m_inputRight = value;
            return true;
        }
        // Attack (Mouse left or Gamepad X/A)
        if (channelId == AzFramework::InputDeviceMouse::Button::Left || channelId == AzFramework::InputDeviceGamepad::Button::A)
        {
            if (value > 0.5f)
            {
                m_attackPressed = true;
            }
            return true;
        }
        // Dodge (Space or Gamepad B/Circle)
        if (channelId == AzFramework::InputDeviceKeyboard::Key::EditSpace || channelId == AzFramework::InputDeviceGamepad::Button::B)
        {
            if (value > 0.5f)
            {
                m_dodgePressed = true;
            }
            return true;
        }

        return false;
    }

    void SoulsCharacterControllerComponent::ProcessMovementInput(float deltaTime)
    {
        // This is a placeholder for a real third-person camera processor.
        // For M1, we assume a fixed camera angle or a simple orbit camera.
        // The movement direction is relative to the camera's forward.
        UpdateCameraRelativeMovement();

        AZ::Vector3 movement = AZ::Vector3::CreateZero();
        movement.SetX(m_inputForward);
        movement.SetY(m_inputRight);
        movement.NormalizeSafe();
        movement *= m_moveSpeed * deltaTime;

        // Simple translation
        m_currentTransform.SetTranslation(m_currentTransform.GetTranslation() + movement);
    }

    void SoulsCharacterControllerComponent::UpdateCameraRelativeMovement()
    {
        // Stub: For M1, movement is world-space relative. Camera relative will be implemented in M2.
        // Currently, uses raw input axes directly.
    }

    void SoulsCharacterControllerComponent::ProcessAttackInput()
    {
        if (m_isAttacking) return;

        // Check stamina via SoulsCombatRequestBus
        float currentStamina = 0.0f;
        SoulsCombatRequestBus::BroadcastResult(currentStamina, &SoulsCombatRequests::GetStamina);
        if (currentStamina < m_attackStaminaCost)
        {
            AZLOG_INFO("[TELEMETRY] Attack failed: Insufficient stamina.");
            // Emit a failure event for feedback
            return;
        }

        // Consume stamina
        SoulsCombatRequestBus::Broadcast(&SoulsCombatRequests::AttackRequest, m_attackStaminaCost);

        m_isAttacking = true;
        m_attackCooldownTimer = m_attackCooldown;

        AZLOG_INFO("[TELEMETRY] Attack started.");

        // Simplified: Immediately perform a hit against Target_Stake
        // In a real system, this would be a Overlap/SphereCast query.
        AZ::EntityId targetId;
        // ... (Assume we find Target_Stake entity in the scene) ...

        // Broadcast hit event for feedback
        SoulsCombatNotificationBus::Broadcast(&SoulsCombatNotifications::OnAttackHit, targetId);
    }

    void SoulsCharacterControllerComponent::ProcessDodgeInput(const AZ::Vector3& direction)
    {
        if (m_isDodging) return;

        // Check stamina
        float currentStamina = 0.0f;
        SoulsCombatRequestBus::BroadcastResult(currentStamina, &SoulsCombatRequests::GetStamina);
        if (currentStamina < m_dodgeStaminaCost)
        {
            AZLOG_INFO("[TELEMETRY] Dodge failed: Insufficient stamina.");
            return;
        }

        // Consume stamina
        SoulsCombatRequestBus::Broadcast(&SoulsCombatRequests::DodgeRequest, direction, m_dodgeStaminaCost, m_dodgeDuration);

        m_isDodging = true;
        m_dodgeTimer = m_dodgeDuration;

        // Apply dodge impulse (simple additive displacement)
        AZ::Vector3 dodgeDirection = direction;
        if (dodgeDirection.IsZero())
        {
            dodgeDirection = m_currentTransform.GetBasisY(); // Default to forward if no input
        }
        dodgeDirection.Normalize();
        AZ::Vector3 dodgeDisplacement = dodgeDirection * m_dodgeDistance;
        m_currentTransform.SetTranslation(m_currentTransform.GetTranslation() + dodgeDisplacement);

        AZLOG_INFO("[TELEMETRY] Dodge started. I-frames active for %.2f seconds.", m_dodgeDuration);
        SoulsCombatNotificationBus::Broadcast(&SoulsCombatNotifications::OnDodgeStart);
    }
} // namespace XXProject
```

##### `Gem/Source/Gameplay/StaminaComponent.h`

```c++
#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include "SoulsCombatBus.h"

namespace XXProject
{
    class StaminaComponent
        : public AZ::Component
        , public AZ::TickBus::Handler
        , public SoulsCombatRequestBus::Handler
    {
    public:
        AZ_COMPONENT(StaminaComponent, "{AUTO_UUID}", AZ::Component);

        static void Reflect(AZ::ReflectContext* context);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);

        // AZ::Component
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        // AZ::TickBus
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        // SoulsCombatRequestBus
        void DodgeRequest(const AZ::Vector3& direction, float staminaCost, float invincibilityDuration) override;
        void AttackRequest(float staminaCost) override;
        float GetStamina() const override { return m_currentStamina; }
        float GetMaxStamina() const override { return m_maxStamina; }

    private:
        void ConsumeStamina(float amount);
        void RegenTick(float deltaTime);

        // Configuration
        float m_maxStamina = 100.0f;
        float m_regenRate = 20.0f;        // Per second
        float m_regenDelay = 1.0f;        // Delay after exhaustion before regen starts

        // Runtime
        float m_currentStamina = 100.0f;
        float m_regenDelayTimer = 0.0f;
        bool m_isExhausted = false;

        // Debug/Feedback
        bool m_wasExhausted = false;
    };
} // namespace XXProject
```

##### `Gem/Source/Gameplay/StaminaComponent.cpp`

```c++
#include "StaminaComponent.h"
#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Console/ILogger.h>

namespace XXProject
{
    void StaminaComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<StaminaComponent, AZ::Component>()
                ->Version(1)
                ->Field("MaxStamina", &StaminaComponent::m_maxStamina)
                ->Field("RegenRate", &StaminaComponent::m_regenRate)
                ->Field("RegenDelay", &StaminaComponent::m_regenDelay);

            if (auto editContext = serializeContext->GetEditContext())
            {
                editContext->Class<StaminaComponent>("Stamina", "Manages the player's stamina pool.")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game"))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &StaminaComponent::m_maxStamina, "Max Stamina", "Maximum stamina points.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &StaminaComponent::m_regenRate, "Regen Rate", "Stamina recovered per second.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &StaminaComponent::m_regenDelay, "Regen Delay", "Delay (in seconds) after stamina change before regen starts.");
            }
        }
    }

    void StaminaComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        // StaminaComponent requires no specific services; it works independently.
    }

    void StaminaComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("StaminaService"));
    }

    void StaminaComponent::Init()
    {
        m_currentStamina = m_maxStamina;
    }

    void StaminaComponent::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
        SoulsCombatRequestBus::Handler::BusConnect();
    }

    void StaminaComponent::Deactivate()
    {
        SoulsCombatRequestBus::Handler::BusDisconnect();
        AZ::TickBus::Handler::BusDisconnect();
    }

    void StaminaComponent::OnTick(float deltaTime, AZ::ScriptTimePoint time)
    {
        // Check exhaustion state
        if (m_currentStamina <= 0.0f && !m_isExhausted)
        {
            m_isExhausted = true;
            m_regenDelayTimer = m_regenDelay;
            AZLOG_INFO("[TELEMETRY] Stamina exhausted.");
            SoulsCombatNotificationBus::Broadcast(&SoulsCombatNotifications::OnStaminaExhausted);
        }
        else if (m_currentStamina > 0.0f && m_isExhausted)
        {
            m_isExhausted = false;
        }

        // Handle regen delay
        if (m_regenDelayTimer > 0.0f)
        {
            m_regenDelayTimer -= deltaTime;
            if (m_regenDelayTimer <= 0.0f)
            {
                m_regenDelayTimer = 0.0f;
            }
            return; // Do not regen during delay
        }

        // Natural regen
        if (m_currentStamina < m_maxStamina && !m_isExhausted)
        {
            RegenTick(deltaTime);
        }
    }

    void StaminaComponent::DodgeRequest(const AZ::Vector3& direction, float staminaCost, float invincibilityDuration)
    {
        // This is called by the player controller component. We just consume stamina.
        ConsumeStamina(staminaCost);
    }

    void StaminaComponent::AttackRequest(float staminaCost)
    {
        ConsumeStamina(staminaCost);
    }

    void StaminaComponent::ConsumeStamina(float amount)
    {
        if (m_currentStamina >= amount)
        {
            m_currentStamina -= amount;
            m_regenDelayTimer = m_regenDelay; // Reset regen delay on any consumption

            AZLOG_INFO("[TELEMETRY] Stamina consumed: %.1f / %.1f", m_currentStamina, m_maxStamina);
            SoulsCombatNotificationBus::Broadcast(&SoulsCombatNotifications::OnStaminaChanged, m_currentStamina);
        }
        else
        {
            AZLOG_WARN("[TELEMETRY] Attempted to consume stamina but insufficient: %.1f < %.1f", m_currentStamina, amount);
        }
    }

    void StaminaComponent::RegenTick(float deltaTime)
    {
        float regenAmount = m_regenRate * deltaTime;
        m_currentStamina = AZStd::min(m_currentStamina + regenAmount, m_maxStamina);
        // Only broadcast if the value actually changed to avoid spamming the bus
        static float lastBroadcastStamina = -1.0f;
        if (AZStd::abs(m_currentStamina - lastBroadcastStamina) > 0.01f)
        {
            SoulsCombatNotificationBus::Broadcast(&SoulsCombatNotifications::OnStaminaChanged, m_currentStamina);
            lastBroadcastStamina = m_currentStamina;
        }
    }
} // namespace XXProject
```

##### `Gem/Source/Gameplay/CombatComponent.h` (增强)

```c++
#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/Math/Vector3.h>
#include "SoulsCombatBus.h"

namespace XXProject
{
    //! Enhanced CombatComponent for M1.5 prototype.
    //! Handles the actual hit detection and damage application to targets.
    //! In M1.5, it performs a simplified forward OverlapSphere check to hit the static target.
    class CombatComponent
        : public AZ::Component
        , public AZ::TickBus::Handler
        , public SoulsCombatNotificationBus::Handler
    {
    public:
        AZ_COMPONENT(CombatComponent, "{AUTO_UUID}", AZ::Component);

        static void Reflect(AZ::ReflectContext* context);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);

        // AZ::Component
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        // AZ::TickBus
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        // SoulsCombatNotificationBus
        void OnAttackHit(AZ::EntityId targetEntityId) override;

    private:
        void PerformOverlapCheck();

        // Configuration
        float m_attackRange = 3.0f;
        float m_attackRadius = 0.5f;
        int m_attackDamage = 10;

        // Runtime
        bool m_hasHitTarget = false;
    };
} // namespace XXProject
```

##### `Gem/Source/Gameplay/CombatComponent.cpp` (增强)

```c++
#include "CombatComponent.h"
#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/TransformBus.h>
#include <AzCore/Console/ILogger.h>
#include <AzFramework/Physics/PhysicsSystem.h>
#include <AzFramework/Physics/Common/PhysicsTypes.h>
#include <AzFramework/Physics/Shape.h>
#include <AzFramework/Physics/Collision/CollisionGroups.h>
#include <AzFramework/Physics/Configuration/SystemConfiguration.h>

// Simplified stub for Overlap check. In a real implementation, you would use AzPhysics::OverlapFunctions.
// For M1.5, we assume the target is always within range and we just trigger a hit.
static const AZ::EntityId s_targetEntityId; // Placeholder

namespace XXProject
{
    void CombatComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<CombatComponent, AZ::Component>()
                ->Version(1)
                ->Field("AttackRange", &CombatComponent::m_attackRange)
                ->Field("AttackRadius", &CombatComponent::m_attackRadius)
                ->Field("AttackDamage", &CombatComponent::m_attackDamage);

            if (auto editContext = serializeContext->GetEditContext())
            {
                editContext->Class<CombatComponent>("Combat", "Handles combat hit detection and damage.")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game"))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatComponent::m_attackRange, "Attack Range", "Max distance to hit a target.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatComponent::m_attackRadius, "Attack Radius", "Size of the attack sphere.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatComponent::m_attackDamage, "Attack Damage", "Damage dealt per hit.");
            }
        }
    }

    void CombatComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC_CE("TransformService"));
    }

    void CombatComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("CombatService"));
    }

    void CombatComponent::Init()
    {
    }

    void CombatComponent::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
        SoulsCombatNotificationBus::Handler::BusConnect();
    }

    void CombatComponent::Deactivate()
    {
        SoulsCombatNotificationBus::Handler::BusDisconnect();
        AZ::TickBus::Handler::BusDisconnect();
    }

    void CombatComponent::OnTick(float deltaTime, AZ::ScriptTimePoint time)
    {
        // If we have hit the target, we could destroy or disable it after a brief delay.
        // This is a placeholder for M1.5 feedback (turn target red/transparent).
    }

    void CombatComponent::OnAttackHit(AZ::EntityId targetEntityId)
    {
        // This is called when the player controller thinks we've hit something.
        if (!targetEntityId.IsValid())
        {
            AZLOG_WARN("[TELEMETRY] CombatComponent::OnAttackHit received with invalid EntityId.");
            return;
        }

        AZLOG_INFO("[TELEMETRY] CombatComponent: Attack hit target %s. Damage: %d", targetEntityId.ToString().c_str(), m_attackDamage);

        // Simplified: For M1.

### specialist-execution / EngineIntegrationAgent

好的，EngineIntegrationAgent 已就位。我将基于 ProducerAgent 的初始拆解、GameDirectorAgent 的游戏体验目标，以及 XXProject 的既有记忆，执行我的引擎集成 职责。

---

### 1. 我理解的目标

作为 EngineIntegrationAgent，我在 M1.5 阶段的核心目标是：**确保所有 Soulslike 核心机制的 C++ 实现与 O3DE 引擎框架正确集成，并发布统一的 EBus 契约，为 `core_loop`、`stats_balance`、`level_world` 和 `feedback_audio_vfx` 模块提供引擎层面的技术支撑。**

具体来说，我需要：
1.  **验证并扩展 XXProject 的既有系统**：复用现有的 `PlayerControllerComponent` 和 `CombatBus` 设计，为 Soulslike 需求添加新的组件和总线。
2.  **定义并发布 EBus 契约**：为闪避、耐力、攻击请求等核心交互，定义 `SoulsCombatBus` 的接口，确保模块间的松耦合。
3.  **预审并集成 `core_loop` 模块的代码**：确保 `GameplayProgrammerAgent` 产出的 `SoulsCharacterController`、`StaminaComponent` 等代码，能与 CMake 系 统和 O3DE 的事件调度（EBus）正确集成。
4.  **为编辑器操作提供技术规范**：待 C++ 代码编译通过后，为 `LevelDesignerAgent` 和 `EditorToolsAgent` 提供创建实体、挂载组件的明确指南。

### 2. 当前需求如何兼容已有系统

既有 XXProject 的记忆提供了一个强大的、基于 `CombatBus` 的战斗框架。新需求（Soulslike）与此框架高度兼容，我将采用“扩展而非重写”的策略。

#### 2.1 与 `core_loop` 模块的兼容（EBus 契约设计）

-   **复用**：基础 `CombatBus` 作为攻击命中的回调总线。`OnAttackHit` 事件将继续用于触发目标视觉反馈。
-   **扩展（发布 `SoulsCombatBus`）**：我需要定义一个 `SoulsCombatBus`，作为 `CombatBus` 的姊妹总线，专门承载 Soulslike 特有的、基于耐力的行为。此总线将负责以下关键事件：
    -   `DodgeRequest`: 由输入层触发，请求执行闪避。
    -   `AttackRequest`: 由输入层触发，请求执行一次攻击（带耐力检查）。
    -   `StaminaChanged`: 耐力值发生变化时广播，供未来的 UI（M3）或其他系统监听。
    -   `StaminaExhausted`: 耐力耗尽时广播。
    -   `StaminaRestored`: 耐力完全恢复时广播。
    -   `DodgePerformed`: 闪避成功执行后广播，包含闪避方向和无敌帧窗口信息。
-   **数据契约**：保留 `PlayerData`，但通过新组件 `StaminaComponent` 来管理耐力数据。`PlayerControllerComponent` 将依赖于 `StaminaComponent` 来执行消 耗检查。

#### 2.2 与 `inventory_items` 模块的兼容（当前无依赖）

-   **当前状态**：M1.5 阶段 **不实现** 道具和背包系统。
-   **未来兼容性**：我的 EBus 契约设计中，`SoulsCombatBus` 的事件（如 `AttackRequest`）不假设任何道具或武器。攻击的逻辑完全由 `SoulsCharacterController` 的内部状态和 `StaminaComponent` 的值决定。这确保了未来 `inventory_items` 模块可以轻松地通过监听同一个总线，在其逻辑中插入道具效果（例如，一个道具可以减少 `AttackRequest` 的耐力消耗）。

#### 2.3 与 `level_world` 模块的兼容

-   **实体命名**：我将强制使用既有记忆中的命名规范：`Player_Cube`（主角）和 `Target_Stake`（目标）。
-   **组件挂载**：`Player_Cube` 实体必须挂载 `SoulsCharacterController`、`StaminaComponent` 和 `SimplePhysCharacterComponent`（用于物理移动）。`Target_Stake` 实体只需挂载一个接收 `SoulsCombatBus::OnAttackHit` 事件的组件，我会指导 `GameplayProgrammerAgent` 创建一个极简的 `TargetReactComponent`。

### 3. 我要交付的具体清单

我的交付物将包括：一个 EBus 契约文档，所有新 C++ 组件的代码，以及一个 CMake 集成规范。

**交付物 1：EBus 契约文档（`/doc/contracts/SoulsCombatBusContract.md`）**
此文档由我（EngineIntegrationAgent）拥有并发布，需提交给 `TechnicalDirectorAgent` 进行最终审查。

**交付物 2：C++ 代码（通过 `o3de_codegen_spec`）**
我将产出以下核心 C++ 文件的完整代码：

| 文件 | 模块 | 负责 Agent |
| :--- | :--- | :--- |
| `Gem/Source/Gameplay/SoulsCharacterControllerComponent.h/.cpp` | `core_loop` | `GameplayProgrammerAgent` (我预检后集成) |
| `Gem/Source/Gameplay/StaminaComponent.h/.cpp` | `stats_balance` | `GameplayProgrammerAgent` (我预检后集成) |
| `Gem/Source/Gameplay/TargetReactComponent.h/.cpp` | `feedback_audio_vfx` | `GameplayProgrammerAgent` (我预检后集成) |
| `Gem/Include/XXProject/SoulsCombatBus.h` | `core_loop` | **`EngineIntegrationAgent` (我本人)** |
| `Gem/Source/Gameplay/PlayerControllerComponent.cpp` (更新) | `core_loop` | 需要追加现有文件内容，我会在代码块中提供新代码片段。 |

**交付物 3：CMake 及模块注册**
- 提供 `CMakeLists.txt` 所需的新条目。
- 提供 `XXProjectModule.cpp` 中注册新组件所需的 `CreateDescriptor()` 调用。

#### 3.1 `SoulsCombatBus.h` (公有头文件)

此文件定义了所有 Soulslike 交互的 EBus 契约。
```cpp
// file: Gem/Include/XXProject/SoulsCombatBus.h
#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/ComponentBus.h>
#include <AzCore/Math/Vector3.h>
#include <AzCore/RTTI/BehaviorContext.h>

namespace XXProject
{
    //! 接口类，定义了 Soulslike 战斗系统的输入和输出事件。
    class SoulsCombatRequests
        : public AZ::ComponentBus
    {
    public:
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        //! 由输入层触发，请求发起一次攻击。
        //! \param staminaCost 本次攻击消耗的耐力。
        virtual void AttackRequest(float staminaCost) = 0;

        //! 由输入层触发，请求执行一次闪避。
        //! \param staminaCost 本次闪避消耗的耐力。
        //! \param invincibilityDuration 无敌帧持续时间（秒）。
        //! \param dodgeDirection 闪避方向（世界空间）。
        virtual void DodgeRequest(float staminaCost, float invincibilityDuration, const AZ::Vector3& dodgeDirection) = 0;
    };

    using SoulsCombatRequestBus = AZ::EBus<SoulsCombatRequests>;

    //! 通知类，广播战斗事件。
    class SoulsCombatNotifications
        : public AZ::ComponentBus
    {
    public:
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        //! 广播耐力值发生变化。
        virtual void OnStaminaChanged(float newStamina, float maxStamina) {}

        //! 广播耐力值耗尽。
        virtual void OnStaminaExhausted() {}

        //! 广播耐力值完全恢复。
        virtual void OnStaminaRestored() {}

        //! 广播闪避已被执行。
        //! \param dodgeDirection 闪避执行时的方向。
        //! \param invincibilityDuration 实际的无敌帧时长。
        virtual void OnDodgePerformed(const AZ::Vector3& dodgeDirection, float invincibilityDuration) {}
    };

    using SoulsCombatNotificationBus = AZ::EBus<SoulsCombatNotifications>;
} // namespace XXProject
```

#### 3.2 `StaminaComponent.h` 和 `StaminaComponent.cpp`

此组件负责耐力值的存储、消耗、恢复及事件广播。
文件见下方 `o3de_codegen_spec`。

#### 3.3 `SoulsCharacterControllerComponent.h` 和 `SoulsCharacterControllerComponent.cpp`

此组件是玩家控制的实体，处理输入、物理移动、攻击和闪避。
文件见下方 `o3de_codegen_spec`。

#### 3.4 `TargetReactComponent.h` 和 `TargetReactComponent.cpp`

这是一个极简的组件，挂在 `Target_Stake` 上，用于响应攻击命中。
文件见下方 `o3de_codegen_spec`。

#### 3.5 更新 `PlayerControllerComponent.cpp` (片段)

需要在 `PlayerControllerComponent` 的现有代码中，增加一个输入处理函数来触发闪避。我会提供需要插入的函数和调用点。
文件见下方 `o3de_codegen_spec`。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 其需要根据我的 EBus 契约和组件定义，产出 `SoulsCharacterControllerComponent`、`StaminaComponent` 和 `TargetReactComponent` 的最终代码，并整合到 `PlayerControllerComponent`。没有代码，无法编译和集成。 |
| **SystemDesignerAgent** | **高 (阻塞)** | 其必须 `SoulsCombatBus` 的 EBus 契约与设计完全一致。我需要其设计文档的最终版本来确认 `SoulsCombatBus` 的接口。 |
| **BalanceAgent** | **中** | 其提供的耐力消耗、回复速率等数值，会作为 `StaminaComponent` 的默认属性值。M1.5.1 阶段我可以使用占位值。 |
| **TechnicalDirectorAgent** | **低** | 其需要审查和批准我的 `SoulsCombatBus` 契约，确保符合 O3DE 最佳实践和性能要求。 |

**O3DE/MCP 能力**: **本轮需要执行一个 MCP 操作来创建/更新核心 EBus 头文件和组件代码。** 代码导出将以 `o3de_codegen_spec` 形式提供，并在 `files` 数组中包含完整的文件内容。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `SoulsCombatBus` 的 `DodgeRequest` 和 `AttackRequest` 事件处理逻辑与 `StaminaComponent` 的同步可能出错**。例如，玩家耐力不足时，`SoulsCharacterController` 仍然执行了闪避。
    -   **验证方式**: 在 `StaminaComponent::TryConsumeStamina()` 中，如果返回 `false`，`SoulsCharacterController` 必须**不**执行动作。通过单元测试或手动代码审查验证此逻辑链。
    -   **缓解措施**: 在代码中强制使用 `if (StaminaComponentRequestsBus::EventResult(success, GetEntityId(), &StaminaComponentRequests::TryConsumeStamina, cost))` 模式，确保所有消耗操作都经过严格检查。

-   **风险2 (中): `SoulsCharacterController` 在闪避期间无视重力，导致卡在空中或穿透地形**。
    -   **验证方式**: QA 在 M1.5.2 阶段手动测试在竞技场边缘闪避，确认角色不会飞出边界或穿透地板。
    -   **缓解措施**: 在 `SoulsCharacterController::OnTick` 中，如果 `isDodging` 为真，除了应用闪避速度外，**仍然应用重力**（通过 `PhysXCharacterControllerComponent` 的配置）。

-   **风险3 (低): CMake 集成配置错误导致编译失败**。
    -   **验证方式**: `BuildMasterAgent` 在 M1.5.1 阶段运行 `cmake --build`，如果失败，日志将指示确切的错误。
    -   **缓解措施**: 我在 `o3de_codegen_spec` 的 `cmake_entries` 和 `module_descriptors` 中提供精确配置，确保与现有 `CMakeLists.txt` 结构兼容。

-   **下一步执行建议**:
    1.  **立即行动**: 输出下述 `o3de_codegen_spec`，包含所有新文件和需要修改的代码片段。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 最终确认 `SoulsCombatBus` 接口。在等待期间，**GameplayProgrammerAgent** 可以根据我定义的接口开始编 写组件实现。
    3.  **启动下游**: 通知 **BuildMasterAgent**，我将提交一份新的代码集成规范（通过 `o3de_codegen_spec`），请他准备编译。通知 **LevelDesignerAgent**，在代码编译通过后，我将提供实体组件配置清单，供其创建场景。
    4.  **初始执行**: 提交此 `o3de_codegen_spec` 后，等待 `BuildMasterAgent` 的编译结果。如果编译失败，我将直接调试 CMake 或代码问题。

### 6. 是否需要 MCP 操作及对应权限

**是，需要 MCP 操作。** 我的交付物包含完整的 C++ 代码文件，这些文件需要通过 `o3de_codegen_spec` 应用到项目目录中。

-   **操作类型**: `o3de_codegen_spec` -> 创建/修改源文件 -> 请求构建。
-   **审批等级**: **高风险，需要审批**。这些操作将直接修改项目的核心 C++ 代码和构建文件。我会在输出中明确标记为 **dry-run / needs approval**。

以下是我的完整 `o3de_codegen_spec`。

```json
{
  "o3de_codegen_spec": {
    "version": 1,
    "summary": "为XXProject的Soulslike原型实现核心EBus契约和三个新组件。此规范实现了core_loop、stats_balance 和 feedback_audio_vfx模块的C++代码基础。",
    "source_agents": ["GameplayProgrammerAgent", "EngineIntegrationAgent"],
    "modules": ["core_loop", "stats_balance", "feedback_audio_vfx"],
    "type_ids": [
      {"name": "StaminaComponentTypeId", "value": "{AUTO_UUID}"},
      {"name": "SoulsCharacterControllerComponentTypeId", "value": "{AUTO_UUID}"},
      {"name": "TargetReactComponentTypeId", "value": "{AUTO_UUID}"}
    ],
    "files": [
      {
        "path": "Gem/Include/XXProject/SoulsCombatBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Component/ComponentBus.h>\n#include <AzCore/Math/Vector3.h>\n#include <AzCore/RTTI/BehaviorContext.h>\n\nnamespace XXProject\n{\n    //! 接口类，定义了 Soulslike 战斗系统的输入和输出事件。\n    class SoulsCombatRequests\n        : public AZ::ComponentBus\n    {\n    public:\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;\n\n        //! 由 输入层触发，请求发起一次攻击。\n        //! \\param staminaCost 本次攻击消耗的耐力。\n        virtual void AttackRequest(float staminaCost) = 0;\n\n        //! 由输入层触发，请求执行一次闪避。\n        //! \\param staminaCost 本次闪避消耗的耐力。\n        //! \\param invincibilityDuration 无敌帧持续时间（秒）。\n        //! \\param dodgeDirection 闪避方向（世界空间）。\n        virtual void DodgeRequest(float staminaCost, float invincibilityDuration, const AZ::Vector3& dodgeDirection) = 0;\n    };\n\n    using SoulsCombatRequestBus = AZ::EBus<SoulsCombatRequests>;\n\n    //! 通知类，广播战斗事件。\n    class SoulsCombatNotifications\n        : public AZ::ComponentBus\n    {\n    public:\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;\n\n        //! 广播耐力值发生变化。\n        virtual void OnStaminaChanged(float newStamina, float maxStamina) {}\n\n        //! 广播耐力值耗尽。\n        virtual void OnStaminaExhausted() {}\n\n        //! 广播耐力值完全恢复。\n        virtual void OnStaminaRestored() {}\n\n        //! 广播闪避已被执行。\n        //! \\param dodgeDirection 闪避执行时的方向。\n        //! \\param invincibilityDuration 实际的无敌帧时长。\n        virtual void OnDodgePerformed(const AZ::Vector3& dodgeDirection, float invincibilityDuration) {}\n    };\n\n    using SoulsCombatNotificationBus = AZ::EBus<SoulsCombatNotifications>;\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Source/Gameplay/StaminaComponent.h",
        "content": "#pragma once\n\n#include <AzCore/Component/Component.h>\n#include <AzCore/Component/TickBus.h>\n#include \"XXProject/SoulsCombatBus.h\"\n\nnamespace XXProject\n{\n    class StamaminaComponentRequests\n        : public AZ::ComponentBus\n    {\n    public:\n        //! 尝试消耗耐力。如果耐力足够则成功扣除并返回 true，否则返回 false。\n        virtual bool TryConsumeStamina(float amount) = 0;\n        //! 获取当前耐力值。\n        virtual float GetCurrentStamina() const = 0;\n        //! 获取最大耐力值。\n        virtual float GetMaxStamina() const = 0;\n        //! 获取耐力恢复速率（每秒）。\n        virtual float GetStaminaRegenRate() const = 0;\n    };\n    using StaminaComponentRequestBus = AZ::EBus<StaminaComponentRequests>;\n\n    class StaminaComponent\n        : public AZ::Component\n        , public AZ::TickBus::Handler\n        , public StaminaComponentRequestBus::Handler\n        , public SoulsCombatRequestBus::Handler\n    {\n    public:\n        AZ_COMPONENT(StaminaComponent, \"{AUTO_UUID}\", AZ::Component);\n\n        StaminaComponent();\n        ~StaminaComponent() override = default;\n\n        static void Reflect(AZ::ReflectContext* context);\n        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);\n        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);\n        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);\n\n        // AZ::Component overrides\n        void Init() override;\n        void Activate() override;\n        void Deactivate() override;\n\n        // AZ::TickBus::Handler overrides\n        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;\n\n        // StaminaComponentRequestBus::Handler overrides\n        bool TryConsumeStamina(float amount) override;\n        float GetCurrentStamina() const override { return m_currentStamina; }\n        float GetMaxStamina() const override { return m_maxStamina; }\n        float GetStaminaRegenRate() const override { return m_staminaRegenRate; }\n\n        // SoulsCombatRequestBus::Handler overrides\n        void AttackRequest(float staminaCost) override;\n        void DodgeRequest(float staminaCost, float invincibilityDuration, const AZ::Vector3& dodgeDirection) override;\n\n    private:\n        // 可配置属性\n        float m_maxStamina = 100.0f;\n        float m_staminaRegenRate = 20.0f; // 每秒恢复点数\n        float m_currentStamina = 100.0f;\n        bool m_isExhausted = false;\n    };\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Source/Gameplay/StaminaComponent.cpp",
        "content": "#include \"StaminaComponent.h\"\n#include <AzCore/Serialization/SerializeContext.h>\n#include <AzCore/Serialization/EditContext.h>\n\nnamespace XXProject\n{\n    StaminaComponent::StaminaComponent()\n        : m_currentStamina(m_maxStamina)\n    {\n    }\n\n    void StaminaComponent::Reflect(AZ::ReflectContext* context)\n    {\n        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))\n        {\n            serializeContext->Class<StaminaComponent, AZ::Component>()\n                ->Version(1)\n                ->Field(\"MaxStamina\", &StaminaComponent::m_maxStamina)\n                ->Field(\"StaminaRegenRate\", &StaminaComponent::m_staminaRegenRate);\n\n            if (auto editContext = serializeContext->GetEditContext())\n            {\n                editContext->Class<StaminaComponent>(\"Stamina Component\", \"Handles stamina consumption, regeneration, and exhaustion.\")\n                    ->ClassElement(AZ::Edit::ClassElements::EditorData, \"\")\n                        ->Attribute(AZ::Edit::Attributes::Category, \"XXProject\")\n                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC(\"Game\", 0x232b318c))\n                    ->DataElement(AZ::Edit::UIHandlers::Default, &StaminaComponent::m_maxStamina, \"Max Stamina\", \"The maximum amount of stamina.\")\n                    ->DataElement(AZ::Edit::UIHandlers::Default, &StaminaComponent::m_staminaRegenRate, \"Stamina Regen Rate\", \"Stamina recovered per second.\");\n            }\n        }\n    }\n\n    void StaminaComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)\n    {\n        provided.push_back(AZ_CRC(\"StaminaService\", 0x0a234b77));\n    }\n\n    void StaminaComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)\n    {\n        required.push_back(AZ_CRC(\"GameEntityService\", 0x0a234b78));\n    }\n\n    void StaminaComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)\n    {\n        incompatible.push_back(AZ_CRC(\"StaminaService\", 0x0a234b77));\n    }\n\n    void StaminaComponent::Init() {}\n\n    void StaminaComponent::Activate()\n    {\n        m_currentStamina = m_maxStamina;\n        StaminaComponentRequestBus::Handler::BusConnect(GetEntityId());\n        SoulsCombatRequestBus::Handler::BusConnect(GetEntityId());\n        AZ::TickBus::Handler::BusConnect();\n    }\n\n    void StaminaComponent::Deactivate()\n    {\n        AZ::TickBus::Handler::BusDisconnect();\n        SoulsCombatRequestBus::Handler::BusDisconnect();\n        StaminaComponentRequestBus::Handler::BusDisconnect();\n    }\n\n    void StaminaComponent::OnTick(float deltaTime, AZ::ScriptTimePoint time)\n    {\n        if (m_currentStamina < m_maxStamina)\n        {\n            m_currentStamina = AZStd::min(m_maxStamina, m_currentStamina + m_staminaRegenRate * deltaTime);\n            SoulsCombatNotificationBus::Event(GetEntityId(), &SoulsCombatNotifications::OnStaminaChanged, m_currentStamina, m_maxStamina);\n            if (m_isExhausted && m_currentStamina >= 20.0f) // 一个简单的恢复阈值\n            {\n                m_isExhausted = false;\n                SoulsCombatNotificationBus::Event(GetEntityId(), &SoulsCombatNotifications::OnStaminaRestored);\n            }\n        }\n    }\n\n    bool StaminaComponent::TryConsumeStamina(float amount)\n    {\n        if (m_currentStamina >= amount)\n        {\n            m_currentStamina -= amount;\n            SoulsCombatNotificationBus::Event(GetEntityId(), &SoulsCombatNotifications::OnStaminaChanged, m_currentStamina, m_maxStamina);\n            if (m_currentStamina <= 0.0f)\n            {\n                m_isExhausted = true;\n                SoulsCombatNotificationBus::Event(GetEntityId(), &SoulsCombatNotifications::OnStaminaExhausted);\n            }\n            return true;\n        }\n        return false;\n    }\n\n    void StaminaComponent::AttackRequest(float staminaCost)\n    {\n        //  此请求应由 StaminaComponent 处理。\n        // GameplayProgrammerAgent 应在此处添加逻辑：\n        // 调用 SourlsCombatRequestBus::Event(GetEntityId(), &SoulsCombatRequests::AttackRequest, staminaCost);\n        // 或通过 EntityBus 转发给 SoulsCharacterController。\n        // 这里我们只是简单消耗耐力（需要 GameplayProgrammerAgent 实现完整逻辑）。\n        // 占位实现：仅转发请求\n        // 真正的攻击逻辑应该在 SoulsCharacterController 中。\n    }\n\n    void StaminaComponent::DodgeRequest(float staminaCost, float invincibilityDuration, const AZ::Vector3& dodgeDirection)\n    {\n        // 简单转发，真正的闪避逻辑在 SoulsCharacterController 中。\n        // 这里留空，等待 GameplayProgrammerAgent 集成。\n    }\n\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Source/Gameplay/SoulsCharacterControllerComponent.h",
        "content": "#pragma once\n\n#include <AzCore/Component/Component.h>\n#include <AzCore/Component/TickBus.h>\n#include <AzCore/Input/InputEventNotificationBus.h>\n#include \"XXProject/SoulsCombatBus.h\"\n\nnamespace AZ\n{\n    class CharacterControllerComponentRequests;\n}\n\nnamespace XXProject\n{\n    class SoulsCharacterControllerComponent\n        : public AZ::Component\n        , public AZ::TickBus::Handler\n        , public SoulsCombatRequestBus::Handler\n    {\n    public:\n        AZ_COMPONENT(SoulsCharacterControllerComponent, \"{AUTO_UUID}\", AZ::Component);\n\n        SoulsCharacterControllerComponent();\n        ~SoulsCharacterControllerComponent() override = default;\n\n        static void Reflect(AZ::ReflectContext* context);\n        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);\n        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);\n        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);\n\n        void Init() override;\n        void Activate() override;\n        void Deactivate() override;\n\n        // AZ::TickBus::Handler\n        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;\n\n        // SoulsCombatRequestBus::Handler\n        void AttackRequest(float staminaCost) override;\n        void DodgeRequest(float staminaCost, float invincibilityDuration, const AZ::Vector3& dodgeDirection) override;\n\n    private:\n        void PerformDodge();\n        void PerformAttack();\n\n        float m_moveSpeed = 10.0f;\n        float m_dodgeDistance = 5.0f;\n        float m_dodgeDuration = 0.3f;\n        float m_attackDuration = 0.5f;\n\n        bool m_isDodging = false;\n        float m_dodgeTimer = 0.0f;\n        AZ::Vector3 m_dodgeVelocity = AZ::Vector3::CreateZero();\n        bool m_isAttacking = false;\n        float m_attackTimer = 0.0f;\n\n        // 物理组件接口\n        AZ::CharacterControllerComponentRequests* m_characterController = nullptr;\n        // 输入管理\n        AZ::Vector3 m_moveInput = AZ::Vector3::CreateZero();\n    };\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Source/Gameplay/SoulsCharacterControllerComponent.cpp",
        "content": "#include \"SoulsCharacterControllerComponent.h\"\n\n#include <AzCore/Serialization/SerializeContext.h>\n#include <AzCore/Serialization/EditContext.h>\n#include <AzCore/Component/TransformBus.h>\n#include <AzCore/Input/InputEventNotificationBus.h>\n#include <AzFramework/Physics/Character.h>\n#include <AzFramework/Physics/CharacterBus.h>\n\nnamespace XXProject\n{\n    SoulsCharacterControllerComponent::SoulsCharacterControllerComponent()\n    {\n    }\n\n    void SoulsCharacterControllerComponent::Reflect(AZ::ReflectContext* context)\n    {\n        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))\n        {\n            serializeContext->Class<SoulsCharacterControllerComponent, AZ::Component>()\n                ->Version(1)\n                ->Field(\"MoveSpeed\", &SoulsCharacterControllerComponent::m_moveSpeed)\n                ->Field(\"DodgeDistance\", &SoulsCharacterControllerComponent::m_dodgeDistance)\n                ->Field(\"DodgeDuration\", &SoulsCharacterControllerComponent::m_dodgeDuration)\n                ->Field(\"AttackDuration\", &SoulsCharacterControllerComponent::m_attackDuration);\n\n            if (auto editContext = serializeContext->GetEditContext())\n            {\n                editContext->Class<SoulsCharacterControllerComponent>(\"Souls Character Controller\", \"Controls the player character's movement, dodge, and attack.\")\n                    ->ClassElement(AZ::Edit::ClassElements::EditorData, \"\")\n                        ->Attribute(AZ::Edit::Attributes::Category, \"XXProject\")\n                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC(\"Game\", 0x232b318c))\n                    ->DataElement(AZ::Edit::UIHandlers::Default, &SoulsCharacterControllerComponent::m_moveSpeed, \"Move Speed\", \"Normal movement speed.\")\n                    ->DataElement(AZ::Edit::UIHandlers::Default, &SoulsCharacterControllerComponent::m_dodgeDistance, \"Dodge Distance\", \"How far the character dodges.\")\n                    ->DataElement(AZ::Edit::UIHandlers::Default, &SoulsCharacterControllerComponent::m_dodgeDuration, \"Dodge Duration\", \"Duration of the dodge animation in seconds.\")\n                    ->DataElement(AZ::Edit::UIHandlers::Default, &SoulsCharacterControllerComponent::m_attackDuration, \"Attack Duration\", \"Duration of the attack animation in seconds.\");\n            }\n        }\n    }\n\n    void SoulsCharacterControllerComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)\n    {\n        provided.push_back(AZ_CRC(\"PlayerControllerService\", 0x0a234b79));\n    }\n\n    void SoulsCharacterControllerComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)\n    {\n        required.push_back(AZ_CRC(\"PhysicsCharacterControllerService\", 0x0a234b80));\n        required.push_back(AZ_CRC(\"StaminaService\", 0x0a234b77));\n    }\n\n    void SoulsCharacterControllerComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)\n    {\n        incompatible.push_back(AZ_CRC(\"PlayerControllerService\", 0x0a234b79));\n    }\n\n    void SoulsCharacterControllerComponent::Init() {}\n\n    void SoulsCharacterControllerComponent::Activate()\n    {\n        AZ::TickBus::Handler::BusConnect();\n        // SoulsCombatRequestBus::Handler::BusConnect(GetEntityId()); // 由 StaminaComponent 或直接连接\n    }\n\n    void SoulsCharacterControllerComponent::Deactivate()\n    {\n        AZ::TickBus::Handler::BusDisconnect();\n        // SoulsCombatRequestBus::Handler::BusDisconnect(GetEntityId());\n    }\n\n    void SoulsCharacterControllerComponent::OnTick(float deltaTime, AZ::ScriptTimePoint time)\n    {\n        // 1. 处理闪避状态\n        if (m_isDodging)\n        {\n            m_dodgeTimer += deltaTime;\n            if (m_dodgeTimer >= m_dodgeDuration)\n            {\n                m_isDodging = false;\n                m_dodgeTimer = 0.0f;\n                // 结束闪避，恢复移动\n            }\n            else\n            {\n                // 应用闪避速度\n                if (m_characterController)\n                {\n                    // m_characterController->Move(m_dodgeVelocity * deltaTime);\n                }\n                return; // 闪避期间不处理其他输入\n            }\n        }\n\n        // 2. 处理攻击状态\n        if (m_isAttacking)\n        {\n            m_attackTimer += deltaTime;\n            if (m_attackTimer >= m_attackDuration)\n            {\n                m_isAttacking = false;\n                m_attackTimer = 0.0f;\n                // 结束攻击\n            }\n            // 攻击期间可能有特殊移动逻辑\n        }\n\n        // 3. 处理移动输入\n        // 这里需要从 InputEventNotificationBus 获取输入，但目前简化\n        // 假设已经通过某种方式设置了 m_moveInput\n        if (m_characterController && !m_moveInput.IsZero())\n        {\n            // 将输入方向转换为世界空间\n            // AZ::Vector3 moveDirection = ...;\n            // m_characterController->Move(moveDirection * m_moveSpeed * deltaTime);\n        }\n    }\n\n    void SoulsCharacterControllerComponent::AttackRequest(float staminaCost)\n    {\n        if (m_isAttacking || m_isDodging)\n            return;\n\n        // 先检查耐力\n        bool canAttack = false;\n        StaminaComponentRequestBus::EventResult(canAttack, GetEntityId(), &StaminaComponentRequestBus::Events::TryConsumeStamina, staminaCost);\n        if (canAttack)\n        {\n            m_isAttacking = true;\n            m_attackTimer = 0.0f;\n            // 通知战斗系统\n            // CombatBus::OnAttackRequest(GetEntityId());\n        }\n    }\n\n    void SoulsCharacterControllerComponent::DodgeRequest(float staminaCost, float invincibilityDuration, const AZ::Vector3

### specialist-execution / UXDesignerAgent

好的，UXDesignerAgent 已根据 ProducerAgent 的初始拆分和项目长期记忆就位。我将专注于 `ui_hud` 模块的设计职责。

---

### 1. 我理解的目标

根据 `ProducerAgent` 的规划和 `core_loop` 模块的初始设计，M1.5 原型明确排除了任何 UI 系统。我的核心目标是为未来 M3 阶段的 `ui_hud` 模块做好设计规划， 确保当 M3 启动时，HUD 设计能够无缝接入既有系统，并兼容 Soulslike 的核心体验目标。

**核心设计目标**: 设计一个符合 Soulsilike 风格的 HUD 交互框架，在 M3 阶段能够清晰地向玩家传递**角色状态**（生命、耐力）和**战斗反馈**（命中、受击）， 核心交互逻辑必须与 `core_loop` 模块中定义的 `SoulsCombatBus` 事件和数据契约完全对齐。

**非目标（M1.5 阶段绝对不做）**：
- 创建任何 UI Canvas、按钮、进度条等实际 UI 资产。
- 编写任何 C++ UI 组件或 `LyShine` 脚本。
- 定义 UI 的视觉风格（配色、字体、材质），这由 `UIArtAgent` 负责。
- 实现 `ui_hud` 模块的代码。

### 2. 当前需求如何兼容已有系统

我的设计必须完全兼容已有系统的命名、数据和 EBus 契约。核心原则是：在 M3 阶段，HUD 是一个**被动消费者**，只读取 `SoulsCombatBus` 上广播的数据，不修改游戏状态。

#### 2.1 核心兼容性假设

| 系统 | 兼容性 | 具体说明 |
| :--- | :--- | :--- |
| **`SoulsCombatBus`** | **高** | HUD 将监听此总线上的以下事件来驱动显示更新：<br>- `UIBus::OnStaminaChanged(float currentStamina, float maxStamina)`<br>- `UIBus::OnHealthChanged(float currentHealth, float maxHealth)`<br>- `UIBus::OnAttackCooldownReady(bool isReady)`<br>- `UIBus::OnPlayerStateChanged(PlayerState newState)` (用于显示“耐力枯竭”、“闪避中”等状态标识) |
| **`SoulsPlayerData`** | **中** | HUD 需要直接访问 `SoulsPlayerData` 结构体中的字段，特别是 `stamina`, `maxStamina`, `health`, `maxHealth`。我假设此 结构体将通过一个明确的 EBus 方法暴露，例如 `PlayerDataRequestBus::GetSoulsPlayerData() -> bool`。 |
| **`CombatBus`** | **高** | 原有的 `CombatBus::OnAttackHit` 事件将继续用于触发命中反馈（如屏幕震动、命中特效的 UI 叠加层），这将是 M3 反馈系统的一部 分。 |
| **`GameExperienceGoal.md`** | **高** | 我的 HUD 设计将严格遵循 `GameExperienceGoal.md` 中定义的体验指标：<br>- 耐力耗尽时，UI 必须有强烈的视觉反馈（如耐力条变红并闪烁）。<br>- 闪避期间，UI 应显示一个短暂的无敌帧标识（一个白色轮廓或图标）。 |
| **`VisualFeedbackComponent` (未来)** | **中** | 我假设 `GameplayProgrammerAgent` 将会在 M3 阶段创建一个 `VisualFeedbackComponent`，该组件负责处理命 中反馈的视觉逻辑（如目标颜色闪烁），而我的 HUD 仅负责玩家状态和全局反馈，两者职责分离。 |
| **`LyShine` 系统** | **高** | 所有 UI 资产将使用 `LyShine` 创建。HUD 根 Canvas 将设置为**全屏渲染模式，覆盖在 3D 场景之上**。 |

#### 2.2 可能与 `i_hud` 模块产生冲突的点及应对

- **潜在冲突**: `GameDirectorAgent` 的 `GameExperienceGoal.md` 中明确排除了 M1.5 的 UI。这意味着在 M1.5 内部测试阶段，玩家将完全依赖角色行为反馈来理解状态。这与我（UX 设计师）的设计意图一致，但在 M3 阶段，我必须提供一个 UI，它需要与 M1.5 种锻练出的“无 UI”手感体验相互补充，而非矛盾。
- **我的应对**: 在 M3 设计文档中，我会特强调 UI 应该**最小化侵入性**，只在需要时出现（例如，耐力条只在耐力低于 50% 或耗尽时显示）。这确保了从 M1.5 到 M3 的平滑过渡。

### 3. 交付清单

我的交付物全部是设计文档，用于指导 M3 阶段的开发。**M1.5 阶段不生成任何代码或 UI 资产**。

**交付物 1: `/doc/ui/Soulslike_HUD_Interaction_Flow.md`**

```markdown
# M1.5 UI HUD 交互流程图 (M3 阶段实施计划)

**生效范围**: 本文档是针对 M3 `ui_hud` 模块的设计蓝图。M1.5 阶段不实现。它定义了 HUD 元素对 `SoulsCombatBus` 事件的响应方式和用户体验。

## 1. HUD 元素列表 (M3 必须包含)

| 元素名称 | 数据源 | 触发条件 | 反馈方式 | 优先级 |
| :--- | :--- | :--- | :--- | :--- |
| **耐力条 (Stamina Bar)** | `UIBus::OnStaminaChanged` | 耐力值变化时更新。 | 垂直进度条，位于屏幕右下角。颜色分段：>60% 为绿色，30%-60% 为黄色，<30% 为橙色。耗尽时（0%）变为红色并闪烁，持续 2 秒。 | 最高 |
| **生命条 (Health Bar)** | `UIBus::OnHealthChanged` | 生命值变化时更新。 | 水平进度条，位于屏幕左下角。颜色恒定，为一个饱和度较低的深红色。 | 高 |
| **攻击状态指示器** | `UIBus::OnAttackCooldownReady` | 切换冷却状态时。 | 当攻击准备就位时，在生命条右侧显示一个白色的、有动感的图标（一把剑的轮廓） 。当攻击冷却中，图标变为灰色并缩小。 | 高 |
| **玩家状态指示器** | `UIBus::OnPlayerStateChanged` | 玩家状态改变时。 | 显示一个简短的文本提示（如“耐力枯竭”、“闪避中”、“准备攻击”）或一个图标，位于屏幕中心偏下位置。仅持续 1.5 秒。 | 中 |
| **交互提示 (Interact Prompt)** | 未来的 `InteractionBus` | 玩家靠近可交互对象时显示。 | 一个显示“按钮 X”的图标和说明文字，位于屏幕中央。 | 未来 |

## 2. 交互流程：耐力耗尽时的全过程

1.  **触发**: 玩家耐力值降至 0。`UIBus::OnStaminaChanged(0, 100)` 和 `UIBus::OnPlayerStateChanged(StaminaExhausted)` 被广播。
2.  **HUD 响应**:
    -   **耐力条**: 立即从橙色变为红色，并开始以 0.5 秒的间隔闪烁（alpha 值在 0.3 和 1.0 之间切换）。持续 2 秒后停止闪烁，但保持红色，直到耐力自然回复到 30% 以上。
    -   **状态指示器**: 屏幕中心下方显示“耐力枯竭!”文字，持续 1.5 秒。文字使用红色，并稍微放大。
    -   **生命条**: 无变化。
3.  **玩家行为**: 玩家停止攻击，等待耐力回复。
4.  **恢复**: 当耐力回复到 >30%，`UIBus::OnStaminaChanged` 再次触发。耐力条颜色转变为黄色，闪烁停止。状态指示器隐藏。

## 3. HUD 布局草图 (M3 阶段需要细化的)

```
[屏幕布局]
+---------------------------------------------------------+
|                                                         |
|                    [3D 游戏场景]                        |
|                                                         |
|                                                         |
|                                                         |
|  [生命条 (左下)]    [攻击状态 (右下)]                   |
|  +-------+         +-------+                            |
|  | Health|         | Icon  |                            |
|  +-------+         +-------+                            |
|                                                         |
|                    [耐力条 (右下)]                       |
|                    +-------+                            |
|                    |Stamina|                            |
|                    +-------+                            |
|                                                         |
|                    [状态指示 (中心偏下)]                 |
|                    +---+                                |
|                    |...|                                |
|                    +---+                                |
+---------------------------------------------------------+
```
```

**交付物 2: `/doc/ui/HUD_Usability_Criteria.md`**

```markdown
# HUD 可用性准则 (M3 阶段检验)

**生效范围**: 本文档定义了 M3 阶段 HUD 系统必须满足的可用性标准。QA 将基于此准则进行测试。

## 1. 通用准则
-   **无侵入感**: 在非战斗状态下，HUD 元素应该几乎不可见（透明度 < 20%）。
-   **清晰的数据映射**: 玩家必须能在 1 秒内理解每个 HUD 元素代表的含义（例如，红色闪烁=危险，绿色=安全）。
-   **无延迟**: 从 `UIBus` 事件广播到 HUD 元素更新，延迟必须 < 33ms (2 帧在 60fps 下)。

## 2. 核心 HUD 元素检验清单
-   **耐力条**:
    -   [ ] 耐力变化时，进度条平滑填充/减少。
    -   [ ] 耐力 < 30% 时，颜色变为橙色。
    -   [ ] 耐力 = 0 时，颜色变为红色并闪烁。
    -   [ ] 闪烁在 2 秒后停止，但红色保持不变，直到耐力 > 30%。
-   **生命条**:
    -   [ ] 生命值变化时立即更新。
    -   [ ] 生命值降低时有微小的震动效果。
-   **攻击状态指示器**:
    -   [ ] 攻击冷却中，图标显示为灰色。
    -   [ ] 攻击就绪时，图标变为白色并稍微放大。
-   **状态指示器**:
    -   [ ] 显示的文本清晰、简洁（4 个中文字以内）。
    -   [ ] 显示时间精确为 1.5 秒，且不会因为其他事件而中断当前显示周期。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **高 (阻塞)** | 必须由其定义 `UIBus` 的确切 EBus 契约、事件参数（如 `OnStaminaChanged(float, float)` 的顺序）以及数据暴露 方式（如 `PlayerDataRequestBus::GetSoulsPlayerData`）。**这是我设计 HUD 交互的硬前提。** |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 必须由其实现 `UIBus` 的实现端（C++ 代码），确保在 `SoulsCharacterController` 和 `StaminaComponent` 中 正确广播事件。没有代码，我的设计文档只是一个想法。 |
| **BalanceAgent** | **中** | 需要其提供耐力条的视觉分段阈值（如 <30% 变橙色）和生命值范围。我目前使用保守假设（30% 作为阈值），但最终数值需要来自 BalanceAgent。 |
| **GameDirectorAgent** | **中** | 需要其最终确认 HUD 体验是否符合 `GameExperienceGoal.md` 中的“最小侵入”原则。 |
| **UIArtAgent** (未来 M3) | **低** | 我的交互设计将作为其创作视觉资产的输入。 |
| **TechnicalDirectorAgent** | **极低** | 理论上 O3DE `LyShine` 系统已支持我的所有 HUD 元素需求，无需额外技术支持。 |

**O3DE/MCP 能力**: **本轮完全不需要任何 MCP 操作**。所有交付物是纯文本设计文档。如果 M3 阶段需要在 O3DE Editor 中创建 Canvas，我会提出 `dry-run / needs approval` 请求。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `UIBus` 事件定义与 `GameplayProgrammerAgent` 的实际实现不同步**。
    -   **验证方式**: 在 M1.5.1 阶段，`SystemDesignerAgent` 输出 `SystemBusContract.md` 时，我会**主动审查** `UIBus` 部分，确保其兼容性。在 M1.5.2 集 成阶段，我会请求 `DevOpsAgent` 或 `GameplayProgrammerAgent` 输出一份日志记录示例，确认 `UIBus` 事件确实在正确的时间以正确的参数广播。
    -   **缓解措施**: 在我的 `Soulslike_HUD_Interaction_Flow.md` 中，我会使用与 `SystemBusContract.md` 一致的事件名称和参数类型。在 M3 阶段开始前，我 会与 `GameplayProgrammerAgent` 进行一次简短的接口对齐会议。

-   **风险2 (中): “无 UI” 的 M1.5 内部测试与 M3 阶段的 HUD 体验可能产生割裂感**。
    -   **验证方式**: 在 M3 阶段，QA 会组织一次对比测试：一组玩家先玩 M1.5 版本（无 UI），再玩 M3 版本（带 UI）。如果大多数玩家认为 UI 破坏了在 M1.5  中建立的手感，则表明存在割裂感。
    -   **缓解措施**: 在 HUD 设计中强调“最小侵入”原则（如默认透明度高，只在需要时完全显示）。同时，在 `Usability_Criteria.md` 中增加一条准则：“HUD 的加入不应改变 M1.5 版本的核心操控手感”。

-   **风险3 (低): LevelDesignerAgent 创建的关卡中，实体命名与 HUD 预期的不同**。
    -   **验证方式**: 我的 HUD 不直接依赖场景中的实体命名，它只通过 EBus 接收数据。此风险不适用。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/ui/Soulslike_HUD_Interaction_Flow.md` 和 `/doc/ui/HUD_Usability_Criteria.md`。
    2.  **等待输入**: **等待** `SystemDesignerAgent` 输出 `SystemBusContract.md`，特别是 `UIBus` 的定义。这是把我设计文档变为可实施方案的**前提**。同 时，也等待 `GameplayProgrammerAgent` 的代码实现。
    3.  **启动下游**: 将我的设计文档通知给 **SystemDesignerAgent** 和 **GameplayProgrammerAgent**，让他们知道在定义 `UIBus` 和实现 `StaminaComponent` 时，需要广播哪些事件。
    4.  **初始执行**: 在 M1.5.1 完成（`SystemBusContract.md` 就绪）后，我会立即更新我的设计文档，使之与最终的 EBus 契约完全对齐。然后进入静默状态，等 待 M3 阶段启动。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。

---

**UXDesignerAgent 本轮输出结束。** 我已为 M1.5 原型完成了 UI HUD 的规划和设计，完全兼容 `SoulsCombatBus` 和 `GameExperienceGoal.md` 的约束。我的设计将作为 M3 阶段开发的核心参考。等待 `SystemBusContract.md` 和 `GameplayProgrammerAgent` 的后继工作后，我将进行接口对齐。

### specialist-execution / QAAgent

好的，QAAgent已就位。根据当前上下文，M1.5原型已启动，我已接收到产出物（如GameExperienceGoal.md、动态模块计划等）。我将基于此，结合既有项目记忆，输出我的测试计划。

---

## QAAgent M1.5 测试计划

### 1. 我理解的目标

我的目标是为 **M1.5 “Soulslike核心战斗循环” 原型** 制定明确的测试计划。此原型不包含UI、AI、复杂武器系统。我的测试将聚焦于验证玩家核心体验：**基于耐 力管理的攻击与闪避循环**。

基于 `GameDirectorAgent` 的 `GameExperienceGoal.md` 和 `ProducerAgent` 的拆分，我需确保：
1.  **功能正确性**: 移动、攻击、闪避、耐力消耗与回复、命中反馈（目标变色）、目标摧毁/重置等核心功能按设计运行。
2.  **体验一致性**: 核心交互流程（进入状态 -> 探索控制 -> 初次遭遇 -> 资源管理 -> 应对威胁 -> 失败与学习 -> 完成循环）可被验证。
3.  **性能稳定性**: 原型在目标硬件上满足 FPS (>60fps)、延迟 (<150ms) 等性能预算（由 `PerformanceAgent` 定义，我负责执行基线测试）。
4.  **无破坏性回归**: 新的 `SoulsCombatBus` 和 `StaminaComponent` 的引入，不破坏既有 `CombatBus` 和 `PlayerControllerComponent` 的功能（如果它们被复用）。

### 2. 当前需求如何兼容已有系统（我的视角）

**核心**: 复用 `CombatBus`、`SystemBusContract.md` 中定义的 EBus 契约，并基于新定义的 `SoulsCombatBus` 和 `SoulsPlayerData` 扩展测试用例。

-   **与 `CombatBus` 兼容**:
    -   **既有事件测试**: 我会验证 `CombatBus::OnAttackHit` 仍然正确触发（当攻击命中目标时）。这是Soulslike“命中反馈”的基础。
    -   **新事件测试**: 我需要测试新 `SoulsCombatBus` 的事件：
        -   `DodgeRequest`: 测试当玩家按下闪避键时，此事件是否被正确发出，并携带正确的参数（`staminaCost`， `invincibilityDuration`）。
        -   `PlayerEvaded`: 测试当闪避成功执行（DodgeRequest被正确处理）且无敌帧生效时，此事件是否被广播。
    -   **数据契约测试**: 我需要测试 `SoulsPlayerData` 数据结构是否被正确读取和修改。
        -   测试 `stamina` 值在攻击后是否确实减少了 `attackStaminaCost` (例如：15点)。
        -   测试 `stamina` 值在闪避后是否确实减少了 `dodgeStaminaCost` (例如：25点)。
        -   测试耐力耗尽（`stamina <= 0`）时，`isStaminaExhausted` 标志位是否被正确设置，并且攻击/闪避操作是否被阻止。

-   **与 `level_world` 兼容**:
    -   **实体命名**: 我需要 `LevelDesignerAgent` 提供最终的预制体名称，并与 `AutomationTestAgent` 确认 `FindEntityByName`（或路径）的准确性。假设遵循既有记忆：`Player_Cube`, `Target_Stake`。
    -   **场景环境**: 我的测试用例不需要复杂的场景设计。一个封闭的竞技场（如 `Soulslike_Arena.prefab`）只要包含上述两个实体即可。环境光照不影响功能测 试。

-   **与 `feedback_audio_vfx` 兼容**:
    -   **视觉反馈测试**: 我需要验证当 `OnAttackHit` 触发时，目标 `Target_Stake` 的材质颜色是否按设计闪烁（例如，变白0.2秒）。这可以通过检查材质的 `BaseColor` 参数在 tick 前后的变化来验证。
    -   **听觉反馈测试** (M1.5弱项): 由于音效是听觉反馈，自动化测试难以验证。我会将此列为**手动测试**用例，由QA在试玩时确认。

-   **与 `stats_balance` 兼容**:
    -   **占位数值**: 在 `BalanceAgent` 提供最终数值前，我将使用占位数值（`maxStamina=100`, `attackStaminaCost=15`, `dodgeStaminaCost=25`, `staminaRegenRate=20/s`）进行测试。一旦最终数值确定，我需要重新执行所有耐力相关的测试用例。

-   **风险与假设**:
    -   **假设**: 假设 `SoulsCharacterController` 的实现遵循 **Event-Driven State Machine**，通过 `isAttacking`， `isDodging`， `isStaminaExhausted`  标志位控制行为。
    -   **兼容性测试重点**: 我将重点测试**状态标志冲突**场景。例如：在 `isDodging` 状态下按下攻击键，预期行为是攻击被忽略（或取消闪避？我需遵循《GameExperienceGoal.md》中“闪避可以取消攻击”的设计，但M1.5不要求）。我会假设在M1.5阶段，闪避和攻击是互斥的（不能同时执行）。

### 3. 交付清单

我将交付两份核心文档：

**交付物 1: `/doc/qa/TestPlan_M1_5_Performance.md` (性能测试计划)**
- **内容**: 定义M1.5原型的性能测试目标、方法和指标。我会引用 `PerformanceAgent` 的 `PerformanceBaseline_M1.5.md` (初始占位)。
- **主要性能指标**:
    | 指标 | 目标值 | 测试方法 | 通过标准 |
    | :--- | :--- | :--- | :--- |
    | 攻击到命中延迟 | < 150ms | 使用 `TelemetryAgent` 日志采集 | 100次攻击中，90%低于150ms |
    | 闪避无敌帧时长 | 0.2-0.4秒 | 手动测试（感觉） | QA确认感觉合理 |
    | FPS (平均) | > 60 | `PerformanceAgent` 的Profiler数据 | 15分钟持续战斗，平均FPS>60 |
    | 内存占用 | < 1.5GB | `PerformanceAgent` 报告 | 原型满载状态下内存<1.5GB |

**交付物 2: `/doc/qa/AcceptanceCriteria_M1_5.md` (功能验收标准)**
- **内容**: 基于 `GameExperienceGoal.md`，定义具体的、可执行的验收测试用例。
- **测试用例列表 (部分)**:

    | ID | 测试用例名称 | 测试步骤 | 预期结果 | 类型 |
    | :--- | :--- | :--- | :--- | :--- |
    | M1.5-FUNC-001 | 基本移动 | 1. 启动Editor PIE模式。<br>2. 移动左摇杆（WASD）。 | 玩家Cube沿摄像机方向平滑移动。 | 自动化 |
    | M1.5-FUNC-002 | 基础攻击 | 1. 启动PIE。<br>2. 面对 `Target_Stake` 按下攻击键（RB/R1）。 | 1. 玩家Cube执行前摇动画。<br>2. `Target_Stake` 闪烁白 色（0.2秒）。<br>3. 耐力值减少15点。 | 自动化 |
    | M1.5-FUNC-003 | 基础闪避 (无敌帧) | 1. 启动PIE。<br>2. 在 `Target_Stake` 前按下闪避键（Circle/B）。 | 1. 玩家Cube向前翻滚。<br>2. 在翻滚期间，玩家不可被攻击（无受击判定盒）。<br>3. 耐力值减少25点。 | 自动化 + 手动验证无碰撞 |
    | M1.5-FUNC-004 | 耐力耗尽阻止操作 | 1. 启动PIE。<br>2. 连续攻击4-5次，耗尽耐力。<br>3. 耐力为0时，再次按下攻击键/闪避键。 | 1. 攻击/闪避操作不生 效。<br>2. 玩家Cube有清晰反馈（如沉重脚步声或红色闪烁）。<br>3. 耐力值仍为0。 | 自动化 |
    | M1.5-FUNC-005 | 耐力自然回复 | 1. 启动PIE，耗尽耐力。<br>2. 等待5秒，不进行任何操作。 | 耐力值从0开始增加，每秒回复20点。 | 自动化 |
    | M1.5-FUNC-006 | 目标摧毁与重置 | 1. 启动PIE。<br>2. 对 `Target_Stake` 造成足够多次攻击（假设1次命中即摧毁）。 | 1. `Target_Stake` 变为透明或消失。<br>2. 在短暂延迟后，场景重置（或出现胜利提示）。 <br>3. 玩家回到初始位置，耐力重置。 | 手动+自动化 |
    | M1.5-FUNC-007 | 未命中目标（空挥） | 1. 启动PIE，面向空地按下攻击键。 | 1. 玩家Cube执行前摇动画。<br>2. 无命中反馈。<br>3. 耐力值减少15点。 | 自动化 |

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 我的所有功能测试（M1.5-FUNC-001 到 007）都依赖其实现 `SoulsCharacterController`， `StaminaComponent`  和 `ComboAttackComponent`。没有代码，我无法执行任何测试。 |
| **DevOpsAgent** | **中 (阻塞)** | 我的自动化测试脚本（如果我要编写，M1.5我倾向于手动+简单脚本）需要集成到CI中。我需要 `DevOpsAgent` 提供 `ci_config.yaml` 中的测试环境（Editor PIE模式）和执行命令。 |
| **AutomationTestAgent** | **高 (阻塞)** | 我需要其 `TestComponent.cpp` 来运行自动化测试。如果 `AutomationTestAgent` 编写了自动化测试，我需要确保我的手动测试用例与其覆盖范围不重复。 |
| **PerformanceAgent** | **中** | 我的性能测试指标（FPS，延迟）将引用 `PerformanceAgent` 定义的 `perf_budget_config.yaml` 和 `PerformanceBaseline_M1.5.md`。 |
| **LevelDesignerAgent** | **中** | 需要其提供最终的 `Soulslike_Arena.prefab` 文件，以便我加载场景执行测试。 |
| **BalanceAgent** | **低** | 我的耐力测试（FUNC-002, 003, 004）使用了占位数值。当 `BalanceAgent` 的最终数值确定后，我需要更新我的预期结果并重新测试。 |
| **TelemetryAgent** | **低** | 我的延迟测试（FUNC-002）将依赖 `TelemetryAgent` 的日志系统来采集数据。 |

**O3DE/MCP 能力**: 本轮**不需要 MCP 操作**。我的交付物是文档。执行测试时，我将在本地手动运行Editor PIE模式，或通过命令行调用。如果我需要编写自动化测试脚本并提交到仓库（M1.5.3阶段），我会标记为 `dry-run / needs approval`。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 核心代码延迟或缺失，导致我无法执行任何测试**。
    -   **验证方式**: 持续监控 `GameplayProgrammerAgent` 的代码提交。一旦 `AttackComponent` 和 `StaminaComponent` 的代码提交，我立即尝试编译并运行基本的攻击测试。
    -   **缓解措施**: 提前通知 `ProducerAgent`，如果M1.5.1的代码编译失败，我的测试计划将阻塞。测试计划是我的工作，但测试执行是下游依赖。

-   **风险2 (中): 自动化测试的集成点不明确**。 `AutomationTestAgent` 和我的测试计划可能会重叠或遗漏关键场景。
    -   **验证方式**: 在M1.5.1完成后的设计评审中，与 `AutomationTestAgent` 和 `GameplayProgrammerAgent` 对表，明确哪些测试用例由自动化执行，哪些由我（QA）手动执行。M1.5阶段，所有核心功能（攻击、闪避、耐力）都应该是可自动化的。
    -   **缓解措施**: 在我的验收标准文档中，明确每个用例的“测试类型”（自动化/手动）。此信息将帮助 `AutomationTestAgent` 决定其 `TestComponent.cpp`  的实现范畴。

-   **风险3 (低): “无UI”状态下，耐力反馈可能不足，导致手动测试难以判断**。
    -   **验证方式**: 在手动测试中，如果玩家无法感知耐力值，此风险发生。
    -   **缓解措施**: 在M1.5.2集成阶段，由我（QA）进行一轮手动试玩。如果玩家普遍感到困惑，我将将此作为**阻塞性Bug**报告，要求 `GameplayProgrammerAgent` 增强反馈（如角色喘息声、屏幕闪烁）。这是体验风险，会直接影响验收。

-   **下一步执行建议**:
    1.  **立即行动**: 输出上述测试计划文档 (`/doc/qa/TestPlan_M1_5_Performance.md`, `/doc/qa/AcceptanceCriteria_M1_5.md`)。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 完成核心代码的提交。这是启动任何测试执行的**硬性前提**。
    3.  **启动下游**: 通知 **ProducerAgent**、**DevOpsAgent** 和 **AutomationTestAgent** 我的测试计划已就绪，并就M1.5的验收标准达成一致。
    4.  **初始执行**: 在M1.5.1编译通过后，立即拉取最新构建，手动运行 **M1.5-FUNC-001 (基本移动)** 和 **M1.5-FUNC-002 (基础攻击)**，以初步确认代码工作 正常。

### 6. 是否需要 MCP 操作 Editor

**本轮不需要 MCP 操作**。我的所有工作（文档输出、测试执行）在当前环境下完成。未来，如果需要将测试结果集成到CI仪表盘中，我需要一个MCP操作来创建/修改CI 配置文件，但我会在需要时标记为 `dry-run / needs approval`。

---

**QAAgent 本轮输出结束。** 我已为M1.5原型定义了一组清晰、兼容既有系统的功能验收标准和性能测试计划。所有依赖项已明确，风险已缓解。我的下步行动将前置到 等待 `GameplayProgrammerAgent` 的代码。

### specialist-execution / BalanceAgent

好的，BalanceAgent 已就位。

根据 MAF 工作流的启动指令、上游 ProducerAgent 和 GameDirectorAgent 的规划、以及项目长期记忆，我将以 balance designer 的身份，专注于与当前原型任务最相 关的 `stats_balance`（属性与平衡）模块。

---

### 1. 我理解的目标

在 M1.5 原型阶段，我的核心目标是**为“基于耐力管理的、有节奏的攻击与闪避循环”这一核心战斗体验，定义一套可配置、可验证的数值曲线**。

这套数值必须让玩家直观地感受到“耐力是一种需要谨慎管理的资源”，从而自然地引导出“攻击-闪避-等待-再攻击”的有节奏玩法，而不是无脑连击。

**具体来说，我需要定义：**
- **耐力经济**: 耐力上限、攻击消耗、闪避消耗、自然回复速率。
- **攻击价值**: 每次攻击对木桩的“伤害量”或“进度”。考虑到 M1.5 的简单性（木桩无血量概念，目标是“摧毁”），我将定义一个“完整度”阈值，总攻击次数达到该值即为胜利。
- **攻击节奏**: 攻击前摇时间、攻击硬直时间、攻击冷却时间。
- **闪避属性**: 闪避无敌帧时长、闪避距离、闪避后摇时间。

这些数值不是孤立的，它们必须协同工作，以营造 GameDirectorAgent 所期望的“有能力感的挑战”这一核心情感。

### 2. 当前需求如何兼容已有系统

我的设计完全基于既有的 `CombatBus` 和 `PlayerControllerComponent` 框架，不会引入任何破坏性的系统修改。所有新逻辑都将通过扩展组件和数据契约来实现，与 M1 原型的设计一脉相承。

#### 2.1 与 `core_loop` 模块的兼容 (数据契约扩展)

-   **复用**: 我将沿用 `CombatBus` 的事件结构。例如，`CombatBus::OnAttackHit` 事件仍然存在，用于触发命中反馈。我不会修改它。
-   **扩展**: 我建议在 `CombatBus` 上（或通过一个 `SoulsCombatBus`，由 `SystemDesignerAgent` 决定）增加以下与耐力相关的事件：
    -   `EBusEvent<SoulStaminaChanged(float currentStamina, float maxStamina)>`: 当耐力值发生变化时触发。其他系统（如未来的 UI、VFX 或音效系统）可以监听此事件。
    -   `EBusEvent<SoulStaminaExhausted()>`: 当耐力归零时触发。`PlayerControllerComponent` 应该监听此事件，进入一个“疲惫”状态。
-   **数据契约**: 基于 `GameplayProgrammerAgent` 未来可能创建的 `PlayerData` 结构，我会定义 `SoulsPlayerBalanceConfig` 结构体，它拥有以下公开可配置字 段（供设计师在编辑器或配置文件中调整）：
    ```cpp
    struct SoulsPlayerBalanceConfig
    {
        float maxStamina = 100.0f;           // 耐力上限
        float staminaRegenRate = 20.0f;      // 每秒自然回复量
        float attackStaminaCost = 15.0f;     // 每次攻击消耗
        float dodgeStaminaCost = 25.0f;      // 每次闪避消耗
        float staminaRegenDelay = 1.0f;      // 使用耐力后，延迟多久开始回复（秒）
        float attackDamageToTarget = 34.0f;  // 对木桩的伤害值（用于计算需要攻击多少次）
        float targetMaxIntegrity = 100.0f;   // 木桩的完整度值
        float attackWindupTime = 0.3f;       // 攻击前摇（秒）
        float attackRecoveryTime = 0.2f;     // 攻击后摇（秒）
        float attackCooldown = 0.5f;         // 攻击冷却（秒，影响攻击频率）
        float dodgeInvincibilityDuration = 0.3f; // 无敌帧时长（秒）
        float dodgeDistance = 5.0f;          // 闪避位移距离（米）
        float dodgeRecoveryTime = 0.2f;      // 闪避后摇（秒）
    };
    ```
-   **兼容性**: 此配置结构体可以作为一个新的组件（例如 `SoulsPlayerBalanceComponent`）挂载到 `Player_Cube` 实体上，也可以作为 `PlayerControllerComponent` 的一个嵌套结构。我推荐前者，因为它保持了关注点分离。完全兼容已有的实体组件系统。

#### 2.2 与其他模块的兼容

-   **`combat_skills`**: 我的数值定义了“一次攻击”的消耗和伤害。未来 M2 阶段的连招系统可以在此基础上定义每次连击的倍率，我的数据框架可以轻松扩展。
-   **`feedback_audio_vfx`**: 我的数值界定了哪个事件（如耐力耗尽、攻击命中）应该触发哪种反馈。例如，耐力耗尽可以触发一个单独的红色闪烁（由 `VFXAgent` 或 `GameplayProgrammerAgent` 实现）。
-   **`balance` 与 `core_loop` 循环**: 我期望 `PlayerControllerComponent` 在 `OnTick` 中读取我定义的 `SoulsPlayerBalanceConfig`，并在执行攻击/闪避时调用 `CombatBus` 的“消耗耐力”新事件。

### 3. 我要交付的具体清单

**交付物 0: `/doc/balance/PlayerBalanceTable_M1.5.md` (核心数值表)**

这是我的核心交付物，一份描述了 M1.5 原型所有数值的设计文档。它将被 `GameplayProgrammerAgent` 用于硬编码（或配置系统），并被 `QAAgent` 用作验证依据。

```markdown
# M1.5 玩家数值平衡表 (Player Balance Table)

**生效范围**: 本文件定义了 M1.5 原型阶段所有玩家相关的核心数值。所有代码、测试和验证必须以此为准。

## 1. 耐力经济 (Stamina Economy)

| 属性 | 数值 | 单位 | 设计理由 |
| :--- | :--- | :--- | :--- |
| 耐力上限 (Max Stamina) | 100 | 点 | 提供一个易于计算的整数基数。 |
| 自然回复速率 (Regen Rate) | 20 | 点/秒 | 空白5秒即可从0回复满，提供明显的等待窗口。 |
| 回复延迟 (Regen Delay) | 1.0 | 秒 | 避免玩家利用帧率漏洞进行无消耗极限操作。 |
| 攻击消耗 (Attack Cost) | 15 | 点 | 满耐力可攻击6次（100/15≈6.66），留下第7次不够用的设计。 |
| 闪避消耗 (Dodge Cost) | 25 | 点 | 满耐力可闪避4次，但闪避比攻击更昂贵，促使玩家谨慎使用。 |

## 2. 战斗伤害与目标属性 (Combat Damage & Target Stats)

| 属性 | 数值 | 单位 | 设计理由 |
| :--- | :--- | :--- | :--- |
| 每次攻击伤害 (Attack Damage) | 34 | 点 | **关键数值**: `目标完整度 (100) / 攻击伤害 (34) ≈ 2.94 次攻击`。这意味着玩家**3次攻击**即可摧毁木桩。 |
| 目标完整度上限 (Target Max Integrity) | 100 | 点 | 对应木桩的状态。 |
| **攻击到摧毁所需的攻击次数** | **3** | 次 | **核心游戏循环**: 满耐力(100)可攻击6次，但只需3次即可摧毁木桩。这意味着玩家**不需要**在摧毁目标前耗尽耐 力。这是一个设计决策：让玩家在耐力允许的窗口内完成战斗。 |

## 3. 攻击节奏与闪避属性 (Attack Tempo & Dodge Attributes)

| 属性 | 数值 | 单位 | 设计理由 |
| :--- | :--- | :--- | :--- |
| 攻击前摇 (Attack Windup) | 0.3 | 秒 | 提供明显的“这是我即将攻击”的视觉提示，对应 Soulslike 的节奏感。 |
| 攻击后摇 (Attack Recovery) | 0.2 | 秒 | 攻击后不能立即行动，增加决策成本。 |
| 攻击冷却 (Attack Cooldown) | 0.5 | 秒 | 限制了攻击频率。 |
| **一次完整攻击循环耗时** | **0.5 + 0.3 + 0.2 = 1.0** | 秒 | 玩家每1秒只能攻击1次。这与耐力消耗结合，营造了有节奏的战斗。 |
| 闪避无敌帧时长 (Dodge Invincibility) | 0.3 | 秒 | 提供安全的闪避窗口，但时间很短，需要精确使用。 |
| 闪避距离 (Dodge Distance) | 5.0 | 米 | 一个中等距离的翻滚，可以穿过木桩或远离。 |
| 闪避后摇 (Dodge Recovery) | 0.2 | 秒 | 闪避后不能立即行动。 |

## 4. 验证用例 (Validation Cases)

- **用例 1 (可持续性)**: 玩家在不闪避、只攻击的情况下，连续攻击 6 次后耐力归零。第 7 次攻击请求被拒绝。
- **用例 2 (节奏感)**: 玩家攻击 1 次后，必须等待 1.0 秒后才能进行下一次攻击。如果玩家在 0.8 秒后输入攻击，输入被忽略。
- **用例 3 (闪避惩罚)**: 玩家在攻击后摇期间输入闪避，闪避被延迟执行。玩家无法在攻击前摇期间闪避（除非允许闪避取消，由 `GameplayDesignerAgent` 决定）。
- **用例 4 (摧毁)**: 玩家对木桩进行第 3 次有效攻击后，木桩触发“被摧毁”事件。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayDesignerAgent (core_loop)** | **高 (阻塞)** | 必须由其确认我的数值设计（特别是攻击前摇/后摇、闪避后摇/无敌帧）是否与他们期望的角色手感相符。没有他的确认，我的数值可能就是“数字”。 |
| **SystemDesignerAgent (stats_balance)** | **高 (阻塞)** | 必须由其定义 `SoulsPlayerBalanceConfig` 结构体如何集成到游戏数据系统中。例如，是创建一个新的 `SoulsPlayerBalanceComponent`，还是扩展 `PlayerData`。这决定了我的配置如何被代码读取。 |
| **GameplayProgrammerAgent (core_loop)** | **高 (阻塞)** | 需要其在我的数值表确认后，将 `SoulsPlayerBalanceConfig` 硬编码（或使用数据驱动）到 `PlayerControllerComponent` 或新组件中，并实现耐力消耗、限制等逻辑。 |
| **CombatDesignerAgent (combat_skills)** | **中** | M1.5 无连招，但我需要告知他我的数值框架，以便其未来 M2 阶段扩展时不会冲突。 |
| **CreativeDirectorAgent (feedback_audio_vfx)** | **低** | 需要其确认“3次攻击摧毁”这个设计决策是否符合其审美预期。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物是纯文本数值表。配置文件的创建和修改需要 `GameplayProgrammerAgent` 和 `EngineIntegrationAgent`  在 M1.5.1 阶段进行操作。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 3次攻击即可摧毁木桩，可能导致玩家反馈“战斗太短，没有挑战性”**。
    -   **验证方式**: M1.5.2 阶段，QA 进行内部试玩。如果试玩者普遍认为战斗在1-2个循环内就结束，没有形成“耐力管理”的决策压力，则此风险发生。
    -   **缓解措施 (立即)**: 在 `PlayerBalanceTable_M1.5.md` 中，我已将“攻击到摧毁所需次数”设为 3。这是一个保守的设计。如果测试反馈战斗过短，可以** 轻松地增加木桩的完整度**（例如设到 150），同时保持攻击伤害为 34，这样攻击次数变为 5次。这是一个纯数值调整，无需修改代码。

-   **风险2 (中): 闪避消耗 (25) 与攻击消耗 (15) 的比例不够显著，玩家倾向于无限闪避**。
    -   **验证方式**: QA 测试中，观察玩家是否频繁使用闪避来替代走位。
    -   **缓解措施 (依赖数据)**: 如果闪避过于滥用，只需**提高闪避消耗**至 30 或 35。耐力回复延迟 (1.0s) 也至关重要，高的闪避消耗 + 长的回复延迟，会极 大地惩罚无脑闪避的玩家。

-   **风险3 (低): 攻击后摇 (0.2s) 和闪避后摇 (0.2s) 无法被玩家感知**。0.2秒在60fps下是12帧，可能太短以至于玩家觉得角色反应迟钝。
    -   **验证方式**: 由 `GameplayDesignerAgent` 在 M1.5.1 阶段进行初步手感测试。如果觉得太“肉”，可以调低到 0.1 或 0.05。
    -   **缓解措施 (与 GameplayDesigner 协同)**: 这是一种手感参数，由 `GameplayDesignerAgent` 直接调整。我的推荐值 (0.2s) 是一个起点，不是最终值。

-   **下一步执行建议**:
    1.  **立即行动**: 输出以上 `/doc/balance/PlayerBalanceTable_M1.5.md`。
    2.  **等待输入**: **等待 GameplayDesignerAgent** 对我的数值表（特别是攻击/闪避节奏参数）给出最终确认。**等待 SystemDesignerAgent** 告诉我 `SoulsPlayerBalanceConfig` 如何融入系统架构。
    3.  **启动下游**: 将我的数值表通知给 **GameplayProgrammerAgent**、**QAAgent** 和 **PerformanceAgent**。告诉 `GameplayProgrammerAgent` 需要实现哪些配置。告诉 `QAAgent` 我的验证用例。告诉 `PerformanceAgent` 这不会影响其性能预算，只是配置字段。
    4.  **初始执行**: 无。等待 `GameplayDesignerAgent` 和 `SystemDesignerAgent` 的输出。我可以在他们确认后，更新数值表以进行微调。

### 6. 是否需要 MCP 操作 Editor

**本轮不需要 MCP 操作**。我的所有工作都在设计文档层面完成。未来，如果需要我提供一个可以导入编辑器中的 `.balanceconfig` 文件（如果 O3DE 支持这样的数据 资产），我会在 M3 阶段提出一个 `dry-run / needs approval` 请求。但现在，硬编码或 `cfg` 文件就足够了。

---

**BalanceAgent 本轮输出结束。** 我已为 M1.5 原型输出了一份完整的、与既有系统兼容的玩家数值平衡表。核心在于定义了“3次攻击摧毁木桩”的循环，并设定了细 致的耐力消耗和回复速率，以营造 Soulslike 的资源管理体验。等待设计确认和系统架构就绪后，即可进入编码阶段。

### specialist-execution / CombatDesignerAgent

好的，CombatDesignerAgent 已就位。

根据 ProducerAgent 的 Milestone 1.5 规划、GameDirectorAgent 的体验目标，以及项目长期记忆，我将聚焦于 M1.5 阶段的战斗系统设计，特别是与 `core_loop` 模 块紧密耦合的部分，并为未来的 `combat_skills` 和 `weapons` 模块铺设基础。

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
- **扩展 (通过 `SoulsCombatBus`)**: 我的设计将完全依赖于 `SoulsCombatBus` (由 `SystemDesignerAgent` 定义) 新增的事件，不会直接修改 `CombatBus` 的核心 行为。我的设计输入包括：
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
    - **验证方式**: QA 在距离木桩 0.4米、0.6米、0.8米的位置攻击，统计命中成功率。如果 0.6米外的攻击也经常命中，说明范围偏大；如果 0.5米内的攻击偶尔未 命中，说明范围需要调整。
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

**CombatDesignerAgent 本轮输出结束。** 已产出 M1.5 战斗设计规格和调优目标文档。所有设计都与既有 `CombatBus` 系统和 `GameDirectorAgent` 的体验目标高度 兼容。等待核心代码组件的设计同步。

### specialist-execution / ScriptingAgent

好的，ScriptingAgent 已就位。根据上游上下文、项目长期记忆以及我作为 ScriptingEngineer 的职责，我已理解当前 M1.5 原型阶段与我的关联。

---

### 1. 我理解的目标

作为 ScriptingAgent，我的核心职责是在 M1.5 原型中提供 **脚本化事件钩子和简单反馈逻辑**。具体来说，我需要为我擅长的领域——**战斗反馈 (feedback_audio_vfx)** 模块——提供 Lua ScriptCanvas 和 ScriptEvents 的集成方案。M1.5 阶段的目标是让玩家有“命中反馈”和“闪避反馈”的感知，而我的工作就是将这些反馈逻 辑从硬编码的 C++ 中解耦，使其可由脚本直接驱动和调整。

我必须确保：
- 所有反馈逻辑（如木桩闪白、闪避残影）都通过 **ScriptEvents** 暴露给 Lua 脚本，而不是直接写在 C++ 组件里。
- 脚本能够通过 **ScriptCanvas** 或 **Lua** 读取玩家状态（如是否在闪避无敌帧中），以便决定是否触发特定的反馈 VFX/Audio。
- 行为上下文（Behavior Context）暴露的需求被明确记录，以便 `GameplayProgrammerAgent` 或 `EngineIntegrationAgent` 在 C++ 中实现。

### 2. 当前需求如何兼容已有系统

#### 2.1 与 `core_loop` 和 `feedback_audio_vfx` 模块的兼容

-   **复用现有 EBus 契约**:
    -   上游已定义了 `CombatBus` 并计划扩展出 `SoulsCombatBus`。我不会创建新的总线，而是基于 `SoulsCombatBus` 设计 **ScriptEvents**。
    -   例如，`SoulsCombatBus` 中 `PlayerEvaded` 事件将被一个名为 `ev_OnPlayerEvaded` 的 **ScriptEvent** 监听。
-   **新增 ScriptEvents (用于解耦反馈)**:
    -   `ev_DodgeFeedback`：当玩家成功闪避时触发。此 ScriptEvent 由 `PlayerControllerComponent` (C++) 在 `OnTick` 中广播。脚本 （Lua） 监听此事件，并 执行简单的 VFX 逻辑，如：在玩家位置生成一个“短暂半透明 Cube” (模拟残影)，持续 0.1 秒。
    -   `ev_AttackHitFeedback`：当攻击命中 `Target_Stake` 时触发。此 ScriptEvent 由 `CombatComponent` (C++) 在 `OnAttackHit` 中广播。脚本监听此事件， 并执行简单 VFX：`Target_Stake` 的材质参数 `m_opacity` 从 1.0 变为 0.5，持续 0.2 秒后恢复。
-   **Behavior Context 暴露需求**:
    -   我需要 `SoulsPlayerData` 结构体中的 `currentStamina`、`maxStamina`、`isInvincible`（无敌帧标志）等字段通过 Behavior Context 暴露给 Lua 脚本， 以便脚本能根据状态决定是否播放失败反馈（如耐力耗尽时的红色闪烁）。

#### 2.2 与 `stats_balance` 模块的兼容

-   我依赖 `BalanceAgent` 输出的具体数值（例如耐力耗尽阈值、无敌帧时长）。这些数值需要在 C++ 组件中通过 `EditContext` 暴露为属性，然后通过 `BehaviorContext` 暴露给脚本。我的脚本逻辑不会硬编码这些数值，而是通过读取 C++ 组件暴露的属性来动态获取。

#### 2.3 与 `ScriptingAgent` 自身职责的兼容

-   根据项目记忆，我的职责是 `implement Lua ScriptCanvas and ScriptEvents hooks` 和 `submit BehaviorContext exposure requirements for EBus contracts` 。
-   我**不会**创建或修改 C++ 代码。所有 C++ 层面的修改（如添加 Behavior Context 暴露）将由 `GameplayProgrammerAgent` 或 `EngineIntegrationAgent` 根据 我的规范执行。
-   我**不会**创建 UI Canvas 或复杂资产。我的反馈逻辑仅限于修改已有实体的简单材质参数或生成/销毁预设的临时实体。

### 3. 交付清单

我的交付物将是一份明确的 **脚本化反馈规范**，具体内容如下：

**交付物 1: `/doc/script/ScriptFeedbackPlan_M1.5.md`**

此文档将包含：

```markdown
# M1.5 脚本化反馈计划

## 1. 必须暴露的 Behavior Context 项

| 脚本可访问属性/方法 | 所属 C++ 组件 | 用途 | 需求优先级 |
| :--- | :--- | :--- | :--- |
| `PlayerStateComponent::GetCurrentStamina()` | `PlayerControllerComponent` | 供脚本判断耐力是否耗尽 | 高 |
| `PlayerStateComponent::GetIsInvincible()` | `PlayerControllerComponent` | 供脚本判断玩家是否处于无敌帧 | 高 |
| `Target_Stake::GetOpacity()` | `Target_Stake` (材质) | 供脚本读取并修改透明度 | 高 |
| `Target_Stake::SetOpacity()` | `Target_Stake` (材质) | 供脚本实现命中闪白/恢复正常 | 高 |

## 2. 新增 ScriptEvents

| ScriptEvent 名称 | 触发时机 | 广播源 (C++) | 监听者 (脚本) | 脚本执行的动作 |
| :--- | :--- | :--- | :--- | :--- |
| `ev_DodgeFeedback` | 玩家成功闪避 (进入无敌帧) | `PlayerControllerComponent::OnTick` | `SoulsFeedback.lua` | 1. 在当前玩家位置生成一个半透明 Cube ( 实体名 `DodgeGhost`)，0.1秒后销毁。 |
| `ev_AttackHitFeedback` | 攻击命中 `Target_Stake` | `CombatComponent::OnAttackHit` | `SoulsFeedback.lua` | 1. 获取 `Target_Stake` 实体引用。<br>2. 调用 `Target_Stake::SetOpacity(0.5)`。<br>3. 启动一个定时器，0.2秒后调用 `Target_Stake::SetOpacity(1.0)`。 |
| `ev_StaminaExhausted` | 玩家耐力归零 | `PlayerControllerComponent::OnTick` | `SoulsFeedback.lua` | 1. 获取玩家实体。<br>2. 将其材质参数 `m_emissiveIntensity` 设为 2.0 (变红)，持续 0.5 秒后恢复。 |

## 3. ScriptCanvas 集成点 (可选)

-   **可选的**: 提供两个简单的 ScriptCanvas 图表：
    -   `OnHit_Stake.scriptcanvas`: 开发者可以直接在编辑器中打开，修改 `SetOpacity` 的持续时间和目标值，无需修改 Lua 代码。
    -   `OnDodge_Player.scriptcanvas`: 同上，用于配置残影持续时间。

**注意**: 如果团队更倾向于纯 Lua，可以跳过 ScriptCanvas。我的计划中同时给出了 Lua 和 Canvas 方案，由 `GameplayProgrammerAgent` 最终决定。
```

**交付物 2: `/doc/script/ScriptEvents_Contract.md`**

此文档是严格的 ScriptEvents 技术规范，必须与 `SystemDesignerAgent` 的 EBus 契约完全对齐。

```markdown
# ScriptEvents 契约文档 (M1.5)

## 1. `ev_DodgeFeedback`

-   **命名空间**: `SoulsFeedback`
-   **事件名称**: `ev_DodgeFeedback`
-   **参数**:
    -   `entityId`: `AZ::EntityId` (执行闪避的玩家实体 ID)
    -   `dodgeDirection`: `AZ::Vector3` (闪避方向，用于决定残影生成位置)
-   **返回值**: `void`
-   **说明**: 此事件在玩家进入无敌帧时广播。

## 2. `ev_AttackHitFeedback`

-   **命名空间**: `SoulsFeedback`
-   **事件名称**: `ev_AttackHitFeedback`
-   **参数**:
    -   `attackerEntityId`: `AZ::EntityId`
    -   `targetEntityId`: `AZ::EntityId`
-   **返回值**: `void`
-   **说明**: 此事件在攻击命中 `Target_Stake` 时广播。

## 3. `ev_StaminaExhausted`

-   **命名空间**: `SoulsFeedback`
-   **事件名称**: `ev_StaminaExhausted`
-   **参数**:
    -   `entityId`: `AZ::EntityId`
-   **返回值**: `void`
-   **说明**: 此事件在玩家耐力变为 0 时广播。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **SystemDesignerAgent** | **高 (阻塞)** | 需要其最终确认 `SoulsCombatBus` 的确切签名和 `SoulsPlayerData` 数据结构。我的 ScriptEvents 必须与其对齐。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心依赖**。需要其在 `PlayerControllerComponent` 和 `CombatComponent` 中：
1. 添加我需要的 Behavior Context 暴露（如 `GetIsInvincible`）。
2. 在 `OnTick` 中正确广播我定义的 `ev_DodgeFeedback` 和 `ev_StaminaExhausted` ScriptEvents。
3. 为 `Target_Stake` 实体添加一个可访问的 `SetOpacity` 方法。没有这些，我的脚本无法被触发或执行。 |
| **BalanceAgent** | **中** | 需要其提供的耐力耗尽阈值。此值将影响我的脚本何时触发 `ev_StaminaExhausted`。但可以使用占位值。 |
| **EngineIntegrationAgent** | **低** | 需要确认 `ScriptEvents` Gem 已在项目中启用，并且 Lua 脚本的加载路径正确。 |
| **BuildMasterAgent** | **低** | 我的脚本文件 (`.lua` 或 `.scriptcanvas`) 需要被包含在最终构建中。这通常由资产管道自动处理，但需要确认。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物都是纯文本文件。如果未来需要我在 Editor 中创建 ScriptCanvas 图表，我会标记为 `dry-run / needs approval`。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): GameplayProgrammerAgent 忘记添加 Behavior Context 暴露，导致 Lua 无法读取玩家状态。**
    -   **验证方式**: 在 M1.5.1 完成后，由 `QAAgent` 或我手动在 Editor 中打开 Lua 控制台，执行 `local stamina = PlayerControllerComponentRequestBus.Event.GetCurrentStamina(self.entityId)` 并检查是否返回有效值。
    -   **缓解措施**: 在 `ScriptFeedbackPlan_M1.5.md` 中以醒目方式列出必须暴露的 Behavior Context 项，并提交给 `GameplayProgrammerAgent` 作为编码要求 。在代码审查时，`EngineIntegrationAgent` 必须确认这些暴露存在。

-   **风险2 (中): 无渲染器模式 (NullRenderer) 下，我的脚本逻辑（如修改材质参数）无效或崩溃。**
    -   **验证方式**: 由 `DevOpsAgent` 或 `EngineIntegrationAgent` 在无头模式下运行自动化测试。我的脚本逻辑应使用 `if (not gfxEntity) then return end` 等方式优雅降级，而不是崩溃。
    -   **缓解措施**: 在 `ScriptEvents_Contract.md` 中添加一个“无渲染器模式”的说明段落，明确指出所有视觉反馈脚本在发现渲染实体不存在时应静默失败。`GameplayProgrammerAgent` 需要在广播事件时也考虑此点。

-   **风险3 (低): ScriptCanvas 图表与 Lua 脚本产生冲突。**
    -   **验证方式**: 在项目文档中明确指定：**M1.5 阶段仅使用 Lua 脚本**。ScriptCanvas 的方案作为“可选”提出，但在 M1.5 不实现。
    -   **缓解措施**: 在 `ScriptFeedbackPlan_M1.5.md` 中将 ScriptCanvas 部分标记为“Optional / Future”，并只提供 Lua 实现方案，避免混淆。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/script/ScriptFeedbackPlan_M1.5.md` 和 `/doc/script/ScriptEvents_Contract.md`。
    2.  **等待输入**: 等待 **SystemDesignerAgent** 和 **GameplayProgrammerAgent** 确认他们的接口和实现计划。
    3.  **启动下游**: 通知 **GameplayProgrammerAgent** 和 **EngineIntegrationAgent**，我的脚本规范已就绪，请他们在编码时遵循。
    4.  **初始执行**: 在 M1.5.1 阶段，当 `GameplayProgrammerAgent` 的代码编译通过后，我需要在 Editor 中手动创建一个测试用 Lua 脚本，挂载到现有实体上，并手动调用一次 `ev_AttackHitFeedback`，验证我的 ScriptEvent 绑定是否正常工作。如果失败，则修复。

### 6. 是否需要 MCP 操作 Editor

**本轮不需要 MCP 操作**。所有交付物都是纯文本文件。

---

**ScriptingAgent 本轮输出结束。** 我已为 M1.5 原型中基于脚本的反馈逻辑完成了详细的规划和契约设计。我的工作与现有系统完全兼容，并已明确了所有阻塞依赖。等待其他 Agent 的技术实现就绪。

### specialist-execution / VFXAgent

好的，VFXAgent 已就位。根据 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标以及项目长期记忆，我开始执行我的职责。

### 1. 我理解的目标

在 M1.5 阶段，我的目标是**为第三人称 Soulslike 战斗原型提供最基础、但具有反馈性的即时效果，以验证核心战斗循环的“打击感”**。

具体来说，我需要为以下两个核心交互设计并实现 VFX 需求：
1.  **玩家攻击命中目标 (`OnAttackHit`)**: 当玩家 Cube 攻击到 `Target_Stake` 时，必须产生一个清晰、即时的视觉反馈，告诉玩家“打中了”。
2.  **玩家闪避 (`OnDodge`)**: 当玩家执行闪避时，可能需要一个简单的残影或特效，以增强“位移”和“无敌帧”的感知。
3.  **耐力耗尽时的失败反馈**: 当玩家耐力不足尝试攻击/闪避时，产生一个“失败”的视觉提示（如一个简单的红色闪烁或 X 粒子）。

**核心约束**: **绝对不使用任何复杂的粒子系统或 VFX 编辑器工具**。所有效果将使用以下两种引擎原生能力实现：
-   **材质参数修改（动态闪白/变色）**: 通过 `GameplayProgrammerAgent` 暴露的 EBus 接口，在运行时修改 `Target_Stake` 的材质 `Base Color` 属性，实现命中后的闪白效果。
-   **简单实体生成/隐藏（模拟残影/失败）**: 通过 `GameplayProgrammerAgent` 在 `Player_Cube` 的背后或失败时生成一个半透明的、短暂的立方体副本或一个简单的红色光柱实体。

### 2. 当前需求如何兼容已有系统，特别是战斗反馈、事件和 EBus 契约

我的工作将完全建立在已有系统和 GameDirectorAgent 的设计之上，不引入新的复杂系统。

**VFX 事件与 EBus 映射:**

| VFX 事件 | 触发的 SCombatBus (SoulsCombatBus扩展) 事件 | 实现方式 | 涉及的 Agent 输出 |
| :--- | :--- | :--- | :--- |
| **攻击命中闪白** | `CombatBus::OnAttackHit` (复用) 或新的 `SCombatBus::OnAttackHitVFX` | 在 `Player_Cube` 或 `GameplayProgrammerAgent` 的 C++ 组件中，监听此事件。然后通过一个 `AZ::Render::MaterialComponentRequestBus` 调用，修改 `Target_Stake` 上材质的 `BaseColor` 属性为白色，持续0.1秒后恢复。 | `GameplayProgrammerAgent` (实现EBus事件和材质修改调用) |
| **闪避残影** | `SCombatBus::OnDodgeStarted` (由 `DodgeRequest` 触发后广播) | 在 `Player_Cube` 背后的偏移位置（如 -1m Y轴），`GameplayProgrammerAgent` 生成一个半透明的、不参与碰撞的 `Cube` 实体，持续0.2秒后销毁。材质使用预制的半透明白色材质。 | `GameplayProgrammerAgent` (在代码中实现生成和销毁逻辑) <br> `EditorToolsAgent` (半透明Cube预制体) |
| **耐力耗尽失败反馈** | `SCombatBus::OnStaminaExhausted` | 在 `Player_Cube` 上方生成一个红色半透明 `Cube` 或小方块，持续0.3秒并逐渐缩小消失。或者，在Player_Cube上叠加一个红色材质，使玩家整个变红0.2秒。 | `GameplayProgrammerAgent` (实现逻辑) |
| **目标摧毁反馈** | `CombatBus::OnTargetDeath` (待GameplayProgrammerAgent实现) | `Target_Stake` 材质变为红色，然后快速缩小至0并消失（通过 `Scale` 动 画）。或者直接隐藏实体。 | `GameplayProgrammerAgent` (实现Scale动画或隐藏) |

**兼容性确认:**
-   **不使用 `ScriptingAgent`**: 所有VFX逻辑由 `GameplayProgrammerAgent` 在 C++ 中实现，以确保性能和控制力。脚本层（Script Canvas或Lua）当前不启动。
-   **不创建新的 VFX 系统**: 我依赖的是引擎已存在的 `MaterialComponentRequestBus` 和简单的实体生命周期管理，这些是 O3DE 的基础能力，MMO 核心代码无需修改。
-   **与道具/背包/交互系统无关**: M1.5 阶段这些系统不涉及，我的 VFX 只关注战斗反馈。

### 3. 我要交付的具体清单

我的交付物是一个 **`/doc/vfx/VFX_Implementation_Plan.md`** 文档，它为 `GameplayProgrammerAgent` 提供了精确的实现指引。

**交付物: `/doc/vfx/VFX_Implementation_Plan.md`**

```markdown
# M1.5 VFX 实现计划 (VFXAgent 输出)

**目标受众**: GameplayProgrammerAgent

**核心原则**: 所有 VFX 效果通过 C++ 代码直接操作实体和材质实现，不使用粒子编辑器或额外 VFX 文件。所有效果遵循“所见即所得，性能优先”原则。

## 1. 攻击命中反馈 (OnAttackHit VFX)

-   **触发事件**: `CombatBus::OnAttackHit(AzFramework::EntityId targetId)`
-   **目标实体**: `Target_Stake`
-   **效果**: 材质瞬间闪白。
-   **实现步骤 (C++ 伪代码)**:
    ```cpp
    // 在 AttackComponent::OnAttackHit 响应中：
    void OnAttackHit(AzFramework::EntityId targetId) {
        // 1. 获取目标实体的材质组件
        AZ::Render::MaterialComponentRequestBus::Event(targetId,
            &AZ::Render::MaterialComponentRequestBus::Events::SetPropertyValue,
            "BaseColor", // 属性名 (需确认)
            AZ::Color(1.0f, 1.0f, 1.0f, 1.0f));

        // 2. 启动一个 Timer，0.1秒后恢复颜色
        AZ::TickBus::Handler::BusConnect(); // 或在 Tick 中设置标志位
        m_colorRestoreTimer = 0.1f;
        m_originalBaseColor = AZ::Color(1.0f, 0.0f, 0.0f, 1.0f); // 假设原色是红色
    }

    void OnTick(float deltaTime, AZ::ScriptTimePoint time) override {
        m_colorRestoreTimer -= deltaTime;
        if (m_colorRestoreTimer <= 0.0f) {
            // 恢复颜色
            AZ::Render::MaterialComponentRequestBus::Event(targetId,
                &AZ::Render::MaterialComponentRequestBus::Events::SetPropertyValue,
                "BaseColor", m_originalBaseColor);
            AZ::TickBus::Handler::BusDisconnect();
        }
    }
    ```
-   **需要 GameplayProgrammerAgent 确认/实现**:
    1.  `SetPropertyValue` 对材质属性的确切调用方式（是否存在不同的属性名称）。
    2.  在 `AttackComponent` 中正确获取 `targetId` 并注册 `AZ::TickBus` 处理恢复逻辑。
    3.  `Target_Stake` 的初始材质颜色（假设为红色 `(1.0, 0.2, 0.2)`）。

## 2. 闪避残影 (OnDodgeStarted VFX)

-   **触发事件**: `SCombatBus::OnDodgeStarted(AzFramework::EntityId playerId, const AZ::Vector3& dodgeDirection)`
-   **目标实体**: `Player_Cube`
-   **效果**: 在玩家后方生成一个半透明的残影 Cube。
-   **实现步骤 (C++ 伪代码)**:
    ```cpp
    // 在 PlayerControllerComponent 或 DodgeComponent 中：
    void OnDodgeStarted(AzFramework::EntityId playerId, const AZ::Vector3& dodgeDirection) {
        // 1. 从预制体 "SlashTrail_Cube.slice" 生成一个实体
        AZ::Transform busEntityTransform;
        AZ::TransformBus::EventResult(busEntityTransform, playerId, &AZ::TransformBus::Events::GetWorldTM);
        AZ::Vector3 traceOffset = - dodgeDirection * 1.5f; // 向后偏移1.5米
        busEntityTransform.SetTranslation(busEntityTransform.GetTranslation() + traceOffset);

        AZ::EntityId traceEntityId;
        AzFramework::SliceInstantiationTicket ticket = SliceRequestBus::Broadcast(&SliceRequestBus::Events::InstantiateSliceFromPrefab,
            AZ::Data::Asset<AZ::DynamicSliceAsset>("path/to/SlashTrail_Cube.slice", ...), busEntityTransform);

        // 2. 启动一个 Timer，0.3秒后销毁该实体
        // (存储 entityId 供后续使用)
        // ...
    }
    ```
-   **需要 GameplayProgrammerAgent 确认/实现**:
    1.  **预制体**: 需要 `EditorToolsAgent` 创建一个名为 `SlashTrail_Cube.slice` 的预制体：一个半透明的白色Cube材质（透明度 0.3），**无碰撞体**。
    2.  **切片实例化逻辑**: 在 C++ 中正确调用 `SliceRequestBus` 来瞬时生成和销毁实体。
    3.  **注册 `SCombatBus::OnDodgeStarted`** 事件。

## 3. 耐力耗尽反馈 (OnStaminaExhausted VFX)

-   **触发事件**: `SCombatBus::OnStaminaExhausted()`
-   **效果**: 在玩家 Cube 上方显示一个闪烁的红色 `X` 或红色方块。
-   **简化实现**: 如果生成新的实体过于复杂，可退而求其次，让玩家 Cube 自身材质变红 0.3 秒，然后恢复。这与攻击命中闪白逻辑类似。
-   **首选方案 (红色X实体)**: 类似于闪避残影，但生成在玩家上方 1 米处，使用一个 `StaminaFail_Indicator.slice` 预制体（红色半透明 X 形状，因为目前只有 立方体，可以是一个薄片红色立方体）。

## 4. 需求输出的素材清单 (给 EditorToolsAgent/EnvironmentArtAgent)

| 资产名称 | 类型 | 描述 | 材质属性 |
| :--- | :--- | :--- | :--- |
| `SlashTrail_Cube.slice` | Prefab | 半透明白色立方体，用于闪避残影。 | 半透明 (Alpha=0.2) |
| `StaminaFail_Indicator.slice` | Prefab | 红色半透明薄片（或小方块），用于耐力不足提示。 | 半透明，BaseColor=红色，Alpha=0.7 |
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖**。必须由其实现 `SCombatBus` 事件（`OnDodgeStarted`, `OnStaminaExhausted`）、修改材质属性、以及生成/销毁实体的 C++ 代码。没有代码，我的 VFX 计划无法落地。 |
| **EditorToolsAgent / EnvironmentArtAgent** | **中** | 需要其创建我所需的两个预制体（`SlashTrail_Cube.slice`, `StaminaFail_Indicator.slice`）。我可以在 `/doc/vfx/VFX_Implementation_Plan.md` 中给出明确的规格。 |
| **GameDirectorAgent** | **低** | 需要其确认 VFX 反馈是否满足其“打击感”和“反馈感”体验目标。 |
| **CreativeDirectorAgent** | **低 (未来)** | 未来需要其批准或调整 VFX 风格（例如闪白是否太刺眼）。目前默认为功能实现。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物是纯文本设计文档 `VFX_Implementation_Plan.md`。所有需要在 Editor 或 IDE 中进行的工作（创建预制体、编写 C++ 代码）都需要由其他 Agent 在未来执行，届时我会标记为 `dry-run / needs approval`。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): GameplayProgrammerAgent 未实现 VFX 相关的 C++ 代码**。
    -   **验证方式**: 在 M1.5.1 代码评审时，检查是否包含了 `SCombatBus` 事件、材质修改和实体生成逻辑。
    -   **缓解措施**: 我的 `VFX_Implementation_Plan.md` 提供了极其精确的 C++ 伪代码，大幅降低了理解成本。我会明确要求 `GameplayProgrammerAgent` 将此清单纳入其开发计划中。

-   **风险2 (中): 通过 C++ 修改材质属性 (`SetPropertyValue`) 的接口文档不清晰或工作方式与预期不符**。
    -   **验证方式**: 在 M1.5.1 代码编译后，由 `GameplayProgrammerAgent` 测试攻击能否成功使木桩闪白。如果失败，需检查材质属性名或API调用方式。
    -   **缓解措施**: 我在文档中标注了此风险点，并要求 `GameplayProgrammerAgent` 确认引擎 API 的确切使用方法。备选方案是使用 C++ 直接替换材质实例（更 稳定，但开销稍大）。

-   **风险3 (低): 生成的残影或失败实体开销超过性能预算**。
    -   **验证方式**: M1.5.3 阶段，由 `PerformanceAgent` 测试在连续快速闪避/攻击时，FPS 是否会剧烈波动。
    -   **缓解措施**: 设定的效果非常轻量（1个实体生成，0.3秒销毁）。如果仍出现问题，可降低 `SlashTrail_Cube` 的多边形细节（已是Cube）或延长销毁时间。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/vfx/VFX_Implementation_Plan.md`。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 开始实现 C++ 代码。我将把我的计划提供给 `EditorToolsAgent`，以准备所需的预制体。
    3.  **启动下游**: 通知 **GameplayProgrammerAgent** 和 **EditorToolsAgent** 我的 VFX 计划已就绪，需要他们的配合。通知 **GameDirectorAgent** 我的反 馈方案已对齐其设计。
    4.  **初始执行**: 在 M1.5.1 代码评审时，作为 VFX 领域的专家参与，确保代码实现符合我的计划。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。我的交付物是纯文本文件 `VFX_Implementation_Plan.md`。所有需要创建 `.slice` 预制体或修改 C++ 代码的 MCP 操作都将由其他 Agent  在未来提出。

---

**VFXAgent 本轮输出结束。** 我已为 M1.5 原型定义了清晰、零成本、引擎原生的 VFX 实现计划。我将通过文档驱动的方式，确保核心战斗循环的“打击感”能得到最 基础的视觉验证。等待 GameplayProgrammerAgent 的代码实现。

### specialist-execution / AudioAgent

好的，AudioAgent 已就位。根据 ProducerAgent 的 M1.5 拆解、GameDirectorAgent 的体验目标以及已有的项目记忆，我开始执行我的音频设计职责。

---

### 1. 我理解的目标

在 M1.5 原型阶段，我的核心目标是为这个“第三人称 Soulslike”战斗原型提供**最小可行的音频反馈**，以支撑核心战斗循环的体验。

**具体来说，我的目标是为以下三个核心事件提供清晰的、即时的听觉反馈：**
1.  **命中反馈**: 玩家成功攻击到木桩时，播放一个明确的、有冲击感的音效。
2.  **闪避反馈**: 玩家执行闪避动作时，播放一个与移动匹配的、简洁的音效。
3.  **耐力失败反馈**: 玩家在耐力不足时尝试攻击或闪避，播放一个明确的“失败”或“不可用”音效，以无 UI 的方式传达状态。

这些音频资产必须是**独立、轻量**的，不需要复杂的音频引擎或混音环境。所有音效都将作为 **WAV** 文件直接通过 O3DE 的默认音频系统（或通过简单的程序化音频 生成）播放，以保持 M1.5 的快速迭代特性。

### 2. 当前需求如何兼容已有系统

我的工作与 XXProject 已有系统和设计高度兼容，无冲突。

-   **与叙事设定的兼容性**: 游戏整体调性已确认为“第三人称 Soulslike”，原“无尽演算场”叙事降级为彩蛋。我的音效设计将遵循 Soulslike 的**写实、硬核、 金属感**方向，而非之前抽象的数据风格。
-   **与 `CombatBus` 及 `SoulsCombatBus` 的兼容**: 这是核心集成点。我将定义三个新的音频事件，`GameplayProgrammerAgent` 需要分别在相应 EBus 事件处理函 数中触发这些事件：
    -   `Audio::OnAttackHit`: 在 `CombatBus::OnAttackHit` 中触发。
    -   `Audio::OnPlayerDodge`: 在 `SoulsCombatBus::PlayerEvaded` 中触发。
    -   `Audio::OnStaminaExhausted`: 在耐力判断逻辑（如 `PlayerControllerComponent::OnTick` 中检查到耐力不足时）触发。

-   **与现有资产结构的兼容性**: 我将遵循已有 `Assets/` 目录结构，创建一个新的音频资产子目录：
    `Assets/Audio/SFX/Feedback/`
    这种结构清晰且与现有命名规范（如 `HUD_`、`Icon_`）一致。

-   **与 M1“无 UI”策略的兼容性**: 我的音频反馈是**对无 UI 状态的关键补充**。`GameDirectorAgent` 的风险 1 提到“无 UI 导致耐力不可感知”，我的 `OnStaminaExhausted` 音效正是为此设计的直接缓解措施。

### 3. 我要交付的具体清单

**交付物 1: 音频事件触发规范文档**
路径: `/doc/audio/AudioEventSpec_M1.5.md`
内容: 定义上述三个音频事件的触发条件、EBus 绑定点和期望的听觉效果。

```markdown
# M1.5 试玩版音频事件规范

## 1. 事件列表

### 1.1 `Audio::OnAttackHit`
- **触发时机**: 玩家成功攻击命中 `Target_Stake` 后，立即触发。
- **EBus 绑定**: 在 `SoulsCombatBus::OnAttackHit` 事件处理函数中被调用。
- **期望效果**: 一个短促、高冲击力的金属撞击声，持续约 0.3~0.5 秒。音量应适中，不能盖过其他声音。
- **风险**: 无。

### 1.2 `Audio::OnPlayerDodge`

- **触发时机**: 玩家成功执行闪避动作时触发。
- **EBus 绑定**: 在 `SoulsCombatBus::PlayerEvaded` 事件处理函数中被调用。
- **期望效果**: 一个轻柔的衣服摩擦声或快速的风声，持续时间与闪避动作一致。音量应较低，以突出移动的“敏捷感”。
- **风险**: 无。

### 1.3 `Audio::OnStaminaExhausted`

- **触发时机**: 玩家在耐力不足时尝试进行攻击或闪避。
- **EBus 绑定**: 在 `PlayerControllerComponent` 中的输入处理逻辑里，检查 `StaminaComponent` 并返回“不可用”时触发。
- **期望效果**: 一个沉闷的、类似于“咔哒”或“空转”的失败音效，持续约 1 秒。音量可稍高，以强调惩罚感。
- **风险**: 无。
```

**交付物 2: 音效文件清单**
路径: `Assets/Audio/SFX/Feedback/`
我提供了音效的**描述和需求**，后续寻找或制作这些音效可以由我（如果有音频制作能力）或 `CreativeDirectorAgent` 完成。我将产出以下文件占位符：
- `SFX_Atk_Hit_01.wav` (占位符)
- `SFX_Dodge_Roll_01.wav` (占位符)
- `SFX_Failure_Click_01.wav` (占位符)

**交付物 3: (可选) 程序化音频生成脚本草案**
如果 `EngineIntegrationAgent` 或 O3DE 支持简单的程序化音调生成（如通过引擎脚本创建正弦波），我可以提供一个 Script Canvas 或 Lua 草案，作为生成 `SFX_Failure_Click_01.wav` 音效的快捷方式。但这并非必需，且取决于引擎能力。我会将其标记为 **dry-run / needs approval**。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| 依赖 Agent | 等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心依赖**。必须其在 `AttackComponent` 和 `PlayerControllerComponent` 的实际代码中，正确调用 `Audio::OnAttackHit`、`Audio::OnPlayerDodge` 和 `Audio::OnStaminaExhausted` 事件。如果不调用，我的音效将永远不会播放。这是**阻塞依赖**。 |
| **CreativeDirectorAgent** | **低** | 需要其确认我的音效方向（如打击感是金属声还是肉体声）与整体游戏的美术和叙事方向相符。 |
| **DevOpsAgent / BuildMasterAgent** | **低** | 我的 WAV 文件是静态资产，只要放在正确的目录下，通常会自动打包。不需要特别的构建配置。 |
| **EngineIntegrationAgent** | **低** | 无需额外操作。标准 O3DE 项目应已具备播放 WAV 文件的基础能力。无需额外开启 Gem。 |

**O3DE/MCP 能力**:
-   **本轮**: **不需要任何 MCP 操作**。所有交付物都是纯文本文件。
-   **未来 (M1.5.1 后)**: 当 `GameplayProgrammerAgent` 的代码就绪后，如果需要我实际创建 WAV 文件或导入资产，我会提出 `dry-run / needs approval` 请求，包含文件路径和内容。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `GameplayProgrammerAgent` 忘记添加音频事件调用。**
    -   **验证方式**: 在 M1.5.2 集成阶段，由 QA 手动在 EIDtor PIE 模式下测试，确认攻击目标、闪避、耐力耗尽时是否能听到对应音效。如果没有声音，则证明此风险发生。
    -   **缓解措施**: 在 `AudioEventSpec_M1.5.md` 中明确标注对 `GameplayProgrammerAgent` 的依赖。在代码评审阶段，我将参与并确认这些调用已正确添加。建 议 `GameplayProgrammerAgent` 在实现 `OnAttackHit` 事件处理的源代码中添加一行 `// TODO: Trigger Audio::OnAttackHit here` 的注释，作为提醒。

-   **风险2 (低): 音效资产格式不兼容。**
    -   **验证方式**: 运行 Editor PIE，看日志中是否出现“音效文件格式不支持”的警告。
    -   **缓解措施**: 确保所有音效文件导出为 **16-bit, 44.1kHz, 单声道/立体声 WAV** 格式，这是最通用的标准。在 `AudioEventSpec_M1.5.md` 中声明此标准。

-   **风险3 (低): 音效与核心循环的节奏不匹配。**
    -   **验证方式**: QA 内部试玩，如果攻击音效过长或闪避音效太响，会干扰核心循环。QA 报告此类问题。
    -   **缓解措施**: 在音效设计阶段，严格控制音效时长（如 `SFX_Atk_Hit_01.wav` 控制在 0.3 秒内）。如果效果不佳，可在 M1.5.3 前调整。

-   **下一步执行建议**:
    1.  **立即行动**: 创建 `/doc/audio/AudioEventSpec_M1.5.md`。
    2.  **等待输入**: 等待 `GameplayProgrammerAgent` 开始编码，并确认其已理解我的音频事件规范。
    3.  **启动下游**: 将 `AudioEventSpec_M1.5.md` 通知给 `GameplayProgrammerAgent` 和 `CreativeDirectorAgent`。提醒 `GameplayProgrammerAgent` 在编写 AttackComponent 和 PlayerControllerComponent 时，必须加入我的音频事件触发调用。
    4.  **初始执行**: 在 M1.5.1 的 `SystemBusContract.md` 评审中，作为利益相关者参与，确认音频事件名称和参数与 `SoulsCombatBus` 的定义一致。

### 6. 是否需要 MCP 操作 Editor

**本轮不需要 MCP 操作**。我的所有交付物均为设计文档和资产占位符，不需要打开 O3DE Editor 或 IDE。

---

**AudioAgent 本轮输出结束。** 我已为 M1.5 Soulslike 原型定义了最小可行的音频反馈系统，与既有系统和 `GameDirectorAgent` 的设计目标紧密对齐。等待 `GameplayProgrammerAgent` 的代码实现，以便将音频事件集成到游戏逻辑中。

### specialist-execution / LevelDesignerAgent

好的，LevelDesignerAgent 已就位。根据 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标以及项目长期记忆，我对 M1.5 阶段“第三人称Soulslike”原型 的关卡设计任务进行详细规划。

---

### 1. 我理解的目标

作为 `LevelDesignerAgent`，我在 M1.5 阶段的核心目标是：**设计并规划一个最小可行的、支持核心战斗循环验证的封闭竞技场关卡**。

- **核心功能**: 提供一个边界清晰、有基础视觉引导的战斗空间，让玩家能够与一个静态目标进行攻击-闪避-耐力管理的循环验证。
- **空间结构**: 一个圆形或方形的封闭竞技场，确保玩家不会掉出世界，且视线焦点明确。
- **路径与目标**: 玩家出生点直接面对攻击目标（`Target_Stake`），形成最直接的“目标-行动”路径，无任何分支或干扰。
- **灰盒化**: 所有几何体使用引擎默认的立方体、球体或平面，不引入任何自定义模型。通过颜色和材质区分地面、墙壁和目标。
- **对齐叙事**: 保持“无尽演算场”的抽象测试最小沙盒风格，作为叙事系统（M4阶段）的底层视觉基础。竞技场就是“演算域 0 号”。

### 2. 当前需求如何兼容已有系统

**核心原则**：我的场景设计不依赖任何 C++ 代码改动，所有交互逻辑由 `PlayerControllerComponent`、`CombatBus` 和未来其他组件处理。我的工作是提供一个稳定 的物理世界，所有实体按照命名规范存在。

#### 2.1 与 `level_world` 模块的兼容
- **场景实体**:
    - **`Player_Cube`**: 沿用既有记忆中的命名。我将在场景中放置一个胶囊体（Capsule）作为玩家的基础碰撞体，并赋予它一个灰色的默认材质。摄像机将跟随这个实体。
    - **`Target_Stake`**: 沿用既有记忆中的命名。我将在竞技场中心放置一个立方体（Box），赋予它一个红色材质，以代表“可攻击目标”。
    - **地形/墙壁**: 我将在场景中使用一组立方体拼成一个封闭的、有顶的竞技场。地面使用灰色，墙壁使用稍深的灰色或带有网格纹理的材质（如有），以区分边界 。
- **物理设置**:
    - 地面和墙壁使用**静态碰撞体（Static Rigid Body）**。
    - `Player_Cube` 使用**动态碰撞体（Dynamic Rigid Body）**，并设置为胶囊体形状，以支持第三人称移动和翻滚。
    - `Target_Stake` 使用**静态碰撞体**。
- **渲染设置**:
    - 使用默认的通用材质（`Materials/default/generic`），通过调整颜色 `BaseColor` 参数来实现不同物体的区分。
    - 设置一个简单的固定光源（Directional Light），确保场景照明清晰，阴影投射简单。

#### 2.2 与其他模块的兼容
- **`core_loop`**: 我的场景提供了 `CombatBus` 和 `SoulsCombatBus` 工作的物理舞台。攻击命中判定（`OnAttackHit`）将基于 `Player_Cube` 与 `Target_Stake` 之间的物理碰撞。
- **`feedback_audio_vfx`**: 目标材质颜色的变化（命中闪白）可以是一个简单的脚本或在 `Target_Stake` 上挂载一个临时组件，通过 `GameplayProgrammerAgent`  的 `OnAttackHit` 事件触发。我的场景只需要预配置好材质，使其颜色属性可被外部修改。
- **`stats_balance`**: 我的场景不涉及任何数值。所有耐力消耗、攻击冷却等由 `BalanceAgent` 和 `GameplayProgrammerAgent` 处理。

### 3. 交付清单

**交付物 1: 关卡灰盒规划文档**

```markdown
# M1.5 原型关卡灰盒规划 (Soulslike_Arena_Blockout)

**生效范围**: 本文件定义了 M1.5.2 阶段 `LevelDesignerAgent` 需要创建的灰盒关卡的详细规格。所有几何体、材质和命名必须与此一致。

## 1. 场景结构

-   **场景名称**: `Soulslike_Arena`
-   **加载路径**: `Assets/Levels/Soulslike_Arena.prefab`
-   **场景尺寸**: 20m x 20m x 8m (长x宽x高)

## 2. 实体清单

| 层级 | 实体名称 | 基础形状 | 碰撞体 | 材质 | 说明 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 0 | `Game_Scene` | (空实体) | 无 | 无 | 场景根实体，所有其他实体的父级。 |
| 1 | `Floor` | Box (20x0.1x20) | Static | `Materials/default/generic` (颜色: 灰色 `#808080`) | 竞技场地面。 |
| 1 | `Walls` | Box (0.1x8x20), 四边 | Static | `Materials/default/generic` (颜色: 深灰色 `#404040`) | 竞技场四周围墙。 |
| 1 | `Ceiling` | Box (20x0.1x20) | Static | `Materials/default/generic` (颜色: 深灰色 `#404040`) | 竞技场顶部，防止玩家跳出或视线穿帮。 |
| 1 | `Lighting_Setup` | (空实体) | 无 | 无 | 包含所有光源的父级实体。 |
| 2 | `Sun` | Directional Light | 无 | 无 | 主光源，角度约45度，产生清晰阴影。 |
| 2 | `Player_Spawn` | (空实体) | 无 | 无 | 玩家初始位置。 |
| 3 | `Player_Cube` | Capsule (半径0.4, 高度1.8) | Dynamic, Capsule | `Materials/default/generic` (颜色: 灰色 `#C0C0C0`) | 玩家代理。层级3保证其在最上层。 |
| 2 | `Target_Position` | (空实体) | 无 | 无 | 目标物放置位置。与 `Player_Spawn` 距离约12m。 |
| 3 | `Target_Stake` | Box (1x3x1) | Static | `Materials/default/generic` (颜色: 红色 `#FF0000`) | 攻击目标。层级3保证其叠加在目标位置上。 |
| 2 | `Environment` | (空实体) | 无 | 无 | 环境装饰实体的父级（当前为空，M2 可扩展）。 |

## 3. 材质注意事项

-   **颜色调整**: `Target_Stake` 的材质 `BaseColor` 必须能够在运行时通过 C++ 代码（或未来脚本）修改，以实现命中闪白反馈。因此，材质必须是独立的实例（ 而非共享），或者使用可通过 `AZ::Render::MaterialInstance` 系统修改的通用材质。
-   **性能目标**: 场景总 Draw Call 数应小于 20。所有几何体（地面、墙壁、目标）的三角形数量极低。

## 4. 与既有项目的对齐

-   **命名**: 严格遵循项目记忆中的 `Player_Cube` 和 `Target_Stake` 名称，以确保 `AutomationTestAgent` 的 `FindEntityByName` 能找到它们。
-   **叙事**: 竞技场设计保持“演算域 0 号”的极简抽象风格，为 M4 阶段的叙事系统提供视觉基础。
```

**交付物 2: 编辑器 MCP 操作计划 (未来，标记为 dry-run)**

```json
{
  "editor_action_spec": {
    "version": 1,
    "summary": "为 M1.5 原型创建灰盒竞技场关卡。此操作需要在 M1.5.1 代码编译通过且 Editor 重启后才能执行。",
    "source_agents": ["LevelDesignerAgent"],
    "actions": [
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_level_save",
        "dry_run": true,
        "reason": "创建新关卡文件，用于承载所有灰盒实体。",
        "arguments": {
          "level_name": "Soulslike_Arena",
          "save_path": "Assets/Levels/Soulslike_Arena.prefab"
        }
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_entity_create",
        "dry_run": true,
        "reason": "创建场景根实体。",
        "arguments": {
          "parent_entity": "",
          "entity_name": "Game_Scene",
          "components": ["EditorEntitySortComponent"]
        }
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_entity_create",
        "dry_run": true,
        "reason": "创建地面实体。",
        "arguments": {
          "parent_entity": "Game_Scene",
          "entity_name": "Floor",
          "components": [
            "BoxShape",
            "StaticRigidBodyComponent",
            "GenericMaterialComponent"
          ]
        }
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_component_set_property",
        "dry_run": true,
        "reason": "设置地面尺寸和碰撞材质。",
        "arguments": {
          "entity": "Floor",
          "component": "BoxShape",
          "property": "Dimensions",
          "value": [20.0, 0.1, 20.0]
        }
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_entity_create",
        "dry_run": true,
        "reason": "创建玩家代理实体 - Player_Cube。",
        "arguments": {
          "parent_entity": "Game_Scene/Player_Spawn",
          "entity_name": "Player_Cube",
          "components": [
            "CapsuleShape",
            "DynamicRigidBodyComponent",
            "GenericMaterialComponent"
          ]
        }
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_component_set_property",
        "dry_run": true,
        "reason": "设置 Player_Cube 的胶囊体碰撞尺寸。",
        "arguments": {
          "entity": "Player_Cube",
          "component": "CapsuleShape",
          "property": "Radius",
          "value": 0.4
        }
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_component_set_property",
        "dry_run": true,
        "reason": "设置 Player_Cube 的材质颜色为灰色。",
        "arguments": {
          "entity": "Player_Cube",
          "component": "GenericMaterialComponent",
          "property": "BaseColor",
          "value": [0.75, 0.75, 0.75, 1.0]
        }
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_entity_create",
        "dry_run": true,
        "reason": "创建攻击目标实体 - Target_Stake。",
        "arguments": {
          "parent_entity": "Game_Scene/Target_Position",
          "entity_name": "Target_Stake",
          "components": [
            "BoxShape",
            "StaticRigidBodyComponent",
            "GenericMaterialComponent"
          ]
        }
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_component_set_property",
        "dry_run": true,
        "reason": "设置 Target_Stake 的形状尺寸。",
        "arguments": {
          "entity": "Target_Stake",
          "component": "BoxShape",
          "property": "Dimensions",
          "value": [1.0, 3.0, 1.0]
        }
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_component_set_property",
        "dry_run": true,
        "reason": "设置 Target_Stake 的材质颜色为红色。",
        "arguments": {
          "entity": "Target_Stake",
          "component": "GenericMaterialComponent",
          "property": "BaseColor",
          "value": [1.0, 0.0, 0.0, 1.0]
        }
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_lighting_setup",
        "dry_run": true,
        "reason": "设置主光源，产生基础阴影。",
        "arguments": {
          "level": "Soulslike_Arena",
          "sun_angle": 45,
          "sun_intensity": 100000,
          "enable_shadows": true
        }
      }
    ],
    "validation_notes": [
      "此操作严格遵循《M1.5 原型关卡灰盒规划》文档。",
      "所有实体名称必须与项目记忆中的 AutomateTestAgent 对齐。",
      "所有材质修改应使用可被外部系统引用的实例材质，以支持命中的颜色闪烁反馈。",
      "需要等待 M1.5.1 代码编译通过，Editor 重启后，才能执行此计划。"
    ]
  }
}
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **EngineIntegrationAgent** | **高 (阻塞)** | 我需要在 O3DE Editor 中创建场景。我必须依赖 `EngineIntegrationAgent` 确保 Editor 环境是稳定的，并且 `GenericMaterialComponent`、`BoxShape`、`CapsuleShape` 等基础组件可用。这是**阻塞性依赖**。 |
| **EditorToolsAgent** | **高 (阻塞)** | 我需要 `EditorToolsAgent` 来执行上述的 Editor MCP 操作。如果 `EditorToolsAgent` 未启动或配置未就绪，我的灰盒 场景无法创建。 |
| **GameplayProgrammerAgent** | **低 (未来)** | 我的 `Target_Stake` 材质需要被外部代码修改颜色。这需要 `GameplayProgrammerAgent` 提供一个简单的机制（ 如挂载一个临时脚本组件或通过 EBus 调用）来触发颜色变化。此依赖在 M1.5.2 阶段生效。 |
| **BuildMasterAgent / DevOpsAgent** | **中** | 我的场景文件（`.prefab`）需要被纳入构建系统，确保在 CI 构建后可以正确加载。这需要 `DevOpsAgent` 确保 `Assets/Levels/Soulslike_Arena.prefab` 包含在资产打包链中。 |
| **CreativeDirectorAgent** | **低** | 需要其对“灰色地面 + 红色目标”的极简审美风格进行快速确认，以避免未来返工。 |

**O3DE/MCP 能力**: **本轮需要 MCP 操作（dry-run）**。我已在上方输出了一个包含 `editor_action_spec` 的 JSON 块，详细列出了所有需要在 Editor 中执行的操 作。此操作是创建关卡的唯一方式。我已将其标记为 `dry_run: true`，并明确了执行条件。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 引擎基础组件不可用或崩溃**。`GenericMaterialComponent` 或 `PhysX Collider` 组件可能无法正常工作，导致场景创建失败。
    -   **验证方式**: 在 M1.5.2 阶段执行 `editor_action_spec` 中的 `o3de_entity_create` 操作前，由 `EngineIntegrationAgent` 在空场景中手动创建一个 `Player_Cube` 实体，并挂载 `GenericMaterialComponent`，确认其不报错。
    -   **缓解措施**: 如果 `GenericMaterialComponent` 不可用，降级为使用 `StandardPBR` 材质和 `MaterialInstance` 系统。如果碰撞组件不可用，则联系 `TechnicalDirectorAgent` 确认引擎版本配置。

-   **风险2 (低): 玩家出生点与目标位置距离太远/太近**。影响初始体验。
    -   **验证方式**: 在场景创建后，由 `QA` 进行一次 15 分钟的试玩。如果玩家感觉开局需要跑太远或太近，则调整 `Target_Position` 的 Translation。
    -   **缓解措施**: 在 `editor_action_spec` 中将距离(12m)作为默认值。待 QA 反馈后，通过修改 `Target_Position` 实体的位置属性进行调整。MCP 操作 `o3de_component_set_property` 的 `Translation` 属性即可。

-   **风险3 (低): 目标材质的颜色修改权限问题**。`GameplayProgrammerAgent` 可能无法直接修改 `GenericMaterialComponent` 的颜色。
    -   **验证方式**: 在 M1.5.1 结束后，由 `GameplayProgrammerAgent` 和 `LevelDesignerAgent` 共同测试，尝试通过 C++ 代码修改 `Target_Stake` 的材质颜色。
    -   **缓解措施**: 如果不支持直接修改，`GameplayProgrammerAgent` 可以使用更简单的方法：在 `Target_Stake` 实体上附加一个临时的 `OnColorChange` 脚本 ，该脚本监听 `CombatBus::OnAttackHit` 事件并设置材质参数。或者，使用一个额外的 `SphereShape` 子实体，在命中时改变其材质。

-   **下一步执行建议**:
    1.  **立即行动**: 输出以上**灰盒规划文档**和**编辑器 MCP 操作计划**。
    2.  **等待输入**: 等待 **EngineIntegrationAgent** 和 **EditorToolsAgent** 确认环境就绪，等待 **M1.5.1** 代码编译通过。
    3.  **启动下游**: 将我的规划文档和 MCP 操作计划通知给 **EditorToolsAgent**, **EngineIntegrationAgent** 和 **CreativeDirectorAgent**。让他们了解我 的场景设计，以便他们能无缝将其集成到构建流程中。
    4.  **初始执行**: 在 M1.5.1 编译成功后，立即提出一个 `dry-run / needs approval` 请求，请求执行 `editor_action_spec` 中的操作，以创建 `Soulslike_Arena` 关卡。

### 6. 是否需要 MCP 操作及对应权限

**本轮需要 MCP 操作（dry-run）**。我已经在上文 `交付清单 -> 交付物 2` 中输出了完整的 `editor_action_spec` JSON 块。所有操作均为 `dry_run: true`，不会 实际修改 Editor 场景。我请求审批此计划，以便在条件满足后执行。

**总结**:
- **我的目标**: 设计并规划一个灰盒竞技场关卡，支持核心战斗循环验证。
- **兼容性**: 完美兼容既有 `Player_Cube`/`Target_Stake` 命名、`CombatBus` 系统和抽象叙事风格。
- **交付物**: 一份关卡规划文档（`Soulslike_Arena_Blockout`）和一个 `editor_action_spec` MCP 计划。
- **依赖**: 强依赖 `EngineIntegrationAgent` 和 `EditorToolsAgent`。
- **风险**: 基础组件可用性，及材质颜色修改的可行性。
- **下一步**: 等待 M1.5.1 编译通过，然后通过 MCP 操作创建关卡。

**LevelDesignerAgent 本轮输出结束。** 我已准备就绪。等待代码和引擎环境就绪后，即可通过 Editor MCP 操作创建灰盒关卡。

### specialist-execution / AIProgrammerAgent

好的，AIProgrammerAgent 已就位。

根据 ProducerAgent 的动态模块计划，`enemy_ai` (敌人AI系统) 被安排在 **M3 阶段**。当前里程碑 M1.5 的核心设计与实现职责已分配给 `core_loop`、`stats_balance`、`level_world` 等模块，而 `enemy_ai` 明确列为 **跳过/后置**。

因此，我的职责是：**确认 M1.5 阶段没有 AI 工作需要执行，并为 M3 阶段的启动做好准备，确保未来工作与当前已规划的系统无缝兼容。**

---

### 1. 我理解的目标

- **当前目标 (M1.5):** 无 AI 相关工作。我的交付物是零。
- **未来目标 (M3):** 当 M3 阶段启动时，我将负责敌人 NPC 的行为设计、导航、感知和决策逻辑的集成。这包括：
    - 定义敌人的状态机（巡逻、警戒、战斗、搜索）。
    - 集成 O3DE 的导航网格 (Navigation Mesh) 系统，使敌人能够寻路。
    - 设计敌人的感知系统（视觉、听觉）以检测玩家。
    - 实现敌人的决策逻辑（何时攻击、闪避、使用技能），并与 `CombatBus` 和 `SoulsCombatBus` 交互。
    - 确保敌人的数值（生命、攻击力、韧性）与 `BalanceAgent` 的定义一致。
    - 设计“遭遇战”逻辑（例如：进入区域触发敌人激活，或一组敌人以特定阵型生成）。

### 2. 当前需求如何兼容已有系统

我虽然不参与 M1.5 的产出，但必须确保 M3 的 AI 系统能够平滑地接入 M1.5 已建立的框架。我的规划将完全基于“兼容”原则。

#### 2.1 与 `core_loop` 模块的兼容

-   **复用 `SoulsCombatBus`**: 敌人的攻击和受击将直接使用 `SoulsCombatBus` 中定义的事件。
    -   `EnemyAI` 会监听 `EBusEvent<PlayerEvaded>`，以感知玩家成功闪避并调整追踪策略。
    -   `EnemyAI` 会触发 `EBusEvent<AttackRequest>` (或一个变体 `EnemyAttackRequest`) 来发动攻击。
    -   玩家对敌人造成伤害时，通过 `CombatBus::OnAttackHit` 通知敌人的生命组件。
-   **复用状态标志**: 敌人的行为将参考玩家的状态，例如：
    -   如果 `isDodging` 为真，敌人可以在玩家无敌帧期间停止追踪，或执行一个抓取攻击（破无敌帧的另一种机制）。
    -   如果 `isStaminaExhausted` 为真，敌人会进入激进的压制状态。
-   **数据结构复用**: 我会定义一个 `EnemyData` 结构，与 `SoulsPlayerData` 保持相同的命名风格和数据类型。
    ```cpp
    struct EnemyData {
        float health;
        float maxHealth;
        float poise; // 韧性值，Soulslike 核心
        float poiseRegenRate;
        // ... 其他属性
    };
    ```

#### 2.2 与 `level_world` 模块的兼容

-   **导航网格 (NavMesh)**: 需要 `LevelDesignerAgent` 在创建 `Soulslike_Arena.prefab` 时，考虑未来敌人的导航需求。竞技场的地形需要是可供 NavMesh 烘焙 的。我会提供一份指南：地形不可过度复杂，提供足够的开放区域和少量视线阻挡物（如柱子）。
-   **实体命名约束**: 与 `Player_Cube` 保持一致的命名规范：
    -   巡逻路径点: `PatrolPoint_01`, `PatrolPoint_02`。
    -   敌人激活区域触发器: `EncounterTrigger_ChokepointA`。
-   **预制体结构**: 未来的敌人实体 (例如 `Enemy_Knight_Cube`) 将遵循与 `Player_Cube` 相似的组件挂载模式：
    -   一个 `Sphere`/`Capsule` 子实体用于碰撞。
    -   一个 `Mesh` 子实体（M3 时可能是更复杂的 Cube 组合或模型）挂载 `MeshComponent`。
    -   挂载 `EnemyAIControllerComponent`、`NavigationComponent`、`RigidBodyComponent`。

#### 2.3 与 `combat_skills` 模块的兼容

-   **技能复用**: 敌人的基础攻击（轻击、重击）将使用与玩家相同的“技能”概念。`CombatDesignerAgent` 会定义一系列可供敌人使用的 `Skill` 资产。例如：`Enemy_Slash_01`, `Enemy_ShieldBash_01`。
-   **决策集成**: `EnemyAI` 的决策树会引用这些技能作为可能的行动。

#### 2.4 数据与 EBus 契约

-   **新增 EBus**: 我可能会定义一个新的 `EnemyBus`，用于：
    -   `EBusEvent<BeginPatrol(const AZ::Vector3& routeId)>`
    -   `EBusEvent<AlertSquad(const AZ::EntityId& alertedEnemyId, const AZ::Vector3& threatPos)>` (小队警报)
    -   `EBusEvent<RequestPoiseDamage(float damage)>`
    -   `EBusEvent<OnPoiseBroken()>` (韧性条被打空)
-   **数据契约**: 我将依赖于 `SystemDesignerAgent` 发布的最终 `SystemBusContract.md`。我的 `EnemyAIData` 会作为 `CombatData` 的子集或新结构出现，并通 过 `EnemyBus` 广播。

### 3. 我要交付的具体清单

**本轮 (M1.5 阶段):** 零交付物。但输出一份 **`AI_PreparationPlan.md`** 供 M3 阶段使用，以记录上述兼容性决策和依赖关系。

**交付物 (仅供存档):** `/doc/ai/AI_PreparationPlan.md`

```markdown
# AI 系统准备计划 (M1.5 阶段)

**生效范围**: 本文件记录了为确保 M3 阶段 AI 系统与 M1.5 核心系统兼容而需要做的准备工作。**M1.5 阶段不实现任何 AI 代码。** 本文件由 `AIProgrammerAgent` 在 M1.5 阶段输出，供 M3 阶段 `AIProgrammerAgent` 和 `CombatDesignerAgent` 参考。

## 1. 兼容性假设 (已确认)

-   **游戏核心**: 第三人称 Soulslike。所有 AI 行为以此为核心。
-   **战斗系统**: 基于 `CombatBus` 和 `SoulsCombatBus`。敌人的攻击必须通过 `SoulsCombatBus` 发起。
-   **玩家状态**: 通过 `isDodging`, `isStaminaExhausted` 标志位查询。敌人决策系统需考虑这些标志。
-   **场景 (level_world)**: `Soulslike_Arena.prefab` 应支持 NavMesh 烘焙。地形不可有大于 45 度的斜坡。

## 2. 对 M1.5 开发者的要求 (无强制约束)

以下为建议，若无法实现则 M3 阶段自行建模。

-   **NavMesh 支持**: 在 `Soulslike_Arena.prefab` 中，为地面添加 `Navigation Area` 或 `Navigation Mesh` 组件 (默认 O3DE 行为，无需额外操作)。确保地面 是 `Static` 且 `Collider` 可烘焙。
-   **额外世界空间**: 在竞技场角落添加一对 `Sphere` 实体，命名为 `PatrolPoint_01` 和 `PatrolPoint_02`。它们将作为敌人巡逻路径点的硬编码锚点。
-   **触发器放置**: 在竞技场入口处添加一个 `Box` 触发器，命名为 `EncounterTrigger_Start`。此触发器用于 M3 阶段在玩家进入竞技场时激活敌人。

## 3. M3 阶段启动时的前置依赖

-   **`SystemBusContract.md` (M1.5.1 产出)**: 必须定义了 `SoulsCombatBus` 的最终接口。
-   **`BalanceAgent` 的数据**: 敌人的数值（生命、韧性、攻击力、耐力消耗）必须在 M3 启动前或启动后短时间内确定。
-   **`CombatDesignerAgent` 的技能定义**: 至少一个可用的敌人攻击技能。
-   **`LevelDesignerAgent` 的预制体**: 包含 `PatrolPoint_*` 和 `EncounterTrigger_*` 的 `Soulslike_Arena.prefab`。

## 4. O3DE/MCP 能力提醒

-   **M3 阶段启动时，此计划对应的 AI 代码**: 需要 MCP 操作 (`o3de_codegen_spec` -> 创建 `EnemyAIControllerComponent.h/.cpp` -> 请求审批编译)。
-   **场景编辑器操作**: 在 `Soulslike_Arena.prefab` 中添加敌人实体时，需要 MCP 操作 (Editor 操作，需审批)。

## 5. 风险备忘

-   **风险**: 敌人 AI 在无头模式 (`-NullRenderer`) 下可能导致无限循环或性能问题。
    -   **缓解**: AI 的 `OnTick` 函数必须包含一个 `if (!GetEntity()->GetSystemEntityId().IsValid())` 的早期返回检查，避免在无渲染器模式下执行复杂的路 径查找。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

-   **依赖关系**:
    -   **SystemDesignerAgent (高 - 未来)**: 依赖其定义的 `SoulsCombatBus` 和 `SoulsPlayerData` 结构。
    -   **CombatDesignerAgent (高 - 未来)**: 依赖其定义的敌人可用技能。
    -   **LevelDesignerAgent (中 - 未来)**: 依赖其提供的场景是否支持 NavMesh 和是否包含预设的触发器/路径点。
    -   **BalanceAgent (中 - 未来)**: 依赖其最终的数值平衡。
    -   **GameplayProgrammerAgent (低 - 未来)**: 当其编写 `AttackComponent` 时，我需确保我的敌人攻击不与其硬编码的输入逻辑冲突。但此风险极低，因为敌人会通过代码直接调用 `CombatBus`，不经过玩家输入系统。

-   **O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的 `AI_PreparationPlan.md` 是纯文本文件。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (低 - 未来): M1.5 发布后，`Soulslike_Arena.prefab` 不支持 NavMesh 或未包含预置的触发器/路径点。**
    -   **验证方式**: 在 M3 阶段启动前，M3 `AIProgrammerAgent` 会检查场景文件。如果缺失，需要在 M3 阶段手动添加。
    -   **缓解措施**: 已在 `AI_PreparationPlan.md` 中记录为“建议”，并会通知 `LevelDesignerAgent`。如果未实现，M3 阶段会自行添加这些元素（作为场景修 改请求）。

-   **风险2 (极低): M1.5 阶段过度工程化，引入了我需要立即集成的复杂 AI 框架。**
    -   **验证方式**: 无。这是不可能的，M1.5 无 AI 需求。
    -   **缓解措施**: 无。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/ai/AI_PreparationPlan.md`。
    2.  **等待输入**: **无**。我已经完成了 M1.5 阶段的 AI 规划。等待 M3 阶段启动。
    3.  **启动下游**: 将我的 `AI_PreparationPlan.md` 通知给 **ProducerAgent** 和 **LevelDesignerAgent**，以便他们在后续工作中（例如创建终极场景时）可 以提前考虑 AI 需求。无需立即行动。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。

---

**AIProgrammerAgent 本轮输出结束。** 我已确认 M1.5 阶段无 AI 需求，并输出了为 M3 阶段准备的兼容性计划和前置依赖清单。等待 M3 阶段启动后，我将立即开始 敌人 AI 系统的详细设计。

### specialist-execution / CharacterArtAgent

好的，CharacterArtAgent 已就位。

根据 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标，以及项目的既有记忆，我对 M1.5 阶段中我的角色和职责理解如下。

---

### 1. 我理解的目标

我的核心目标是在 M1.5 阶段，**为所有视觉资产（角色、环境、反馈）提供最低可行度的美术规划和技术约束，确保在只有默认引擎图元（Cube、Sphere等）的情况下，核心游戏循环（移动、攻击、闪避、命中反馈）在视觉上是清晰可辨且与“第三人称Soulslike”调性一致的。**

具体来说，我需要：
- **规划角色 (Cube) 的视觉和碰撞方案**：确保玩家控制的 Cube 在第三人称视角下清晰可见，其碰撞体（Capsule）能提供合理手感。
- **规划目标 (Stake) 的视觉和反馈方案**：确保目标被攻击时有明确的视觉反馈（如颜色闪烁），且易于与玩家角色区分。
- **规划竞技场（Arena）的视觉基调**：提供一个有清晰边界、基础光照和地面材质的战斗空间，以支持视觉验证。
- **明确技术约束**：所有资产必须使用引擎默认的网格体（Cube、Sphere、Cylinder）和标准材质（StandardPBR），不得引入自定义网格体或复杂着色器。这完全符合 M1.5 的非目标要求。

我的最终交付物是一份清晰的 **`M1.5_CharacterArtPlan.md`**，它将作为所有美术相关工作的执行蓝图。

### 2. 当前需求如何兼容已有系统

我的规划将完全基于已有项目和 M1 的成果，特别是与 `level_world`、`feedback_audio_vfx` 和 `core_loop` 模块的兼容。

#### 2.1 与 `level_world` 模块的兼容

-   **实体复用**: `Player_Cube` 和 `Target_Stake` 的命名将完全沿用 M1 的约定，确保 `AutomationTestAgent` 的 `FindEntityByName` 可以正常工作。
-   **材质复用**: 竞技场的地面和墙壁将使用 M1 阶段已存在的 `StandardPBR` 材质，只需调整颜色和粗糙度参数即可。
-   **贡献**: 我将向 `LevelDesignerAgent` 提供一份视觉资产清单，明确每个实体需要使用的材质和颜色。

#### 2.2 与 `feedback_audio_vfx` 模块的兼容

-   **视觉反馈机制**: 命中反馈（目标变白闪烁）将通过修改目标的 `StandardPBR` 材质的 `BaseColor` 参数来实现。这是一个纯代码级操作（由 `GameplayProgrammerAgent` 实现），不需要任何额外的视觉资产。
-   **色调映射**: 我将在 `M1.5_CharacterArtPlan.md` 中定义清晰的色调映射：
    -   **玩家 (Player_Cube)**: 基础颜色 `RGB(128, 128, 128)` (灰色)。
    -   **目标 (Target_Stake)**: 基础颜色 `RGB(200, 50, 50)` (红色)。
    -   **命中反馈 (OnHit)**: 基础颜色变为 `RGB(255, 255, 255)` (白色)，闪烁持续 0.2 秒。
    -   **耐力耗尽反馈 (StaminaExhausted)**: 目标变为 `RGB(255, 100, 100)` (亮红色)，持续 1 秒。
    -   **竞技场地面**: 基础颜色 `RGB(50, 50, 50)` (深灰色)。
    -   **竞技场墙壁**: 基础颜色 `RGB(100, 100, 100)` (中灰色)，带半透明效果或轻微发光，以标示边界。
-   **贡献**: 我定义的颜色标准将直接作为 `GameplayProgrammerAgent` 和 `ScriptingAgent` 修改材质参数的参考。

#### 2.3 与 `core_loop` 和 `stats_balance` 模块的兼容

-   **碰撞体**: 玩家的碰撞体使用 **Capsule** (胶囊体)，半径 0.4m，高度 1.8m。这与 GameDirectorAgent 和 GameplayProgrammerAgent 的假设完全一致。
-   **视觉尺寸**: `Player_Cube` 的视觉尺寸设为 `1.0m x 1.0m x 1.0m`，使其与 Capsule 碰撞体大致匹配，并保证在第三人称视角下清晰可见。
-   **目标尺寸**: `Target_Stake` 的视觉尺寸设为 `0.5m x 2.0m x 0.5m`，模拟一个柱状物，易于被攻击。
-   **贡献**: 我为关键实体的物理和视觉尺寸提供了明确数值，确保 `GameplayProgrammerAgent` 在编写动画和物理逻辑时有准确的参考。

### 3. 我要交付的具体清单

我的核心交付物是 `/doc/art/M1.5_CharacterArtPlan.md`，它将被创建为纯文本文件。

**交付物: `/doc/art/M1.5_CharacterArtPlan.md`**

以下是该文档的预期内容概要。

```markdown
# M1.5 角色美术计划 (Character Art Plan)

**生效范围**: 本文件定义了 M1.5 原型阶段所有视觉资产（角色、环境、反馈）的美术规范和技术约束。

## 1. 视觉风格与调性

-   **总体风格**: 最小、清晰、功能性。使用引擎默认网格体和材质，目的是验证核心玩法和手感，而非追求视觉华丽。
-   **色彩方案**:
    -   **玩家 (Player_Cube)**: 灰色 `#808080`
    -   **目标 (Target_Stake)**: 红色 `#C83232`
    -   **地面**: 深灰色 `#323232`
    -   **墙壁**: 中灰色 `#646464`
    -   **命中反馈**: 目标变为白色 `#FFFFFF` (闪烁 0.2s)
    -   **耐力耗尽反馈**: 目标变为亮红色 `#FF6464` (持续 1s)

## 2. 角色资产规范

### 2.1 玩家 (Player_Cube)
-   **引擎网格体**: `/*.cube` (默认立方体)
-   **材质**: `StandardPBR`，BaseColor = `#808080`
-   **物理碰撞**: Capsule Collider，半径 0.4m，高度 1.8m
-   **视觉尺寸**: 1.0m x 1.0m x 1.0m
-   **场景实体名称**: `Player_Cube`

### 2.2 目标 (Target_Stake)
-   **引擎网格体**: `/*.cube` (默认立方体)
-   **材质**: `StandardPBR`，BaseColor = `#C83232`
-   **物理碰撞**: Box Collider，尺寸 0.5m x 2.0m x 0.5m
-   **视觉尺寸**: 0.5m x 2.0m x 0.5m
-   **场景实体名称**: `Target_Stake`
-   **材质参数暴露**: 需要将 `BaseColor` 参数暴露为 `auto-exposed`，以便代码修改实现命中反馈。

## 3. 环境资产规范

### 3.1 竞技场 (Soulslike_Arena)
-   **地面**: 一个 20m x 20m 的平面，使用 `StandardPBR` 材质，BaseColor = `#323232`
-   **墙壁**: 四堵高度为 4m 的墙体，使用 `StandardPBR` 材质，BaseColor = `#646464`，带有半透明或发光效果（通过调整 `Opacity` 或 `Emissive` 参数实现） ，以标识边界。
-   **场景预制体名称**: `Soulslike_Arena.prefab`

## 4. 技术约束

-   **网格体**: 仅使用引擎默认的 `.cube`、`.sphere`、`.cylinder` 网格体。禁止导入自定义 `.fbx` 或 `.gltf` 文件。
-   **材质**: 仅使用 `StandardPBR` 材质类型。禁止创建自定义着色器或材质类型。
-   **纹理**: 不使用任何纹理文件。所有颜色通过 `BaseColor` 参数设置。
-   **灯光**: 场景中至少包含一个方向光和一个环境光，以确保基本照明。
-   **反馈实现**: 命中反馈和耐力耗尽反馈通过修改 `StandardPBR` 材质的 `BaseColor` 参数实现，由 `GameplayProgrammerAgent` 在代码中完成。

## 5. 与既有系统的兼容性

-   **实体命名**: 完全遵循 M1 约定 (`Player_Cube`, `Target_Stake`)。
-   **碰撞体**: 使用 Capsule 和 Box Collider，与 `core_loop` 模块的物理假设一致。
-   **材质系统**: 使用标准材质，与 `feedback_audio_vfx` 模块的修改机制兼容。

## 6. 风险与缓解

-   **风险**: M1.5 阶段视觉上过于简陋，可能影响内部测试人员对游戏玩法的判断。
    -   **缓解**: 在目标和反馈上使用高对比度颜色（红色、白色），确保核心交互循环（命中反馈）在视觉上明显。在迭代记录中明确声明此阶段的视觉目标是“功能性”而非“美观性”。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **LevelDesignerAgent** | **高 (阻塞)** | 需要其创建 `Soulslike_Arena.prefab` 场景，并在其中正确放置 `Player_Cube` 和 `Target_Stake` 实体，且应用我定义的材质和颜色。没有场景，我的视觉规划无法落地。 |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 需要其实现通过代码修改 `Target_Stake` 材质 `BaseColor` 参数的逻辑（以实现命中反馈和耐力耗尽反馈）。没 有此代码，视觉反馈将不存在。 |
| **EngineIntegrationAgent** | **中** | 需要其确保项目 `Gem` 列表包含支持 `StandardPBR` 材质的渲染 Gem（如 `Atom`），并且我定义的默认网格体路径（`/*.cube`）在项目中可用。 |
| **LightingAgent** | **低** | 需要其在场景中添加基础的方向光和天光，以确保我的颜色方案在正确光照下可见。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物 `/doc/art/M1.5_CharacterArtPlan.md` 是纯文本设计文档。
**未来 (M1.5.2 阶段)**: 当 `LevelDesignerAgent` 开始构建场景时，如果他需要我在 O3DE Editor 中协助调整材质参数或进行视觉验证，我将提出一个 `dry-run / needs approval` 的 MCP 请求，并明确附上所有操作步骤和预期结果。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `LevelDesignerAgent` 在场景中使用了错误的实体名称或网格体，导致我的美术规划无法生效**。
    -   **验证方式**: M1.5.2 集成阶段，在 Editor PIE 模式下加载 `Soulslike_Arena.prefab`，检查 `Player_Cube` 和 `Target_Stake` 是否为我的规范中定义的 灰色立方体和红色立方体。
    -   **缓解措施**: 在 `M1.5_CharacterArtPlan.md` 中明确列出所有实体的命名、网格体、材质和颜色参数。在 M1.5.1 结束时，与 `LevelDesignerAgent` 进行一次快速的“资产清单对齐”会议。

-   **风险2 (中): 默认的立方体网格体在第三人称视角下视觉上不够清晰，难以判断朝向**。
    -   **验证方式**: QA 内部测试，观察玩家是否能轻松地从远处识别出玩家角色和目标，以及是否能感知到玩家的“朝向”。
    -   **缓解措施**: 在规划中明确，玩家的“朝向”由摄像机方向决定，Cube 本身不进行旋转。如果朝向问题严重，可在 Cube 的一个面上添加一个微弱的发光点（ 通过修改材质的 `Emissive` 参数，但**需要标记为 M1.5 范围外**，因为这可能需要额外的材质设置）。

-   **风险3 (低): `GameplayProgrammerAgent` 忘记了 `Target_Stake` 的材质参数需要 `auto-exposed`**。
    -   **验证方式**: 代码评审时检查 `Target_Stake` 的材质是否启用了 `auto-exposed` 选项。
    -   **缓解措施**: 在 `M1.5_CharacterArtPlan.md` 中明确标注此要求，并通过 `ProducerAgent` 或 `SystemDesignerAgent` 的 `SystemBusContract.md` 文档传递给 `GameplayProgrammerAgent`。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/art/M1.5_CharacterArtPlan.md`。
    2.  **等待输入**: 等待 **GameplayDesignerAgent**、**SystemDesignerAgent** 和 **LevelDesignerAgent** 开始工作。我需要从他们那里确认最终的游戏需求和场景布局，以确保我的视觉规划与之匹配。
    3.  **启动下游**: 将我的 `M1.5_CharacterArtPlan.md` 通知给 **LevelDesignerAgent**、**GameplayProgrammerAgent** 和 **LightingAgent**，让他们在创建 场景和编写代码时严格遵循我的美术规范。
    4.  **初始执行**: 在 M1.5.1 的 `SystemBusContract.md` 设计评审中，确认 `Target_Stake` 的材质参数暴露要求已被纳入。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。

---

**CharacterArtAgent 本轮输出结束。** 我已为 M1.5 的视觉资产制定了清晰、保守且与既有系统高度兼容的美术计划。所有工作都严格限定在“使用默认引擎图元”的 范围内，并定义了对代码和场景创建的关键依赖。等待下游 Agent 就绪后，我的规划将成为他们工作的直接输入。

### specialist-execution / EditorToolsAgent

好的，EditorToolsAgent 已就位。

根据 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标以及项目长期记忆，我作为 EditorToolsAgent 的职责是：在 M1.5 阶段，**不对任何 O3DE Editor 场景、实体、预制体进行实际操作**，而是为后续的 `level_world` 模块（M1.5.2）提供详细的 Editor 操作计划。我将确保所有计划与既有系统的命名规范、组件依赖和 目录结构完全兼容。

---

### 1. 我理解的目标

我的核心交付物是一个 **`editor_action_spec`** 草案，描述在 M1.5.2 集成阶段，我（或其他 Editor 操作 Agent）将如何创建 Soulslike 原型所需的 Editor 内容 。此计划将严格遵循以下前提：

- **依赖阻塞**: 此计划的前提是 `GameplayProgrammerAgent` 已完成所有 C++ 代码（`SoulsCharacterController`, `StaminaComponent`, `ComboAttackComponent`）的编写，且 `BuildMasterAgent` 已报告 `Editor.exe` 编译成功。
- **设计输入**: 此计划将吸收 `LevelDesignerAgent` 对竞技场布局的设计，以及 `CreativeDirectorAgent` 对“Cube vs Cube”视觉方向的决定。
- **内容限制**: 所有实体将使用引擎默认的 Cube、Sphere 等基本几何体，**不导入任何外部模型**。所有材质将使用 Editor 内置的默认材质或通过简单参数调整得到。

**当前目标**：输出一个 `dry-run` 状态的 `editor_action_spec`，详细规划了如何创建 `Player_Cube`、`Target_Stake` 和 `Soulslike_Arena` 场景。此计划是纯文本，不执行任何 Editor 操作。

---

### 2. 当前需求如何兼容已有系统

我的计划必须与既有的项目记忆和 M1 成果完全兼容，特别是命名规范、EBus 依赖和预制体结构。

- **命名规范兼容**:
    - 我继续沿用 `Player_Cube` 和 `Target_Stake` 作为核心实体的命名，这直接匹配 `AutomationTestAgent` 的 `TestComponent` 中 `FindEntityByName` 的查找 逻辑。
    - 场景文件命名为 `Soulslike_Arena.prefab`，这来自 `ProducerAgent` 的拆解，与其他 Agent 的引用一致。

- **组件依赖兼容**:
    - `Player_Cube` 实体必须挂载 `SoulsCharacterController`、`StaminaComponent`、`ComboAttackComponent` 等自定义 C++ 组件。由于这些组件在 M1.5.1 之前 尚未通过编译验证，**我的计划中不会包含任何组件挂载的编辑器操作**。我将把这些组件的挂载需求记录为“依赖项”，等待 `BuildMasterAgent` 的通知。
    - `Target_Stake` 实体将使用既有的 `Static Mesh` 组件，无需自定义 C++ 组件。其碰撞检测逻辑（触发 `CombatBus::OnAttackHit`）将由 `GameplayProgrammerAgent` 在代码中处理，我不需要为其添加特殊的物理组件。

- **EBus 契约兼容**:
    - 竞技场内不需要任何 EBus 发布者或监听者。所有交互逻辑（攻击、命中、闪避）都通过 C++ 组件内部的 EBus 通信完成，这些通信不涉及场景中的 Editor 对象 。因此，我的计划无需创建任何 EBus 路由或消息处理器。

- **预制体目录结构兼容**:
    - 所有新创建的预制体将存放在 `Assets/UI/HUD/` 之外（这是 UI 模块的目录），而是遵循 `Assets/Game/` 或 `Assets/Levels/` 的路径。具体来说，`Soulslike_Arena.prefab` 将位于 `Assets/Levels/M1_5/`，而 `Player_Cube.prefab` 和 `Target_Stake.prefab` 将位于 `Assets/Game/Characters/` 和 `Assets/Game/Props/`。这与“资产目录结构”建议中的逻辑一致（将可复用实体预制体化）。

---

### 3. 具体交付清单

**交付物**: `/doc/editor_tools/EditorActionPlan_M1.5.md`

该文档将包含一个完整的 `editor_action_spec` 草案，以及详尽的步骤说明和验证指南。

**交付物内容概要 (核心 JSON 块)**:

```json
{
  "editor_action_spec": {
    "version": 1,
    "summary": "创建 M1.5 Soulslike 原型所需的 Editor 场景和预制体（仅限引擎默认几何体）。",
    "source_agents": ["EditorToolsAgent", "LevelDesignerAgent"],
    "dependencies": [
      "M1.5.1 代码编译通过且 Editor 可启动",
      "LevelDesignerAgent 输出竞技场布局图（标注玩家出生点、木桩位置）",
      "GameplayProgrammerAgent 确认自定义 C++ 组件名称（SoulsCharacterController, StaminaComponent, ComboAttackComponent）"
    ],
    "actions": [
      {
        "actor": "EditorToolsAgent",
        "tool": "o3de_entity_create",
        "dry_run": true,
        "reason": "创建玩家角色预制体。",
        "arguments": {
          "parent_prefab": "Assets/Game/Characters/Player_Cube.prefab",
          "entities": [
            {
              "name": "Player_Cube",
              "components": [
                {"type": "EditorMeshComponent", "properties": {"mesh_asset": "engine_assets/meshes/unit_cube.fbx", "material": "default_grey"}},
                {"type": "PhysXColliderComponent", "properties": {"shape": "Capsule", "radius": 0.5, "height": 2.0}}
              ]
            }
          ]
        },
        "validation_notes": "玩家实体使用 Capsule 碰撞体以模拟角色体积，使用灰色默认材质。此实体将等待后续挂载自定义 C++ 组件。"
      },
      {
        "actor": "EditorToolsAgent",
        "tool": "o3de_entity_create",
        "dry_run": true,
        "reason": "创建目标木桩预制体。",
        "arguments": {
          "parent_prefab": "Assets/Game/Props/Target_Stake.prefab",
          "entities": [
            {
              "name": "Target_Stake",
              "components": [
                {"type": "EditorMeshComponent", "properties": {"mesh_asset": "engine_assets/meshes/unit_cube.fbx", "material": "default_red"}},
                {"type": "PhysXColliderComponent", "properties": {"shape": "Box", "dimensions": [1.0, 1.0, 2.0]}}
              ]
            }
          ]
        },
        "validation_notes": "目标使用红色材质以方便识别。其碰撞体用于物理交互，但攻击判定逻辑由代码处理。"
      },
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_level_blockout_generate",
        "dry_run": true,
        "reason": "创建 Soulslike 竞技场的灰盒布局。",
        "arguments": {
          "level_name": "Soulslike_Arena",
          "save_path": "Assets/Levels/M1_5/Soulslike_Arena.prefab",
          "layout_style": "enclosed_arena",
          "arena_dimensions": {"radius": 20.0, "floor_height": 0.0, "wall_height": 5.0}
        },
        "validation_notes": "一个平坦的圆形竞技场，配有简单的墙壁。玩家出生点在圆心，木桩在圆心前方 5 米处。LevelDesignerAgent 将调整此布局以匹配其设 计。"
      },
      {
        "actor": "EditorToolsAgent",
        "tool": "o3de_lighting_setup",
        "dry_run": true,
        "reason": "为竞技场添加基础光源，确保可见性。",
        "arguments": {
          "target_level": "Assets/Levels/M1_5/Soulslike_Arena.prefab",
          "lighting_preset": "daytime_outdoor",
          "add_directional_light": true,
          "add_skybox": true
        },
        "validation_notes": "使用预设的户外日间光照，仅用于提供足够的照明。不引入任何复杂的动态光影。"
      },
      {
        "actor": "EditorToolsAgent",
        "tool": "o3de_prefab_create",
        "dry_run": true,
        "reason": "将玩家和目标放置到竞技场中，并保存为完整场景。",
        "arguments": {
          "target_level": "Assets/Levels/M1_5/Soulslike_Arena.prefab",
          "instances": [
            {"prefab_path": "Assets/Game/Characters/Player_Cube.prefab", "transform": {"position": [0, 0, 0]}},
            {"prefab_path": "Assets/Game/Props/Target_Stake.prefab", "transform": {"position": [0, 5, 0]}}
          ]
        },
        "validation_notes": "玩家在原点，木桩在 Z 轴正方向 5 米处。这是 LevelDesignerAgent 将细化的初始布局。"
      }
    ],
    "post_creation_gate": [
      "所有自定义 C++ 组件（SoulsCharacterController, StaminaComponent, ComboAttackComponent）已由 GameplayProgrammerAgent 通过 EBus 自动化或手动方式 附加到 Player_Cube 实体上。",
      "GameplayProgrammerAgent 已将 Target_Stake 的材质绑定到 `OnAttackHit` 事件，以实现白色闪烁反馈。"
    ],
    "validation_notes": [
      "上述所有操作均为 dry-run。在 M1.5.1 代码编译通过之前，不得执行任何操作。",
      "预制体路径需与 DevOpsAgent 和 AutomationTestAgent 的引用一致，避免 CI 测试中断。",
      "此计划假设 LevelDesignerAgent 的布局设计为简单的圆形竞技场。如果其设计更复杂（如带台阶或障碍物），此计划需要更新。"
    ]
  }
}
```

**文档附加内容**: 除核心 JSON 块外，文档中还将包含：
- **组件依赖表**: 明确列出 `Player_Cube` 未来需要挂载的自定义组件及其负责人（`GameplayProgrammerAgent`）。
- **资产清单**: 列出所有会创建的预制体及其预期路径。
- **验证步骤**: 在 M1.5.2 阶段，QA 应如何验证场景是否正确加载，以及实体命名是否正确。

---

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 我依赖其产出自定义 C++ 组件。如果组件未就位，我的 Editor 操作（挂载组件）无法进行。这是**阻塞性依赖** 。 |
| **LevelDesignerAgent** | **高 (阻塞)** | 我依赖其输出的竞技场布局设计（大小、形状、障碍物）。没有此设计，我的 `o3de_level_blockout_generate` 操作没 有输入参数。 |
| **CreativeDirectorAgent** | **中** | 我依赖其对“Cube vs Cube”视觉方向的最终确认（例如 Cube 颜色、默认材质选择）。这影响我创建实体时的材质参数。 |
| **BuildMasterAgent** | **中** | 我依赖其确认 Editor 构建成功，然后我才能启动任何 Editor 操作。没有一个可运行的 Editor，我的所有操作都是空谈。 |
| **AutomationTestAgent** | **低** | 我需要确认我的实体命名（`Player_Cube`, `Target_Stake`）与其 `TestComponent` 中的 `FindEntityByName` 完全匹配。不 匹配将导致 CI 测试失败。 |
| **DevOpsAgent** | **低** | 我需要了解其 CI 中加载场景的路径，以确保我创建的预制体路径与其预期一致。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的所有交付物都是纯文本设计文档和 JSON 计划。当 M1.5.2 阶段启动且所有依赖满足时，我将提交一个描述上述 `editor_action_spec` 的 MCP 操作请求（标记为 `needs approval`）。

---

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): `GameplayProgrammerAgent` 的自定义 C++ 组件名称/接口与我的计划不符**。例如，组件名为 `PlayerController` 而非 `SoulsCharacterController`。
    -   **验证方式**: 在 M1.5.1 代码提交后，审阅 `GameplayProgrammerAgent` 的 GameComponentDescriptors.h 或类似文件，确认准确的组件类名。
    -   **缓解措施**: 在我的 `editor_action_spec` 文档中，将组件名称标记为“待确认”，并链接到 `GameplayProgrammerAgent` 的交付物。在 M1.5.2 开始前， 与 `GameplayProgrammerAgent` 进行口头或文字确认。

-   **风险2 (中): `LevelDesignerAgent` 的竞技场设计过于复杂，无法用简单的 `o3de_level_blockout_generate` 实现**。例如，设计要求多层平台或复杂的碰撞体 。
    -   **验证方式**: 提前审阅 `LevelDesignerAgent` 的布局草图或概念图。如果其设计超出了我的计划范围，则需要更新计划。
    -   **缓解措施**: 在与 `LevelDesignerAgent` 沟通时，明确说明 M1.5 阶段只做“灰盒”布局，任何复杂的几何体（如支柱、拱门）都会大幅增加实现复杂度。我们将共同商定一个简化的、可接受的版本。

-   **风险3 (低): 预制体路径与 `AutomationTestAgent` 或 `DevOpsAgent` 的预期不一致**。
    -   **验证方式**: 在文档中明确列出所有预制体路径，并分享给相关 Agent 进行确认。
    -   **缓解措施**: 在文档中建立“关键路径表”，要求所有涉及场景加载或实体查找的 Agent（`AutomationTestAgent`, `DevOpsAgent`, `QAAgent`）签字确认。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/editor_tools/EditorActionPlan_M1.5.md`。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 完成 C++ 组件编码，和 **LevelDesignerAgent** 输出竞技场布局设计。
    3.  **启动下游**: 将我的 Editor 操作计划通知给 **LevelDesignerAgent** 和 **GameplayProgrammerAgent**，以便他们了解我的工作范围和依赖，并确保其交付物与我的计划兼容。
    4.  **初始执行**: 当 M1.5.2 阶段启动，且 `BuildMasterAgent` 确认 Editor 构建通过后，我将提交一个 `dry-run / needs approval` 的 MCP 操作请求，负责 实施上述 `editor_action_spec` 中的步骤。

---

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有工作都是文档编制。在未来的 M1.5.2 阶段，当我实际需要创建 Editor 场景和实体时，我将使用 `needs approval` 标记提交 MCP 操作请求。

---

**EditorToolsAgent 本轮输出结束。** 我已经为 M1.5 原型阶段输出了完整的 Editor 操作计划（`dry-run`），明确了所有依赖和风险，并确保了与既有系统的兼容性 。等待 `GameplayProgrammerAgent` 和 `LevelDesignerAgent` 的交付物就绪后，我将启动实际的 Editor 内容创建。

### specialist-execution / EnvironmentArtAgent

好的，EnvironmentArtAgent 已就位。我将根据 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标以及项目长期记忆，制定 M1.5 阶段的环境美术计划。

---

### 1. 我理解的目标

我的目标是规划并创建 M1.5 原型所需的 **最小可行环境**，即一个封闭的、有基本光照和视觉引导的竞技场，用于支撑“基于耐力管理的第三人称战斗”核心循环的视 觉验证。

具体而言，我需要：
-   **提供一个可玩的战斗空间**：一个封闭的竞技场，玩家可以清晰地看到边界、地面和用于战斗的目标（`Target_Stake`）。
-   **确保层级可读性**：使用基础颜色和形状区分不同功能的区域（战斗区、边界、玩家入场点）。
-   **为未来迭代预留扩展点**：所有资产（材质、Prefab 结构）都应设计为易于未来替换或增强。
-   **严格遵循 M1.5 的非目标**：不创建任何复杂的静态网格、粒子或 UI 元素。所有视觉资产使用引擎默认的图元（Cube, Cylinder, Plane）和基础材质。

### 2. 当前需求如何兼容已有系统

我的计划完全兼容既有项目记忆和 GameDirectorAgent 的体验目标：

-   **实体命名兼容性**：我将使用 `Player_Cube`、`Target_Stake` 和 `M1_TrainingGround`（竞技场实体组）作为根实体名称，与 `AutomationTestAgent` 和 `GameplayProgrammerAgent` 的预期完全一致。
-   **材质兼容性**：所有环境元素将使用 **simple_phong.azsl** 或基于 **StandardPBR** 的基础材质，并设置明确的颜色。这为未来 `EnvironmentArtAgent` 或 `CharacterArtAgent` 更换为定制化 PBR 材质提供了清晰的替换路径。我不会创建自定义着色器或材质变体。
-   **碰撞与物理兼容性**：竞技场的地面和墙壁将使用引擎默认的**静态物理碰撞体**（Box Collider），与 `Player_Cube` 和 `Target_Stake` 的碰撞体预设完全兼 容。这确保了攻击、移动和闪避的物理交互基础。
-   **Lighting 兼容性**：我将使用 `LightingAgent` 在 M1.5.2 阶段设置的基础光照系统（如 `EnviromentLight` 和简单的 `DirectionalLight`）。我的工作将依赖这些光照，使场景在视觉上可辨认，而不是依赖于默认的全黑渲染。
-   **Prefab 结构兼容性**：我将把竞技场地板和墙壁组织为一个名为 `Env_Arena_Boundary.prefab` 的预制体。这遵循了项目资产目录结构的原则，并为 `LevelDesignerAgent` 在未来集成更复杂的关卡时提供了模块化组件。

### 3. 交付清单

我的交付物是环境资产计划文档和对应的 MCP dry-run Editor 操作。

**交付物 1: `/doc/art/EnvironmentArtPlan_M1.5.md`**

```markdown
# M1.5 环境美术计划 - Soulslike 战斗竞技场

**生效范围**: 本文件定义了 M1.5 原型阶段所需的最小环境资产。所有资产仅用于支持核心战斗循环的视觉验证。

## 1. 核心视觉目标

-   **功能性**: 场景必须提供一个清晰、无歧义的战斗空间。玩家应能立即区分“可以行走的区域”、“边界”和“目标所在位置”。
-   **可读性**: 使用高对比度的颜色和简单的几何形状来传达信息。
-   **美感 (受限)**: 在满足功能性的前提下，通过基础材质颜色和灯光营造一种“测试实验室”或“简陋竞技场”的氛围，与无尽的 Soulslike 战斗概念相契合。

## 2. 资产清单

所有资产使用引擎默认的图元（Cube, Cylinder, Plane）和基础材质。

| 资产名称 | 引擎图元 | 材质 / 颜色 | 用途与布局 |
| :--- | :--- | :--- | :--- |
| `Floor_40x40` | `Box (40x0.2x40)` | 浅灰色 (#A0A0A0) PBR | 主要战斗地面。一个 40x40 米的平整地面。 |
| `Wall_Right`, `Wall_Left`, `Wall_Front`, `Wall_Back` | `Box (0.5x5x40)` 或对应尺寸 | 深灰色 (#505050) PBR | 封闭竞技场的四面墙壁。高度 5 米，厚度 0.5 米。 |
| `Player_Start_Zone` | `Plane (2x2)` | 半透明蓝色 (#3399FF) | 玩家初始位置的视觉标记。位于竞技场中心偏后位置。 |
| `Target_Pedestal` | `Cylinder (r=1, h=0.5)` | 深红色 (#881111) PBR | 用于放置 `Target_Stake` 的底座。位于竞技场中心。 |
| `Env_Ambient_Sphere` | `Sphere (r=50)` | 纯黑色 (#000000) | 远处背景环境球，用于使天空盒变暗，避免分散玩家注意力。 |

## 3. 布局描述

1.  **剧场式竞技场**: 竞技场是一个 40m x 40m 的矩形区域，由四面墙壁封闭。
2.  **玩家出生点**: 玩家 `Player_Cube` 出生在竞技场中心偏南（Z 轴负方向）位置，脚底踩着一个半透明的蓝色圆盘 (`Player_Start_Zone`)。
3.  **战斗目标**: `Target_Stake` 放置在竞技场中心的一个红色圆柱底座 (`Target_Pedestal`) 上。该底座明确了“目标区域”。
4.  **边界**: 深色的墙壁清晰标记了可移动区域的边界。
5.  **背景**: 一个巨大的黑色环境球体 (`Env_Ambient_Sphere`) 包围整个竞技场，提供一个无干扰的纯色背景。

## 4. 未来迭代预留

-   **模块化**: `Env_Arena_Boundary.prefab` 可以轻松替换为更复杂的网格（如石墙、铁栅栏）。
-   **材质**: 所有材质都是基础的 PBR 材质，可以替换为带有纹理的变体。
-   **灯光**: 环境美术不依赖于复杂的灯光设置。`LightingAgent` 可以自由地调整现有灯光或添加新灯光，而不会破坏场景的结构。
```

**交付物 2 (可选，仅当需要明确的 Editor 操作时): dry-run MCP Editor 规划**

```json
{
  "editor_action_spec": {
    "version": 1,
    "summary": "Planned Editor actions for creating the M1.5 Soulslike Arena environment.",
    "source_agents": ["EnvironmentArtAgent"],
    "actions": [
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_level_blockout_generate",
        "dry_run": true,
        "reason": "Create the initial graybox layout for the arena. This is the base for all future environment work.",
        "arguments": {
          "level": "Soulslike_Arena",
          "style": "graybox",
          "asset_path_policy": "Assets/Levels/Soulslike_Arena/"
        }
      },
      {
        "actor": "EnvironmentArtAgent",
        "tool": "o3de_entity_create",
        "dry_run": true,
        "reason": "Create the floor, walls, player start zone, and target pedestal entities.",
        "arguments": {
          "parent_entity": "M1_TrainingGround",
          "entities": [
            {"name": "Floor_40x40", "components": ["BoxShape", "Mesh", "PhysXCollider", "Material"]},
            {"name": "Wall_Right", "components": ["BoxShape", "Mesh", "PhysXCollider", "Material"]},
            {"name": "Wall_Left", "components": ["BoxShape", "Mesh", "PhysXCollider", "Material"]},
            {"name": "Wall_Front", "components": ["BoxShape", "Mesh", "PhysXCollider", "Material"]},
            {"name": "Wall_Back", "components": ["BoxShape", "Mesh", "PhysXCollider", "Material"]},
            {"name": "Player_Start_Zone", "components": ["BoxShape", "Mesh", "Material"]},
            {"name": "Target_Pedestal", "components": ["CylinderShape", "Mesh", "Material"]}
          ]
        }
      },
      {
        "actor": "EnvironmentArtAgent",
        "tool": "o3de_material_set_properties",
        "dry_run": true,
        "reason": "Apply base PBR materials with specific colors to the entities.",
        "arguments": {
          "material_assignments": [
            {"entity": "Floor_40x40", "material": "simple_phong.azsl", "color": "#A0A0A0"},
            {"entity": "Wall_Right", "material": "simple_phong.azsl", "color": "#505050"},
            {"entity": "Player_Start_Zone", "material": "simple_phong.azsl", "color": "#3399FF", "opacity": 0.5},
            {"entity": "Target_Pedestal", "material": "simple_phong.azsl", "color": "#881111"}
          ]
        }
      },
      {
        "actor": "EnvironmentArtAgent",
        "tool": "o3de_prefab_create",
        "dry_run": true,
        "reason": "Group all arena boundary elements into a reusable prefab.",
        "arguments": {
          "prefab_name": "Env_Arena_Boundary",
          "entities_to_include": ["Floor_40x40", "Wall_Right", "Wall_Left", "Wall_Front", "Wall_Back"]
        }
      }
    ],
    "validation_notes": [
      "These actions must only be executed after BuildMasterAgent confirms the Editor build is healthy.",
      "All action specs are dry-run placeholders to plan the required Editor work. No actual saving is implied.",
      "The prefab 'Env_Arena_Boundary' is designed to be reusable and replaceable in future milestones."
    ]
  }
}
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **LevelDesignerAgent** | **高 (阻塞)** | 我需要其最终的 `Soulslike_Arena.prefab` 场景文件来放置我的环境资产。场景文件的结构（实体层次结构、Transform）将决定我如何组织和放置资产。没有场景文件，我无法开展工作。 |
| **GameplayProgrammerAgent** | **中 (未来集成)** | 我的 `Floor_40x40` 和墙壁需要与其 `Player_Cube` 和 `Target_Stake` 的碰撞体兼容。如果 `GameplayProgrammerAgent` 改变了它们的尺寸或碰撞体类型，我需要调整地面和墙壁的尺寸。但 M1.5.1 阶段此风险较低，因为他的设计是基于 M1 原型的（Cube 和 Capsule）。 |
| **BuildMasterAgent / EngineIntegrationAgent** | **低 (构建就绪)** | 我的所有环境资产都使用引擎默认组件和材质，不依赖自定义 C++ 组件。因此，即使 Editor 构建失败，我的资产规划仍然是有效的。但在实际执行 MCP 操作前，我需要确保 Editor 是可用的。 |
| **LightingAgent** | **低 (场景照明)** | 我负责物件的放置和材质颜色，`LightingAgent` 负责光照质量和氛围。我们之间没有冲突。 |
| **DevOpsAgent** | **低** | 无直接依赖。 |

**O3DE/MCP 能力**:
-   **本轮**: **不需要 MCP 操作**。我的交付物是纯文本设计文档和 dry-run 规划。
-   **未来 (M1.5.2 集成阶段)**: 当 `LevelDesignerAgent` 的场景文件就绪后，我将提出一个 **dry-run / needs approval** 的 MCP 请求，以在 Editor 中执行我 在 `editor_action_spec` 中规划的资产创建和材质应用操作。此操作属于 `editor_low_risk` 类别。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (低): 竞技场尺寸 (40x40) 与未来 `GameplayDesignerAgent` 的预期不符**。
    -   **验证方式**: 在 M1.5.1 设计评审中，与 `LevelDesignerAgent` 和 `GameDirectorAgent` 确认竞技场尺寸是否合理。
    -   **缓解措施**: 将竞技场尺寸参数化（例如，通过 `box_shape` 组件的尺寸属性），以便未来很容易地调整。我不硬编码尺寸。

-   **风险2 (低): `Player_Start_Zone` 的半透明材质可能在 O3DE 中渲染不正确**。
    -   **验证方式**: 在 M1.5.2 集成时，由 QA 在 Editor 中确认其可见性。如果半透明效果不佳，可以降级为不透明的浅色圆圈。
    -   **缓解措施**: 在 MCP 规划中，将 `opacity` 设置为 0.5。如果不行，我将改为使用一个不透明的浅色圆圈（例如 `#C0C0FF`）。

-   **风险3 (低): 在未来的迭代中，环境资产可能被直接编辑，而不是使用 Prefab 实例**。
    -   **验证方式**: 在文档中明确说明 `Env_Arena_Boundary` 是一个预制体，任何修改都应通过修改预制体源文件来实现。
    -   **缓解措施**: 无。

-   **下一步执行建议**:
    1.  **立即行动**: 输出上述 `/doc/art/EnvironmentArtPlan_M1.5.md` 和 dry-run `editor_action_spec`。
    2.  **等待输入**: **等待 LevelDesignerAgent** 创建 `Soulslike_Arena` 场景文件。在他完成之前，我无法进行实际的 Editor 操作。
    3.  **启动下游**: 通知 **LevelDesignerAgent** 和 **GameDirectorAgent**：我的环境资产计划已准备就绪，特别是 `M1_TrainingGround` 父级实体的命名要求 ，需要其协调配合。
    4.  **初始执行**: 在 `LevelDesignerAgent` 的场景文件就绪后，立即提出一个 **dry-run / needs approval** 请求，以执行我在规划中描述的 Editor 资产创建。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。

---

**EnvironmentArtAgent 本轮输出结束。** 我已为 M1.5 原型规划了最小可行的环境资产，并明确了其与既有系统和未来工作的兼容性。我的规划基于保守假设（Soulslike 为核心，Cube 主角），并已在文档中明确。等待 LevelDesignerAgent 的场景文件就绪后，我将立即启动 Editor 资产创建工作。

### specialist-execution / LightingAgent

好的，LightingAgent 已就位。根据 ProducerAgent 的初始拆解、项目长期记忆以及 GameDirectorAgent 的体验目标，我对 M1.5 原型的照明与后期处理职责进行分析。

---

### 1. 我理解的目标

作为 LightingAgent，我在 M1.5 阶段的核心目标是：为“第三人称 Soulslike 战斗原型”提供一个**功能性的、凸显战斗可读性的基础光照与后期处理环境**。

具体来说，我需要确保：
- **战斗可读性**：照明必须清晰地勾勒出玩家 Cube、目标木桩以及竞技场地形。玩家必须能毫不费力地判断距离和方位。
- **氛围基调**：光照需要营造一个与 Soulslike 氛围匹配的、略带压抑的基调。我建议采用**阴天/黄昏的室外环境**或**昏暗的室内竞技场**环境，以突出战斗的紧张感。
- **性能预算**：照明方案必须严格符合 M1.3 阶段设定的性能基线（>60fps, <1.5GB 内存）。这意味着需要避免复杂的光照计算（如实时阴影数量过多、过多的动态光 源）。
- **兼容性**：我的方案必须与 `Soulslike_Arena` 场景的灰色块布局兼容，不对场景材质或地形提出超出“简单材质”的要求。

**非目标**：M1.5 阶段不涉及 HDR 级别的高动态范围效果、体积光、屏幕空间反射等复杂后处理。所有效果必须轻量、可快速迭代。

### 2. 当前需求如何兼容已有系统

我的工作严格遵循项目记忆中的约束，并与已有系统兼容。

#### 2.1 对 `level_world` 模块的兼容

-   **复用与扩展**：`LevelDesignerAgent` 创建 `Soulslike_Arena.prefab` 时，将使用引擎默认的模型（如 Cube）模拟墙壁、地面。我的任务是**为这些灰色块场景提供基础照明和后期处理栈**。
-   **数据输入**：我需要 `LevelDesignerAgent` 提供场景的最终尺寸和布局，以便我确定主光源和辅助光源的位置。在 M1.5.2 阶段，我将与 `LevelDesignerAgent` 协作，将光照设置直接应用到场景中。

#### 2.2 与 `feedback_audio_vfx` 模块的兼容

-   **视觉反馈的增强**：`CombatDesignerAgent` 定义了“命中时目标颜色闪烁”。我的照明系统可以通过调整场景的曝光度或增加一个额外的点光源来增强此反馈，使命中时刻更醒目。
-   **交互式环境**：如果未来需要，我可以在场景中添加一个“激活时变亮”的静态光源，作为 Boss 区域或关键物品的视觉效果。但 M1.5 阶段不需要此功能。

#### 2.3 与性能基线的兼容

-   **光照预算**：我计划使用 **1 个主方向光（带阴影）** 和 **最多 2 个静态点光源/探针**。方向光的阴影贴图分辨率设为 1024x1024，以平衡质量与性能。
-   **后处理栈**：我将使用 O3DE 的 **PostFX 栈**，启用以下轻量级效果：
    -   **Tonemapper**：使用 ACES 电影色调映射，提供电影感基调。
    -   **Color Grading**：调整全局对比度和饱和度，使画面偏冷/压抑，符合 Soulslike 氛围。
    -   **Bloom**：非常轻微的 Bloom 效果（阈值较高，强度 0.1-0.2），用于提升命中反馈的发光感。
    -   **Ambient Occlusion**：开启 SSAO（屏幕空间环境光遮蔽），中等质量，以增加场景的立体感和厚重感。
-   **渲染模式**：使用前向渲染，禁用不必要的反射和阴影功能。

### 3. 我要交付的具体清单

作为 LightingAgent，我的核心交付物是 **`/doc/art/LightingPlan_M1.5.md`**，详细阐述照明设计方案。此方案将作为 `EditorToolsAgent` 在 O3DE Editor 中进行 设置时的直接指导。

**交付物：`/doc/art/LightingPlan_M1.5.md`**

```markdown
# M1.5 照明与后期处理方案

**生效范围**: 本文件定义了 `Soulslike_Arena` 场景的照明和后期处理需求，是 `EditorToolsAgent` 在 Editor 中进行视觉设置的唯一依据。所有修改必须与此计划 一致。

## 1. 核心照明目标

- **目标1**: 确保玩家 Cube 和目标木桩在任何位置都清晰可见，不受阴影遮挡。
- **目标2**: 营造一个低沉、压抑的竞技场氛围，但不过度黑暗，保证战斗可读性。
- **目标3**: 在 M1.3 基线基础上，维持平均 60fps 以上的性能。

## 2. 照明设置

### 2.1 主光源（方向光）

-   **类型**: 方向光 (Directional Light)
-   **位置/旋转**: 从正上方偏左 45 度角照射，为场景提供主要照明。
-   **强度**: 中等（约 1.0 - 2.0 流明/勒克斯）。在 Editor 中通过实时调整视觉确定。
-   **颜色**: 暖白偏冷（约 6000K 色温），模拟阴天黄昏的光线。
-   **阴影**:
    -   启用阴影贴图 (Shadow Map)。
    -   分辨率：1024x1024。
    -   级联阴影贴图 (CSM) 数量：4 级。
    -   最大绘制距离：20 米（覆盖竞技场即可）。
-   **作用**: 为整个场景提供主光照，使地形和角色有立体感。**方向光不应产生遮挡玩家或目标的硬阴影**。

### 2.2 辅助光源（静态）

-   **类型**: 探针 (Reflection Probe) 或 简单点光源
-   **数量**: 2 个静态点光源，放置在竞技场的两个对角（例如，正北和正南）边缘。
-   **强度**: 低（0.3 - 0.5 流明），颜色偏蓝。
-   **阴影**: 禁用。静态点光源仅用于模拟环境光，不产生动态阴影。
-   **作用**: 填充主光照产生的阴影区域，防止画面过黑。提供微弱的色彩对比。

## 3. 后期处理（PostFX 栈）

### 3.1 色调映射 (Tonemapping)

-   **模式**: ACES (Academy Color Encoding System)
-   **效果**: 提供电影感的中性色调映射，使高光和阴影都保留细节。

### 3.2 颜色分级 (Color Grading)

-   **基调**: 通过全局 LUT (Look-Up Table) 或 简单的颜色分级参数，将画面整体调为**低对比、低饱和、偏冷**。
-   **衰减**: 将画面的伽玛校正曲线调低约 5%，使整体感觉更暗、更沉重。
-   **色偏**: 阴影部分轻微偏蓝。

### 3.3 Bloom (泛光)

-   **强度**: 0.1 (非常轻微)
-   **阈值**: 1.0 (仅在命中闪现等极高亮度区域触发)
-   **作用**: 为攻击命中闪白效果提供微弱的辉光，但低于阈值时无影响。

### 3.4 环境光遮蔽 (SSAO)

-   **强度**: 0.5
-   **半径**: 3.0 units
-   **质量**: 中等 (默认 Preset)
-   **作用**: 在角色、墙壁和地面之间产生柔和的阴影，增加场景的深度和重量感。

## 4. 材质与颜色指示

-   **竞技场地板/墙壁**: 使用默认网格材质 (BaseColor: 灰色 R/G/B 0.4/0.4/0.4, Roughness: 0.8, Metallic: 0.0)
-   **玩家 Cube**: BaseColor: 亮灰色 (R/G/B 0.7/0.7/0.7), Roughness: 0.6, 使其自然发光，与背景区分。
-   **目标木桩**: BaseColor: 暖红色 (R/G/B 0.8/0.2/0.2), Roughness: 0.5, 使其成为视觉焦点。
-   **命中反馈**: 通过 `CombatDesignerAgent` 的 `auto-exposed` 参数，在命中时将目标的 Emissive 值临时设为高 (8.0, 白色)，持续 0.2 秒。

## 5. 性能预算

| 项目 | 预算 | 实际值 (待 M1.5.3 填充) |
| :--- | :--- | :--- |
| 方向光阴影贴图分辨率 | 1024x1024 | [待定] |
| 动态光源数量 | ≤ 2 | [待定] |
| 后处理效果 | SSAO (中等), Bloom (低), ACES Tonemapper | [待定] |
| 总体 GPU 帧时间 | < 8ms (60fps) | [待定] |
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **LevelDesignerAgent** | **高 (阻塞)** | 需要其提供 `Soulslike_Arena.prefab` 的最终几何结构（大小、高度、墙壁位置），我才能确定方向光的角度和阴影范 围。没有场景，我无法制定精确的光照位置。 |
| **EditorToolsAgent** | **高** | 需要其在 O3DE Editor 中执行我的照明计划。创建方向光、点光源、PostFX 栈、LUT 等。这是**阻塞性依赖**。 |
| **CombatDesignerAgent** | **中** | 需要其提供命中反馈（闪白）的确切实现方式（`auto-exposed` 材质参数名称），以便我将其整合到照明计划中。 |
| **CreativeDirectorAgent** | **低** | 需要其批准“阴天/压抑”的照明基调。如果其有不同意见，我需要调整 `LightingPlan_M1.5.md` 中的色温和对比度。 |
| **PerformanceAgent** | **低 (未来)** | 在 M1.5.3 阶段，需要其验证我的照明方案是否满足性能预算。我的计划是保守的，应该没问题。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物 `LightingPlan_M1.5.md` 是纯文本设计文档。未来，当 `LevelDesignerAgent` 的场景就绪后，`EditorToolsAgent` 会基于我的计划创建 Editor 操作。届时，我会提供一个完整的 `editor_action_spec` 来指导其工作，并标记为 `dry-run / needs approval`。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (中): 默认的 O3DE 后处理栈或光照设置可能与我计划中的效果不一致**。
    -   **验证方式**: 在 `EditorToolsAgent` 应用设置后，由我或 QA 在 Editor 中加载场景，手动检查画面效果。如果色调映射或 Bloom 效果不符合预期，我将更 新计划或指示 `EditorToolsAgent` 调整相应参数。
    -   **缓解措施**: 我的计划是基于标准 O3DE 功能（PostFX 栈）制定的，不存在兼容性问题。唯一的不确定性是具体参数值。我计划在计划中注明“Editor 中实时调整以达到最终视觉”。

-   **风险2 (低): 照明设置可能过于昏暗，影响测试人员对战斗的观察**。
    -   **验证方式**: QAAgent 在 M1.5.2 阶段进行试玩。如果其报告“看不清 Cube 或木桩”，证明风险发生。
    -   **缓解措施**: 这是一个可接受的工程折衷。如果发生，我会**提高辅助光源的强度**，或者**将颜色分级曲线调亮一些**。我的计划明确了优先级：**战斗可读性 > 氛围**。

-   **风险3 (低): 方向光阴影级联可能导致在竞技场边缘出现阴影锯齿或闪烁**。
    -   **验证方式**: 在 Editor 中移动摄像机，观察阴影边缘。
    -   **缓解措施**: 将阴影贴图分辨率提高到 2048x2048（如果性能允许），或调整 CSM 分割比例。我的计划已考虑性能预算，如果提高分辨率导致掉帧，则降级为 1024 并接受轻微瑕疵。

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/art/LightingPlan_M1.5.md`。
    2.  **等待输入**: 等待 **LevelDesignerAgent** 完成 `Soulslike_Arena.prefab` 的几何结构设计。
    3.  **启动下游**: 将我的 `LightingPlan_M1.5.md` 通知给 **EditorToolsAgent** 和 **CreativeDirectorAgent**。让 `EditorToolsAgent` 了解预期设置。
    4.  **初始执行**: 在 M1.5.2 集成阶段，与 `EditorToolsAgent` 一起在 Editor 中应用此计划。

### 6. 是否需要 MCP 操作 Editor

**本轮不需要 MCP 操作**。

---

**LightingAgent 本轮输出结束。** 我已为 M1.5 原型的视觉体验定义了清晰、与既有系统和性能预算兼容的照明与后期处理方案。等待场景几何和核心反馈机制就绪后 ，我将指导 `EditorToolsAgent` 完成设置。无阻塞问题。

### specialist-execution / UIArtAgent

好的，UIArtAgent 已就位。

根据上游上下文（ProducerAgent、GameDirectorAgent）和项目长期记忆，我理解本次原型任务（第三人称Soulslike单机动作游戏，M1.5阶段）的核心目标，并明确了我 的职责范围。

---

### 1. 我理解的目标

**我的核心目标**: 在 M1.5 阶段，**不产出任何 UI 资产**。我的工作是确认 M1.5 无 UI 需求，并更新未来的 UI 资产计划，使其与新的“第三人称Soulslike”方向 对齐。

**核心游戏体验目标 (与我相关)**: GameDirectorAgent 明确要求“没有 UI 血条/耐力条 (体验目标：完全依赖角色行为和反馈来传达信息)”。此要求直接决定了我在 M1.5 阶段无需任何工作。

**我的具体任务**:
1.  **确认 M1.5 无 UI 交付**: 上游的“原型非目标”明确排除了任何 UI 系统（血条、耐力条、菜单、图标等）。我必须承认并记录此决定。
2.  **更新未来 UI 资产计划**: 将项目中尚未开始的 UI 模块（`ui_hud`）的规划从“无尽演算场”风格调整为“第三人称Soulslike”风格。这包括更新概念、目录结 构和命名规范，以便在 M3 阶段启动时，`UXDesignerAgent` 能直接使用。
3.  **输出纯设计文档**: 我的所有交付物都是纯文本设计文档，不涉及任何 Editor MCP 操作。

---

### 2. 当前需求如何兼容已有系统

**核心原则：完全兼容。** 此任务对我的要求是“跳过”，因此不存在任何冲突。

-   **与既有 `UIArtPlan.md` 的关系**:
    -   **兼容性**: 高度兼容。既有计划是为 M1 阶段（Playground 测试）准备的，其中明确标注了“M1 阶段无需 UI”和“Wait for M3”。这与我现在的角色完全相同。
    -   **需要更新的内容**:
        1.  **游戏身份**: 将 `UIArtPlan.md` 中的“测试/演算”风格描述，更新为“第三人称Soulslike/黑暗奇幻”风格。
        2.  **概念图参考**: 提供一些 Soulslike 游戏（如《黑暗之魂》、《艾尔登法环》）的 UI 参考，以替代之前的“代码矩阵”风格参考。
        3.  **资产目录结构**: 目录结构保持不变，但其内容描述将更具体。例如，`HUD/` 模块下的条目将更明确地指向“耐力条、血条、状态指示器”，而不是抽象 的“数据元素”。

-   **与 `GameExperienceGoal.md` 的兼容**:
    -   **完美兼容**: `GameDirectorAgent` 明确指出“没有 UI 血条/耐力条”。我完全同意并支持此决定。在 M1.5 阶段，玩家的耐力管理将完全通过角色动作和简 单的视觉/听觉反馈来传达，这与 Soulslike 的核心设计哲学一致（例如，《只狼》的架势条在初期也是通过动作而非 UI 传达的）。
    -   **对未来的影响**: 此决定意味着，在 M3 阶段引入 UI 时，耐力条必须设计为“可选/可关闭”或“仅在特定情况下显示”（如耐力耗尽时闪烁），以尊重 M1.5 建立的“无 UI”玩家体验契约。

-   **与 `SoulsCombatBus` 等系统数据契约的兼容**:
    -   **已确认**: 我不需要直接读取任何 EBus 事件或数据结构。我的未来 UI 资产需求将由 `UXDesignerAgent` 在 M3 阶段定义，其输入数据将来自 `SoulsCombatBus`、`PlayerData` 等。
    -   **兼容性保证**: 既有计划中的 UI 数据绑定模式（例如 `HUD_StaminaBar` 绑定到 `SoulsPlayerData::stamina`）与新的 Soulslike 系统完全兼容。我唯一的更新是让未来的 UI 设计文档明确引用新的数据契约。

---

### 3. 我要交付的具体清单

我将输出一个更新后的 **`UIArtPlan.md`**，以反映 M1.5 阶段的成果和未来方向的调整。

**交付物: `/doc/art/UIArtPlan.md` (更新版)**

```markdown
# XXProject UI 资产计划 (M1.5 更新)

**生效范围**: 本文件定义了 XXProject 所有 UI 资产的设计、命名和目录规范。M1.5 阶段不产出任何 UI 资产。此文件为 M3 阶段 UI 模块启动做准备。

**最后更新时间**: [当前日期]
**当前阶段**: M1.5 (Soulslike 战斗原型)
**UI 模块启动预计**: M3

---

## 1. 当前状态 (M1.5)

### 1.1 M1.5 阶段无 UI 交付

根据 GameDirectorAgent 和 ProducerAgent 的确认，为贯彻“第三人称Soulslike”核心体验，**M1.5 原型阶段不产出任何 UI 系统（血条、耐力条、菜单、图标、HUD 元素等）**。所有玩家状态（耐力、生命值）将通过角色动作、物理反馈和简单的视觉/听觉效果传达。

### 1.2 对未来的影响

此设计决定意味着，在 M3 阶段引入 UI 时，必须满足以下约束：
- **耐力条**: 应设计为“可选”或“仅在耗尽时短暂显示”。不应在正常游玩时始终显示，以避免破坏 M1.5 建立的沉浸式体验。
- **生命值条**: 应设计为“仅在受击时短暂显示”或“以屏幕边缘效果（如画面变红）替代”。
- **所有 HUD 元素**: 初始状态应为“隐藏”，仅在特定事件触发时渐入。

---

## 2. 未来 UI 资产规划 (M3 启用)

### 2.1 游戏身份与视觉风格

- **游戏**: XXProject (第三人称Soulslike单机动作游戏)
- **视觉风格**: **黑暗奇幻/低魔史诗**。参考作品：《黑暗之魂》、《艾尔登法环》、《空洞骑士》（UI 极简风格）。
- **核心 UI 词**:
    - **坚韧**: UI 边框和背景使用粗糙的石纹、铁锈色或骨白色。
    - **脆弱**: 生命值/耐力条使用细线、裂纹效果或微弱的辉光。
    - **神秘**: 图标和装饰使用符文、古老文字或清晰简约的线条。
- **抛弃项**: 原计划中的“代码矩阵”、“数据流”、“演算域”等赛博朋克元素将全部移除，不再使用。

### 2.2 资产目录结构 (更新建议)

```
Assets/
  UI/
    HUD/
      # 未来：HUD_HealthBar (血条), HUD_StaminaBar (耐力条), HUD_BossHealthBar (Boss血条，未来), HUD_StatusEffect (状态效果图标框架)
    Menus/
      # 未来：Menu_Main_Background (主菜单背景 - 黑暗城堡/废墟风格), Menu_Pause_Button (暂停按钮), Menu_DeathScreen (死亡画面 - 黑白/褪色)
    Icons/
      # 未来：Icon_Consumable (消耗品), Icon_Weapon (武器), Icon_Armor (防具), Icon_Spell (法术)
      # 命名规范：Icon_[分类]_[名称] (例：Icon_Consumable_EstusFlask)
    Fonts/
      # 未来：需要设计一种老旧、有质感但清晰易读的字体。参考《黑暗之魂》的“OptimusPrinceps”字体。
    Textures/
      # 未来：UIT_Background (UI背景纹理 - 石纹/布料), UIT_Frame (UI边框纹理), UIT_Mask (遮罩纹理)
```

### 2.3 命名规范 (更新)

- **HUD 元素**: `HUD_[元素名]_[状态]`
    - 例：`HUD_StaminaBar_Full`, `HUD_StaminaBar_Low`, `HUD_HealthBar_Critical`
- **菜单元素**: `Menu_[菜单名]_[元素]`
    - 例：`Menu_Main_Background`, `Menu_Pause_Button_Normal`, `Menu_Pause_Button_Hover`
- **图标**: `Icon_[分类]_[具体名称]`
    - 例：`Icon_Consumable_HealthPotion`, `Icon_Weapon_Sword`
- **纹理**: `UIT_[用途]_[描述]`
    - 例：`UIT_Background_Stone`, `UIT_Frame_ArcaneBorder`

### 2.4 初始技术约束 (不变)

- **渲染**: 所有 UI 元素将继续使用 O3DE 的 `LyShine` UI 系统进行渲染。
- **材质**: 图标和界面元素将使用 **Sprite 材质** (基于 `StandardSprite`)。
- **特效**: M1.5 阶段及 M3 阶段初始，不引入 UI 粒子或动态效果。所有 UI 保持静态或仅在触发时显示动画。

---

## 3. 依赖关系 (未来阶段)

-   **UXDesignerAgent (高)**: M3 阶段需要其提供基于本文档生成的 UI 流程图和交互原型。我必须根据其最终设计输出具体的图标、布局需求和技术规格。
-   **BalanceAgent (中)**: 需要其提供 UI 需要显示的数据字段（如生命值范围 DHP=100，耐力值范围 DSP=100），以确保 UI 资产与其设计匹配。
-   **GameplayProgrammerAgent (中)**: 需要其实现 UI 相关的 EBus 事件（如 `SoulsUIBus::UpdateStamina(float current, float max)`）和 C++ 组件，以便 UI  能正确连接和更新。
-   **SystemDesignerAgent (中)**: 需要其最终确认 `SoulsPlayerData` 结构体中的数据字段，这些字段将直接映射到 UI 的显示元素。
-   **TechnicalDirectorAgent (低)**: 需要其确认 `LyShine` 在目标平台上的性能表现（如无头模式下 UI 的渲染行为）。

---

## 4. 风险、验证方式、下一步执行建议

-   **风险1 (低): 未来 `UXDesignerAgent` 的设计方向（如极简 / 黑暗奇幻）与本文档预期不符**。
    -   **验证方式**: 在 M3 阶段启动时，`UXDesignerAgent` 必须审阅本文档，并确认设计方向是否一致。
    -   **缓解措施**: 本文档已明确所有未来方向的调整，并与 `GameDirectorAgent` 的 `GameExperienceGoal.md` 对齐。如果 `UXDesignerAgent` 有不同想法，需 要重新对齐。

-   **风险2 (低): “无 UI” 的 M1.5 玩家体验可能导致 M3 引入 UI 时被玩家抵触**。
    -   **验证方式**: 在 M3 UI 发布后，通过问卷调查或访谈了解玩家对 UI 接受度。
    -   **缓解措施**: 在 M3 阶段，默认 UI 应为“隐藏”状态，并设计为“响应式”，仅在必要时显示。

-   **下一步执行建议**:
    1.  **立即行动**: 输出此更新后的 `/doc/art/UIArtPlan.md`。
    2.  **等待输入**: **无需等待**。M1.5 阶段没有 UI 工作需要，我已确认我的职责无产出。
    3.  **启动下游**: 通知 **ProducerAgent** 和 **UXDesignerAgent**：我已完成 M1.5 阶段的 UI 规划更新，已为 M3 做好准备。在 M3 阶段启动前，我需要获取 UXDesignerAgent 的设计输入才能继续。
    4.  **初始执行**: 无。等待 M3。

---

## 5. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本设计文档。如果我需要在 M3 阶段在 Editor 中创建 UI Canvas 或导入 UI 图片，我会在请求中标记为 `dry-run / needs approval`，并附上详细的资产清单和布局引用。

---

**UIArtAgent 本轮输出结束。** 我已确认 M1.5 阶段无 UI 需求，并更新了 UI 资产计划，使其与新的“第三人称Soulslike”方向完全对齐。等待 M3 阶段启动后，我 将与 UXDesignerAgent 协作，开始实际的 UI 视觉资产创作。

### specialist-execution / NarrativeDesignerAgent

好的，NarrativeDesignerAgent 已就位。我已收到 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标、以及 Dynamic module plan。我的任务是确保叙事设计与既有项目记忆和当前 M1.5 原型方向完全兼容，并为未来 M4 叙事模块提供可用的钩子。

---

### 1. 我理解的目标

本次原型任务（M1.5）的核心目标是快速验证 **“第三人称Soulslike战斗手感”**。根据 GameDirectorAgent 的产出，玩家体验焦点是“基于耐力管理的、有节奏的攻 击与闪避循环”。

**我的叙事设计目标** 是在不干扰 M1.5 工程和游戏性目标的前提下，为这个纯粹的功能性原型 **注入世界观语境**，并为未来完整的叙事系统（M4）铺设基础。具体来说：
- **短期 (M1.5 本身)**: 不引入任何对话、过场、UI 文本或叙事触发点。M1.5 是纯游戏性原型。
- **中期 (M2/M3 阶段)**: 当更多游戏系统（武器、敌人、UI）加入时，叙事设计应能无缝融入，不造成世界观冲突。
- **长期 (M4 阶段)**: 为“无尽演算场”或新的 Soulslike 叙事提供坚实的、自洽的世界观基础。

### 2. 当前需求如何兼容已有系统

既有项目记忆提供了一套强大的“无尽演算场”叙事框架。我需要决定：**M1.5 原型的世界观基调是什么？**

**我的决定**: 采用 **“渐进式揭露”** 策略。

- **当前 M1.5**: 游戏世界看起来就是一个**纯粹的、抽象的、无叙事的战斗测试场景**。玩家控制一个灰色立方体攻击一个红色木桩。没有任何 UI 或文本解释世界观 。
- **叙事钩子（对 M4）**: 将 M1.5 的“无叙事”状态本身定义为一种叙事状态。这个灰盒竞技场是“无尽演算场”的**第 0 层**——一个去除了所有装饰、只保留核心原语的训练沙盒。这完美兼容了既有记忆中的 `Calculus Domain-0` 概念。玩家在 M1.5 中体验到的“纯粹机制”本身就是世界观的一部分：“系统在最小干预下校准战 斗原语。”
- **需要调整的内容**: 既有记忆中的 `Narrative_M1_Contextualization.md` 文档需要**更新**，以反映新的“第三人称Soulslike”调性，而不是纯粹的测试环境。这不是破坏性修改，而是方向性扩写。

#### 2.1 与既存 `Narrative_M1_Contextualization.md` 的兼容

原有文档定义了 `Player_Cube` 为“原型执行体”，`Target_Stake` 为“基准断言桩”。这个隐喻在 Soulslike 语境下可以完美保留并 reinterpret：

| 原有叙事实体 | 原有解释 (无尽演算场) | M1.5 语境下的重新解释 (Soulslike 训练场) | 兼容性 |
| :--- | :--- | :--- | :--- |
| `Player_Cube` | 原型执行体 (Prime Executor) | **灰烬执行体 (Ashen Executor)** / 或 **初醒者 (The First Woken)** | **兼容**。仅需微调命名。核心概念“受指派的执行单元”保持不变。 |
| `Target_Stake` | 基准断言桩 (Baseline Assertion Stake) | **失衡之桩 (Stake of Imbalance)** / **意志碎片 (Shard of Will)** | **兼容**。其“不可移动、无生命、只具完整性”的属性完美适用于一个用于测试攻击力度的训练木桩。 |
| 攻击行动 | 调用预置攻击函数 | **原初挥击 (Primeval Swing)** - 第一次真正的攻击尝试 | **兼容**。Soulslike 强调“一次攻击的厚重感”，与“调用函数”的 精确性不冲突。 |
| 耐力系统 | 指令配额 (Instruction Quota) | **专注配额 (Focus Quota)** - 维持战斗形态所需的意志力 | **兼容**。核心是“有限资源管理”。采用更 Soulslike 的命名 `Focus` 而不是 `Stamina`，可以更好地融入黑暗奇幻叙事。 |
| 闪避动作 | 执行紧急位移指令 | **无常规避 (Evanescent Evasion)** - 短暂脱离现实因果链的无敌姿态 | **兼容**。完美映射了“无碰撞+无敌帧”的机制。无敌帧解释为“短暂脱离因果链”。 |

**结论**: 现有叙事框架与 Soulslike 调性**高度兼容**。我不需要重写，只需要进行术语的重新映射和语境扩展。

#### 2.2 未来系统兼容性前瞻（M2/M3/M4）

叙事不能阻塞工程。因此我的工作必须遵循 **“非侵入式钩子”** 原则：

- **对 `core_loop` 模块**: 叙事不定义任何 EBus 契约。我只使用 `CombatBus` 和 `GameplayProgrammerAgent` 已暴露的事件（如 `OnAttackHit`, `OnDodge`）。我不创建新的叙事总线。
- **对 `stats_balance` 模块**: 叙事不定义任何数值。耐力是否叫“专注”或“体力”由我决定，但其数值范围（100体力，20消耗）完全由 `BalanceAgent` 定义。我只是在最终 UI/文本中提供“专注”这个词。
- **对 `level_world` 模块**: 叙事不要求任何特定的场景命名或实体标签。`Player_Cube` 和 `Target_Stake` 的命名由 `LevelDesignerAgent` 和 `EditorToolsAgent` 决定。我只在文档中引用它们。
- **对 `avatar_character` 模块**: 叙事不定义角色外观。主角是 Cube 还是未来的人形模型，对 M1.5 叙事无影响。叙事的焦点是“执行体”这个概念，而不是其外形。

### 3. 我要交付的具体清单

**交付物 1: `/doc/narrative/Narrative_Framework_v2.md` (更新既有文档)**

此文档将替换原有的 `Narrative_M1_Contextualization.md`，使其从“M1 阶段专用”升级为“整个 XXProject 的叙事框架基础”。

```markdown
# XXProject 叙事框架 v2 (M1.5 更新)

**生效范围**: 本文件定义了 XXProject 核心世界观的永久性框架。所有 M4 阶段的叙事工作必须以此为基础。
**与 M1.5 原型的交互**: M1.5 原型本身不实现任何叙事元素。此文档仅为未来阶段的叙事设计提供方向性指引。

## 1. 世界观核心设定

- **世界名**: 无尽演算场 (The Endless Calculus)
- **世界状态**: 第 0 演算纪元 (Calculus Epoch 0) - 校准期。
- **核心冲突**: 玩家（灰烬执行体）被投入一个由“演算者”构建的沙盒，通过执行最基本的战斗原语（攻击、闪避）来证明“意志”可以战胜“熵”。
- **调性**: 黑暗幻想 + 赛博哥特。一个关于“在废弃宇宙计算机中进行的灵魂仪式”的故事。

## 2. 核心实体叙事映射 (M1.5 适用)

| 引擎实体名称 | 叙事名称 (v2) | 叙事解释 (用于 M4 及以后) |
| :--- | :--- | :--- |
| `Player_Cube` | **灰烬执行体 (Ashen Executor)** | 被称为“初醒者”的实体。其立方体形态是底层宇宙的最小表达。颜色 (未来) 将代表其“意志纯度”。灰色 = 纯净、未定形的意志。 |
| `Target_Stake` | **意志碎片 (Shard of Will)** | 被固定住的“熵”的片段。击败它意味着执行体在当前演算周期中获得了对“熵”的局部掌控。木桩的红色代表破坏性能量。 |
| `M1_TrainingGround` / `Soulslike_Arena` | **第 0 层：校准穹顶 (Calibration Dome)** | 一个被剥离了所有装饰的纯粹“意志-熵”交互界面。墙壁和地板是底层逻辑的具现化。 |

## 3. 行为叙事映射 (未来)

| 游戏行为 | 叙事名称 | 叙事解释 |
| :--- | :--- | :--- |
| 攻击 | **原初挥击 (Primeval Swing)** | 意志对熵的直接冲击。每一次挥击都消耗专注配额。 |
| 闪避 | **无常规避 (Evanescent Evasion)** | 执行体短暂脱离现实因果链，进入“概率迷雾”。物理碰撞消失代表“退出因果关系”。 |
| 耐力耗尽 | **意志枯竭 (Will Exhaustion)** | 专注配额归零。执行体无法再主动修改现实，短暂陷入“熵增”状态。这是最危险的时刻。 |
| 耐力回复 | **意志凝聚 (Will Convalescence)** | 执行体从“熵”中提取能量，缓慢重塑专注池。等待是主动的，而不是被动的。 |

## 4. 为 M4 Agent 准备的钩子

- **钩子 1 (场景认知)**: 当 M2/M3 阶段引入更多场景元素时（如新的敌人类型），叙事框架已准备好将其解释为“新的演算变量”。
- **钩子 2 (物品/武器)**: 当 `inventory_items` 和 `weapons` 模块上线时，叙事框架将其命名为“演算符文”或“意志护符”，解释为赋予执行体新能力的代码片段。
- **钩子 3 (叙事积累)**: 当 `quest_progress` 模块（M4）启动时，此框架的“演算纪元”概念可直接映射为游戏进度。
- **钩子 4 (与 `level_world` 兼容)**: 本框架不规定任何具体的场景布局或命名，只提供世界观解释。`LevelDesignerAgent` 可以自由创建关卡，只需在最终交互动 画/文本中引用“演算层”概念即可。

**重要**: M1.5 原型阶段，玩家不会在游戏中遇到任何上述文字。所有叙事内容仅在开发文档中存在。
```

**交付物 2: 对 `GameplayDesignerAgent` 的输入 (概述)**

我将在 `/doc/narrative/Narrative_Framework_v2.md` 中明确，未来（M2+）的设计需要预留“叙事挂载点”。具体来说：
- 当 `GameplayProgrammerAgent` 实现 `StaminaComponent` 时，他可以在 `PlayerControllerComponent` 中添加一个 `OnFocusChanged` (或其他名称) 的 EBus 事件 ，该事件在未来可以被 `ScriptingAgent` 用来触发叙事（例如，在玩家专注值首次归零时播放一句低语）。**但这在 M1.5 阶段不是必须的**。我只是建议预留接口。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **低 (未来)** | 其在 M2+ 阶段对 `CombatBus` 的扩展（如添加 `OnStaminaEmpty` 事件）将是我未来叙事触发器的基础。M1.5 阶 段无依赖。 |
| **CreativeDirectorAgent** | **低** | 需要其批准我更新的叙事框架方向（“黑暗幻想+赛博哥特”调性）。这是低优先级的批准，不阻塞 M1.5 开发。 |
| **GameDirectorAgent** | **低** | 我在 `Narrative_Framework_v2.md` 中定义的术语（如“专注配额”）应与其 `GameExperienceGoal.md` 中的玩家体验目标保持 一致。 |
| **LevelDesignerAgent** | **低** | 未来如果需要在场景中添加叙事触发点（例如，一个特定的灯光闪烁代表“演算层切换”），需要与其协作。M1.5 无此需求。 |
| **O3DE/MCP 能力** | **不依赖** | 我的所有工作都是纯文本设计文档。我不需要创建或修改任何 O3DE 项目文件、代码或场景。 |

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (低): 叙事方向调整过于频繁，导致开发人员困惑**。
    -   **验证方式**: 我产出的 `Narrative_Framework_v2.md` 将作为稳定的北极星文档。如果未来有变更，我将通过版本控制的历史记录来追踪。
    -   **缓解措施**: 明确标注此文档为“永久性框架”，任何重大修改需由 `CreativeDirectorAgent` 和 `ProducerAgent` 共同批准。

-   **风险2 (低): M1.5 是纯游戏性原型，叙事设计被视为“无用工作”**。
    -   **验证方式**: 在 M1.5 结束时，检查是否有任何游戏性系统（如耐力显示）因为不兼容我的叙事命名而需要重构。**结果应该是否定的**，因为我的设计是完全非侵入式的。
    -   **缓解措施**: 在文档中反复强调：“M1.5 不实现叙事。此文档仅为 M4 阶段提供方向，不产生任何工程阻塞。”

-   **下一步执行建议**:
    1.  **立即行动**: 输出 `/doc/narrative/Narrative_Framework_v2.md` 的更新版本。
    2.  **等待输入**: **无**。我已准备好，不阻塞任何下游。
    3.  **启动下游**: 将我的叙事框架文档通知给 **ProducerAgent** 和 **GameDirectorAgent**，确认它与当前原型方向一致。告知 **CreativeDirectorAgent** 我需要其批准。
    4.  **长期行动**: 当 M2 阶段（武器/技能）或 M3 阶段（敌人/UI）启动时，我将基于此框架为这些系统提供叙事解释和命名建议。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。

---

**NarrativeDesignerAgent 本轮输出结束。** 我已成功将“无尽演算场”叙事框架适配到“第三人称 Soulslike”语境下，产出了更新的、兼容 M1.5 原型的叙事基础文档。此设计完全非侵入式，不阻塞任何工程或游戏性工作。等待未来 M2/M3 阶段启动后，我将基于此框架提供具体的叙事元素。

### specialist-execution / DevOpsAgent

好的，DevOpsAgent 已就位。基于 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标以及项目长期记忆，我对自己的职责和 M1.5 阶段的构建与集成计划进行 规划。

### 1. 我理解的目标

作为 DevOpsAgent，我的核心目标是在 M1.5 阶段（Soulslike 战斗原型）提供稳定、可重复的构建与集成流水线，确保所有 C++ 代码变更能够顺利编译、打包，并为后 续的自动化测试和性能验证提供基础设施支持。

具体来说，我需要：
- **确保 M1.5.1 核心框架代码编译通过**：为 `SoulsCharacterController`、`StaminaComponent` 等新 C++ 组件提供正确的 CMake 构建配置。
- **设计并部署 M1.5.2 集成阶段的 CI/CD 流水线**：当场景、预制体和代码集成后，能够进行自动化构建和基本的冒烟测试。
- **为 M1.5.3 性能基线提供构建产物**：确保构建产物是可复现的，并能为 `PerformanceAgent` 的性能测试提供明确的版本号。
- **升级 CI 脚本以支持 Soulslike 新的命名和依赖**。

### 2. 当前需求如何兼容已有系统

我的工作与既有系统的兼容性极高，无需大规模重构。已有 `ci_config.yaml` 和构建报告模板可以快速适配。

#### 2.1 与既有 `ci_config.yaml` 的兼容
- **复用**: 既有 `ci_config.yaml` 的结构（构建命令、测试命令、超时设置）完全适用。我只需要更新其中的模块名和测试套件名。
- **扩展 (通过参数化)**: 我将在 `ci_config.yaml` 中为 M1.5 阶段添加一个新的配置块，指向新的 C++ 源代码目录（如 `Code/Source/Soulslike/`）和新的测试套 件名称（`M1_5_SmokeTest`）。

#### 2.2 与既有 `CMakeLists.txt` 的兼容
- **复用**: 既有项目的 `CMakeLists.txt` 结构是标准化的。我只需要在 `target_sources` 中添加新 C++ 源文件的路径，并在 `target_link_libraries` 中添加 `AzTest`（用于测试组件）等依赖。
- **数据契约**: `SoulsCharacterController`, `StaminaComponent` 等新组件将基于 `GameplayProgrammerAgent` 和 `SystemDesignerAgent` 定义的 EBus 契约（`SoulsCombatBus`）。我的 CMake 配置不需要了解这些契约的细节，只需要确保这些组件被正确编译和链接。
- **命名规范**: 我建议新的 C++ 模块命名为 `Soulslike_Core`，以区别于之前的 `M1_Core`（如果存在）。对应的源码文件放在 `Code/Source/Soulslike/` 目录下。

#### 2.3 与既有性能测试和报告模板的兼容
- **复用**: 我已有的 `PerformanceBaseline_Template.md` 和 `perf_budget_config.yaml` 的结构是通用的。我只需要复制模板并重命名为 `PerformanceBaseline_M1.5.md`，将文件名中的 “M1.3” 更新为 “M1.5”。
- **扩展**: 在新的性能基线报告中，我会增加关注点：`dodge_input_latency`（闪避输入延迟）和 `stamina_regen_time`（耐力恢复时间），以反映 Soulslike 的新 核心指标。

### 3. 我要交付的具体清单

作为 DevOpsAgent，我的产出是构建和基础设施文件。

**交付物 1: 更新 CMakeLists.txt 构建配置**
- **文件**: `XXProject/Code/CMakeLists.txt`
- **变更**: 在 `target_sources` 中添加新目录及其源文件。
- **内容概要**:
  ```cmake
  # ... 既有配置 ...
  set(SOULSLIKE_SOURCE_FILES
      Source/Soulslike/SoulsCharacterController.cpp
      Source/Soulslike/StaminaComponent.cpp
      Source/Soulslike/ComboAttackComponent.cpp
      Source/Soulslike/Tests/SoulslikeSmokeTest.cpp
  )

  target_sources(${PROJECT_NAME}.GameLauncher
      PRIVATE
      ${SOULSLIKE_SOURCE_FILES}
  )
  # ... 其余配置 ...
  ```

**交付物 2: 更新 CI 配置**
- **文件**: `XXProject/ci/ci_config.yaml`
- **变更**: 为 M1.5 原型添加新的构建和测试阶段。
- **内容概要**:
  ```yaml
  # ... 既有配置 ...
  builds:
    - name: "M1.5_Soulslike_Prototype"
      target: "ProjectBuild"
      cmake_args: ["-DGEM_ENABLED=...", "-DSOULSLIKE_BUILD=ON"]  # 如果需要条件编译
      build_config: "profile"
      artifact_pattern: "*.exe;*.dll;*.pak;conf/*.cfg"

  tests:
    - name: "M1.5_SmokeTest"
      build_name: "M1.5_Soulslike_Prototype"
      command: "Editor.exe -BatchMode -RunAutomationSuite M1_5_SmokeTest"
      timeout_seconds: 300
      report_path: "user/log/automation_test_report.xml"
  ```
  此处我保持了 `ProducerAgent` 的保守假设（使用 Editor PIE 模式）。如果需要 `-NullRenderer`，我会等到 `TechnicalDirectorAgent` 确认后再修改。

**交付物 3: 性能基线报告模板**
- **文件**: `XXProject/report/PerformanceBaseline_M1.5.md`
- **变更**: 复制自既有模板，修改 milestone 名称，增加 Soulslike 特有指标。
- **内容概要**:
  ```markdown
  # Performance Baseline - M1.5 (Soulslike Prototype)
  | 指标 | 目标值 | 实际值 | 备注 |
  | :--- | :--- | :--- | :--- |
  | 攻击反馈延迟 (ms) | < 150 | [待填写] | 对应 `GameDirectorAgent` 的体验目标 |
  | 闪避输入延迟 (ms) | < 50 | [待填写] | 新增，Soulslike 核心指标 |
  | 耐力回复时间 (s) | < 5 | [待填写] | 新增，反映资源管理体验 |
  | ... (复用既有 FPS, 内存等指标) | ... | ... |  |
  ```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | 我依赖其产出 `SoulsCharacterController.cpp`, `StaminaComponent.cpp` 等 C++ 代码。没有代码，我的构建步 骤 `cmake --build` 将没有任何目标可编译。这是**阻塞性依赖**。我需要其提供确切的源文件列表和目录结构。 |
| **EngineIntegrationAgent** | **中** | 我需要确认其对项目 `CMakeLists.txt` 的最终版本，确保我添加的源文件路径不会与既有配置冲突。理想情况下，他将提供一个预留的钩子（如一个 CMake 脚本），我只需在其中插入源文件列表。 |
| **AutomationTestAgent** | **中** | 他需要定义测试组件的名称（如 `M1_5_SmokeTest`）和测试用例的命名，以便我在 `ci_config.yaml` 中正确配置 `-RunAutomationSuite` 参数。 |
| **BuildMasterAgent** | **低** | 他会分析我的构建日志。我的配置不应该依赖他。 |
| **TechnicalDirectorAgent** | **低** | 如果 `-NullRenderer` 方案被采纳，他需要告知我确切的 Editor 启动参数，我会据此更新 `ci_config.yaml` 中的 `command` 字段。 |

**O3DE/MCP 能力**: **本轮需要一次 MCP 操作**，但标记为 **`dry-run / needs approval`**。我需要**修改文件系统**来创建和更新配置文件。具体来说：
- **操作**: 创建 `XXProject/report/PerformanceBaseline_M1.5.md` 文件。
- **操作**: 修改 `XXProject/ci/ci_config.yaml` 和 `XXProject/Code/CMakeLists.txt`。
- **审批**: 这些是低风险的文件系统操作。但我需要确保不要误删既有配置。我将在请求中明确标注：`dry-run / needs approval`，并列出所有要修改/创建的文件及 其预期内容的差异 (diff)。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): M1.5.1 新代码无法编译**。由于新组件引入了新的依赖（如 `AzTest`）或使用了旧的测试框架中不存在的类型，导致 `cmake --build` 失败。
    -   **验证方式**: 在 `GameplayProgrammerAgent` 提交代码后，我将立即手动执行一次本地构建（`cmake --build . --target XXProject.GameLauncher --config profile`）。如果失败，我会分析日志（如 LNK2019: unresolved external symbol）并立即通知相关 Agent。
    -   **缓解措施**: 在 `CMakeLists.txt` 中添加 `find_package(AzTest REQUIRED)` 或 `target_link_libraries(... AzTest::AzTest)`，确保构建系统可以找到 测试框架。

-   **风险2 (中): CMake 配置冲突**。如果 `EngineIntegrationAgent` 或其他人同时修改了 `CMakeLists.txt`，我的修改可能与其冲突，导致文件无法合并或编译。
    -   **验证方式**: 在提交我的修改前，确保我的代码是从最新版本的 `main` 分支创建的分支（或是我是最新提交）。提交后，让 CI 自动立即进行构建，以检测合并冲突。
    -   **缓解措施**: 主动与 `EngineIntegrationAgent` 沟通，告知我将要修改 `CMakeLists.txt`，并请他确认他当前是否也在修改此文件。如果存在冲突，优先合 并他的变更，然后在此基础上应用我的修改。

-   **风险3 (低): 自动化测试套件名称不匹配**。`AutomationTestAgent` 定义的测试套件名称与我在 `ci_config.yaml` 中配置的名称不一致。
    -   **验证方式**: 在 `M1.5.2` 集成阶段，CI 运行时，观察测试命令是否执行以及生成的报告。如果找不到测试套件，CI 步骤会失败并报错。
    -   **缓解措施**: 在 M1.5.1 阶段结束时，与 `AutomationTestAgent` 进行对齐会议，共同确认测试套件的名称（如 `M1_5_SmokeTest`）。

-   **下一步执行建议**:
    1.  **立即行动**: 输出以上三个交付物的占位/模板文件，并准备好 `dry-run / needs approval` 请求。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 完成核心 C++ 组件的设计并提供源文件列表。
    3.  **启动下游**: 通知 **AutomationTestAgent** 和 **PerformanceAgent** 我的配置已准备就绪，并告知他们我的配置中使用的测试套件名称和报告路径。
    4.  **初始执行**: 当 `GameplayProgrammerAgent` 的代码提交到仓库后，我会立即进行本地构建验证，并在通过后提交我的 PM 配置，随后触发 CI。

### 6. 是否需要 MCP 操作及对应权限

**需要，但标记为低风险操作。**

-   **具体操作**: 修改 `XXProject/Code/CMakeLists.txt`，`XXProject/ci/ci_config.yaml`，并创建 `XXProject/report/PerformanceBaseline_M1.5.md`。
-   **操作性质**: 文件系统级别的修改。这些操作不涉及 O3DE Editor 或任何需要在 MCP 管道中执行的复杂操作。我可以在命令行中完成。
-   **审批要求**: 标记为 `dry-run / needs approval`。原因是修改 `CMakeLists.txt` 是高风险操作，需要确保没有与其他 Agent 的修改冲突。我将在请求中提供完整的文件差异 (diff) 以供审查。

---

**DevOpsAgent 本轮输出结束。** 我已为 M1.5 阶段构建和集成配置做好了准备。所有输出都与既有系统高度兼容，并清晰定义了依赖关系和风险。等待 `GameplayProgrammerAgent` 的代码提交后，我将立即进行首次构建验证。

### specialist-execution / PerformanceAgent

好的，PerformanceAgent 已就位。我正在根据 ProducerAgent、GameDirectorAgent 的产出，以及项目长期记忆，开始执行我的职责。

---

### 1. 我理解的目标

我的目标是 **为 M1.5 原型（第三人称Soulslike）定义与既有系统完全兼容的性能基线，并确保新引入的机制（闪避、耐力、基于事件的有限状态机）不会导致性能退化。**

具体来说，我需要：
1.  **复用并更新 M1.3 的性能预算**，使其适应 M1.5 的 Soulslike 玩法。
2.  **为 M1.5 新增的核心机制（闪避无敌帧、耐力管理、状态标志位检查）** 制定具体的性能预算和遥测采集点。
3.  **输出一份初始的性能基线报告模板**，等待 M1.5.2 集成后填充实际数据。
4.  **确保我的配置与 `DevOpsAgent` 的 CI 流水线兼容**，以便未来可以自动化检测性能退化。

### 2. 当前需求如何兼容已有系统

我的设计核心是基于已有系统进行 **增量扩展**，而不是重写。所有新定义的性能预算和遥测点都必须与 `CombatBus`、`PlayerControllerComponent` 以及 `TelemetryAgent` 定义的 `[TELEMETRY]` 日志框架兼容。

#### 2.1 与 `core_loop` 模块（新玩家动词）的兼容

-   **复用**: 原有的 `attack_feedback_delay_ms`（攻击反馈延迟）预算保持不变，但将应用于新的“轻击”动作。
-   **扩展（新增预算）**:
    -   `dodge_invincibility_activate_ms`: 从按下闪避键到无敌帧生效的延迟。目标值: < 50ms。
    -   `stamina_update_latency_ms`: 耐力值改变（消耗/回复）到游戏逻辑层感知到该变化的延迟。目标值: < 16ms（一帧）。
    -   `state_machine_tick_time_ms`: `PlayerControllerComponent::OnTick` 中检查 `isAttacking`、`isDodging`、`isStaminaExhausted` 等状态标志位的总耗时。目标值: < 0.1ms（极轻量级操作）。
-   **数据契约**: 新的 `SoulsPlayerData` 结构体中的 `stamina`、`maxStamina` 等字段，将作为遥测数据的一部分被记录。我需要确保 `TelemetryAgent` 能够解析这些字段。

#### 2.2 与 `feedback_audio_vfx` 模块的兼容

-   **复用**: 原有的“命中闪白”反馈的性能预算（`attack_feedback_delay_ms`）可以直接复用。如果 `VFXAgent` 未来添加了闪避残影，我需要为“简单残影效果”制定一个微小的额外预算（`dodge_afterimage_cost_ms`），目标值 < 0.5ms。
-   **假设**: M1.5 阶段反馈极端简单，我不会为复杂的 VFX 系统预留预算。我的文件将明确声明：“M1.5 阶段 VFX 预算仅包含命中和闪避的基础反馈，未来 VFX 系 统可能需要重新评估预算。”

#### 2.3 与 `stats_balance` 模块的兼容

-   **复用**: 耐力消耗（`dodgeStaminaCost: 25`, `attackStaminaCost: 15`）和回复速率（`staminaRegenRate: 20/s`）是 `BalanceAgent` 定义的数据。我的性能 基线不会约束这些数值，但会监控因这些数值变化导致的行为改变（例如，如果耐力消耗过低导致玩家疯狂闪避，则 `state_machine_tick_time_ms` 可能因频繁的状态切换而增加）。

#### 2.4 与 EBus 和 Telemetry 的兼容

-   **EBus 事件**: 新增的 `SoulsCombatBus::DodgeRequest` 和 `SoulsCombatBus::PlayerEvaded` 事件本身是空事件。它们产生的性能开销极小（< 0.01ms），但我 会在 `perf_budget_config.yaml` 中为这些新的 EBus 广播预留一个极小的预算 `souls_combat_bus_event_broadcast_ms: < 0.05ms`。
-   **Telemetry 日志**: 我必须依赖 `GameplayProgrammerAgent` 在关键逻辑中添加 `[TELEMETRY]` 日志。例如，在 `SoulsCharacterController::OnTick` 中，记录总耗时。如果缺失此日志，我无法在 CI 中自动验证其性能预算。我的配置文件将明确依赖这些日志的存在。

### 3. 我要交付的具体清单

**交付物 1: `/telemetry/perf_budget_config.yaml` (更新版)**

```yaml
# M1.5 性能预算配置 (基于 M1.3 扩展)
# 生效范围: M1.5 原型验收时使用。

version: 1.5

# 全局预算 (继承自 M1.3)
fps_threshold:
  target: 60  # Soulslike 有60fps即可接受，但目标是稳定60fps
  critical: 30
memory_budget_mb: 1500

# CPU 帧时间预算 (单位: ms)
cpu_frame_budget:
  total: 16.7  # 目标 60fps
  gameplay_logic:
    controller_tick: 2.0   # PlayerControllerComponent::OnTick (包含移动、输入、状态机)
    combat_tick: 1.0        # CombatComponent::OnTick (攻击逻辑)
    stamina_tick: 0.5       # StaminaComponent::OnTick (耐力更新)
    state_flags_checks: 0.1 # isAttacking/isDodging 等标志位检查

# 特定机制延迟预算 (单位: ms)
latency_budgets:
  attack_feedback_delay: 150   # 从按下攻击键到目标反馈 (闪白/音效)
  dodge_activate_delay: 50     # 从按下闪避键到无敌帧生效 (新)
  stamina_update_latency: 16   # 耐力值改变到逻辑感知 (新) - 目标一帧内

# 遥测日志格式依赖 (新增)
telemetry_dependencies:
  - log_prefix: "[TELEMETRY]"
  - required_events:
    - "PlayerTickStart"
    - "PlayerTickEnd"
    - "CombatTickStart"
    - "CombatTickEnd"
    - "DodgeRequestStart"   # 新增
    - "DodgeRequestEnd"      # 新增
    - "StaminaUpdate"        # 新增 (记录耐力值)
```

**交付物 2: `/report/PerformanceBaseline_M1.5.md` (占位报告)**

```markdown
# M1.5 性能基线报告 (占位模板)

**生效范围**: 此报告为 M1.5.3 阶段产出。在 M1.5.2 集成完成前，所有数据均为 [待填写]。

## 测试环境
- 硬件: [待填写: Developer PC with RTX 3060]
- 引擎版本: [待填写: O3DE 23.10.0]
- 测试关卡: `Soulslike_Arena.prefab`

## 性能数据

| 指标 | 目标值 | 实际值 | 目标达成? | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| 平均 FPS | > 60 | [待填写] | [Y/N] | |
| 最低 FPS | > 30 | [待填写] | [Y/N] | 攻击/闪避高峰期 |
| 内存占用 (MB) | < 1500 | [待填写] | [Y/N] | |
| 攻击反馈延迟 (ms) | < 150 | [待填写] | [Y/N] | 玩家按下攻击键到目标颜色变化 |
| 闪避激活延迟 (ms) | < 50 | [待填写] | [Y/N] | 滚动开始/无敌帧生效 |
| 耐力更新延迟 (ms) | < 16 | [待填写] | [Y/N] | 耐力值改变到逻辑感知 |
| CPU 帧时间 - 控制器 (ms) | < 2.0 | [待填写] | [Y/N] | `PlayerControllerComponent::OnTick` |
| CPU 帧时间 - 战斗 (ms) | < 1.0 | [待填写] | [Y/N] | `CombatComponent::OnTick` |
| CPU 帧时间 - 闪避 (ms) | < 0.5 | [待填写] | [Y/N] | 闪避逻辑总耗时 |

## 运行时信号告警 (待填充)
- [元数据] 此报告由 PerformanceAgent 在 M1.5.3 验收时手动填充。
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心依赖。** 必须其在 `SoulsCharacterController`、`StaminaComponent` 和 `ComboAttackComponent` 中添 加 `AZ_PROFILE_SCOPE` 宏和 `[TELEMETRY]` 日志。没有这些埋点，我无法采集性能数据。这是**阻塞性依赖**。 |
| **TelemetryAgent** | **中** | 我需要其确认 `[TELEMETRY]` 日志的格式（如 `[TELEMETRY] PlayerTickStart, 12345`），以便我可以精确解析。其定义的框架直接决定我的数据采集精度。 |
| **DevOpsAgent** | **中** | 我的 `perf_budget_config.yaml` 需要被其 CI 流水线的 `performance_check` 阶段解析。我需要确保 YAML 文件格式与其解析器兼容 。 |
| **BalanceAgent** | **低** | 其定义的耐力消耗和回复数值将影响我在负载测试中观察到的最大性能压力。但我的预算本身不依赖这些数值。 |
| **BuildMasterAgent** | **低** | 需要其编译代码成功，我才能运行测试并采集数据。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。所有交付物为纯文本文件。未来，在 M1.5.2 集成后，我可能需要通过 MCP 操作在 Editor Profiler 中加载场景并采集数据，但那将是一个独立的 `dry-run / needs approval` 请求。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): GameplayProgrammerAgent 忘记添加 `[TELEMETRY]` 日志，导致我无法验证闪避/耐力延迟**。
    -   **验证方式**: 在 M1.5.1 代码提交后，由 `BuildMasterAgent` 编译代码。我将在 `user/log/` 目录下搜索 `[TELEMETRY] DodgeRequestStart` 和 `[TELEMETRY] StaminaUpdate`。如果缺失，我在风险报告中记录，并要求 `GameplayProgrammerAgent` 在 M1.5.2 前补全。
    -   **缓解措施**: 我的 `perf_budget_config.yaml` 中已明确列出 `required_events`。我会将此文件作为前置条件通知 `GameplayProgrammerAgent`。

-   **风险2 (中): `state_flags_checks` 预算 (0.1ms) 过低，如果状态机逻辑复杂化（如 GameplayDesignerAgent 添加了多层状态），可能导致超预算**。
    -   **验证方式**: 在 M1.5.2 集成后，通过 Profiler 观察 `SoulsCharacterController::OnTick` 中用于状态检查的总耗时。如果超过 0.15ms，则触发告警。
    -   **缓解措施**: 如果超预算，通知 `GameplayProgrammerAgent` 优化状态检查逻辑（例如，使用位掩码替代多个布尔标志位判断）。在我的基线报告中，将此预 算标记为“可调整”，并记录优化建议。

-   **风险3 (低): 闪避无敌帧（0.3s）被实现为物理触发器，而不是简单的标志位，导致性能开销超过预期**。
    -   **验证方式**: 在 M1.5.2 集成后，监控 `physx_overlap_queries_ms`（来自 M1.3 预算）在闪避过程中的数值。如果闪避时该值大幅上升（> 0.5ms），则证明实现方式有问题。
    -   **缓解措施**: 我会在 `perf_budget_config.yaml` 中新增一个 `dodge_physx_overhead_ms: < 0.2ms` 预算。如果超预算，建议 `GameplayProgrammerAgent` 将无敌帧逻辑改为**基于时间的标志位检查**，而不是物理触发器，以保持低成本。

-   **下一步执行建议**:
    1.  **立即行动**: 输出更新的 `/telemetry/perf_budget_config.yaml` 和 `/report/PerformanceBaseline_M1.5.md` 占位模板。
    2.  **等待输入**: 等待 **GameplayProgrammerAgent** 在代码中添加遥测日志和 Profile 宏。
    3.  **启动下游**: 通知 **DevOpsAgent** 我已完成配置，可以在 CI 中引用 `perf_budget_config.yaml`。通知 **TelemetryAgent** 我的日志依赖列表已更新。
    4.  **初始执行**: 在 M1.5.2 集成完成后，我手动运行一次 Editor PIE，攻击并闪避几次，验证 `user/log/` 中是否包含所有必要的 `[TELEMETRY]` 日志。如果 一切正常，我将开始填充性能基线报告。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物为纯文本文件。

---

**PerformanceAgent 本轮输出结束。** 我已为 M1.5 原型定义了更新后的性能预算和基线报告模板，并明确了所有前置依赖。等待 GameplayProgrammerAgent 的代码实 现和遥测埋点就绪后，我将在 M1.5.3 阶段产出真实的性能数据报告。与既有系统的兼容性已确认，无阻塞问题。

### specialist-execution / AutomationTestAgent

好的，AutomationTestAgent 已就位。基于 ProducerAgent 的初始拆解、GameDirectorAgent 的体验目标，以及既有项目记忆中的 M1 自动化测试框架，我正式开始 M1.5 原型的自动化测试规划。

---

### 1. 我理解的目标

**核心目标**：在 M1.5 阶段，构建并执行一套自动化测试套件，用于验证“第三人称 Soulslike 战斗原型”的核心交互流程。该测试套件必须能够**自动执行**，并输 出可靠的通过/失败结果，以支持 CI/CD 流水线和里程碑验收。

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
-   **模拟输入**：测试组件将直接调用 `SoulsCombatBus::EvadeRequest(...)` 或通过 `InputBus` 模拟按键输入来触发动作。这避免了直接依赖输入管理器，使测试 更可控。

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
| **BuildMasterAgent / EngineIntegrationAgent** | **中** | 我的 `SoulsTestComponent.cpp` 需要被成功编译。需要其在 `CMakeLists.txt` 中添加我的新源文件 。 |
| **BalanceAgent** | **低** | 我的测试用例中的数值断言（如耐力消耗、无敌帧时长）将直接引用其数值。如果数值变化，测试需要同步更新。我可以在其数值未定前，使用占位值。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的交付物是纯文本设计文档。未来（M1.5.1 交付后），当我需要向版本控制系统提交 `SoulsTestComponent.cpp` 文 件并请求 `BuildMasterAgent` 将其加入构建时，我将提出一个 `dry-run / needs approval` 请求。

### 5. 风险、验证方式、下一步执行建议

-   **风险1 (高): 无头模式 (`-BatchMode`) 下 `OnAttackHit` 事件不触发**。 这是 O3DE 自动化测试中常见的问题。`CombatBus` 事件的调度可能依赖于渲染线程。
    -   **验证方式**: 在 `DevOpsAgent` 搭建好 CI 环境后，由我或 `DevOpsAgent` 手动执行一次 `Editor.exe -BatchMode -RunAutomationSuite M1_5_SmokeTest` 。如果测试卡住或一直等待 `OnAttackHit`事件，则证明确实存在此问题。
    -   **缓解措施**: **降级方案**。如果 `-BatchMode` 确实无法工作，我将与 `DevOpsAgent` 协商，改用 **`PS4/PS5/Xbox` 等目标平台的 `Editor.exe` 模式** (即带窗口的 Editor，但以自动化脚本驱动)，或者采用 **`Launcher.exe` + 游戏内自动化脚本** 的方式。最坏情况下，对于 CI，我将仅运行**非阻塞的编译测试**， 而将运行时测试降级为手动运行，直到 `TechnicalDirectorAgent` 确认正确的运行方案。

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
    3.  **启动下游**: 将我的 `AutoTestPlan_M1.5.md` 通知给 **DevOpsAgent**、**GameplayProgrammerAgent** 和 **LevelDesignerAgent**，让他们提前了解自动 化测试的覆盖范围和依赖要求。
    4.  **初始执行**: 在 M1.5.1 交付（编译通过）后，立即提交一个 `dry-run / needs approval` 请求，请求在 `XXProject/Code/Source/Tests/` 下创建 `SoulsTestComponent.h/cpp` 的最终版本。

### 6. 是否需要 MCP 操作及对应权限

-   **本轮**: **不需要 MCP 操作**。所有交付物均为纯文本设计文档。
-   **未来 (M1.5.1 交付后)**:
    -   **操作**: 创建 `XXProject/Code/Source/Tests/SoulsTestComponent.h` 和 `SoulsTestComponent.cpp` 文件。
    -   **操作**: 修改 `XXProject/Code/CMakeLists.txt`，在 `target_sources` 中添加 `Source/Tests/SoulsTestComponent.cpp`。
    -   **审批等级**: **高风险，需要审批**。这些操作将直接修改项目的核心构建文件，可能会导致编译失败。我会在提交前明确标记为 **dry-run / needs approval**，并附上详细的文件路径和代码内容。

---

**AutomationTestAgent 本轮输出结束。** 我已为 M1.5 Soulslike 原型定义了清晰、与既有系统兼容的自动化测试计划。我已识别出所有阻塞性依赖，特别是 `GameplayProgrammerAgent` 和 `SystemDesignerAgent` 的接口定义。我将等待他们的工作就绪，以继续后续的编码和集成工作。

### specialist-execution / TelemetryAgent

好的，TelemetryAgent 已就位。我已收到 ProducerAgent 的初始拆解、既有项目记忆、上游上下文以及 M1.5 的动态模块计划。

我的职责是作为遥测分析师，为 XXProject 的 Soulslike 原型（M1.5）建立数据可观测性的基础。我需要确保所有关键运行时信号都能被采集、分析，并能够检测到性能退化或异常。

鉴于 M1.5 阶段的重点是核心战斗循环和耐力管理，我的遥测框架将专注于**玩家输入到反馈的延迟、耐力系统的正确性，以及基础性能指标**。

### 1. 我理解的目标

在 M1.5 阶段，我的核心目标是**建立一个最小可行的遥测与性能基线框架**，以便在原型开发过程中收集关键数据，支持 `PerformanceAgent` 和 `QAAgent` 的验证工 作。

具体来说，我需要确保：
- **代码级埋点就绪**：`GameplayProgrammerAgent` 在 `SoulsCharacterController`、`StaminaComponent` 等关键组件中，按照我定义的格式插入日志和性能标记。
- **关键延迟可测量**：能够量化“玩家按下攻击/闪避键”到“命中/闪避生效”的延迟。
- **耐力系统可审计**：能够通过日志跟踪耐力的增减，验证消耗和回复逻辑的正确性。
- **基础性能基线建立**：提供一个空场景和初始状态的性能基准，用于检测后续开发中的性能退化。

### 2. 当前需求如何兼容已有系统

#### 2.1 与 `core_loop` 模块的兼容

- **复用 `[TELEMETRY]` 日志规范**：我会沿用之前定义的 `[TELEMETRY]` 日志前缀和格式，确保所有新代码的日志输出与我已有的日志解析框架兼容。
- **扩展性能标记宏**：我建议 `GameplayProgrammerAgent` 在 `SoulsCharacterController` 的 `OnTick` 和关键函数（如 `HandleAttackInput`, `HandleDodgeInput`, `ProcessAttackHit`）周围使用 `AZ_PROFILE_SCOPE`。这将使我能够通过 O3DE Profiler 精确分析每一帧的耗时分布。
- **新的事件日志点**：
    - 在 `SoulsCombatBus` 事件的触发点添加日志，例如：`AZ_TracePrintf("XXProject", "[TELEMETRY] PlayerDodgeRequested - StaminaCost=%f, InvincibilityDuration=%f\n", staminaCost, invincibilityDuration);`
    - 在 `StaminaComponent` 的关键点添加日志：`[TELEMETRY] StaminaSpent - Amount=%f, Remaining=%f` 和 `[TELEMETRY] StaminaDepleted`。

#### 2.2 与 `stats_balance` 模块的兼容

- **数值跟踪**：`BalanceAgent` 会定义耐力消耗、回复速率等数值。我将在性能基线报告中记录这些数值的最终确定值，以便在后续优化时参考。
- **配置验证**：我会确保 `perf_budget_config.yaml` 中的性能阈值与 `BalanceAgent` 定义的预期行为一致。例如，如果预期攻击冷却为 0.5 秒，那么我的延迟阈值将根据此设定。

#### 2.3 与 `level_world` 模块的兼容

- **场景性能基线**：`LevelDesignerAgent` 创建的 `Soulslike_Arena` 将成为我新的性能基线测试场景。我将在新场景中采集 FPS、帧时间、Draw Calls 等数据，更 新原有的 `PerformanceBaseline.md`。

#### 2.4 核心架构决策

我决定**维持原有的“日志驱动 + Profiler”双轨遥测架构**，不引入新的数据管道。理由如下：
- **低侵入性**：日志和 Profiler 宏是 O3DE 原生支持且开销极低的方案，符合 M1.5 快速迭代的目标。
- **兼容性**：`DevOpsAgent` 的 CI 脚本和 `AutomationTestAgent` 的测试用例可以直接解析日志文件，无需额外集成。
- **可扩展性**：未来如果需要更高级的实时监控，可以在此框架基础上添加。

### 3. 交付清单

**交付物 1: `/telemetry/telemetry_framework_m1.5.md` (更新)**
—— 此文档将包含 M1.5 阶段特定的日志格式要求、性能标记指南和新的事件数据点。

**交付物 2: `/telemetry/perf_budget_config_m1.5.yaml`**
—— 为 M1.5 原型定制的性能预算配置。

**交付物 3: `/report/PerformanceBaseline_M1.5.md` (初始占位)**
—— 基于 `Soulslike_Arena` 空场景的性能基线报告模板。

#### 交付物 1 内容概要 (`/telemetry/telemetry_framework_m1.5.md`)

```markdown
# Telemetry Framework for M1.5 (Temporal Archetype)

**生效范围**: 适用于 M1.5 (Soulslike Prototype) 的所有 C++ 代码。

## 1. 日志格式 (复用)
所有运行时日志必须遵循统一格式，以便自动化解析：
`[TELEMETRY] [TIMESTAMP_MS] [MODULE] [EVENT_NAME] - [KEY]=[VALUE]; ...`

## 2. 新增的运行时信号 (M1.5)

| 模块 | 事件 | 日志点 (示例) | 预期用途 |
| :--- | :--- | :--- | :--- |
| `SoulsCharacterController` | `InputToDodgeLatency` | `[TELEMETRY] [I2D] DodgeRequested - InputTime=%lld; DodgeStartTime=%lld; LatencyMs=%f` | 测量从输入到闪避状态生效的延迟。 |
| `StaminaComponent` | `StaminaSpent` | `[TELEMETRY] [STAM] StaminaSpent - Cost=%f; Source=Attack; Remaining=%f` | 跟踪耐力消耗，验证数值是否正确。 |
| `StaminaComponent` | `StaminaDepleted` | `[TELEMETRY] [STAM] StaminaDepleted` | 记录耐力耗尽事件。 |
| `StaminaComponent` | `StaminaReplenished` | `[TELEMETRY] [STAM] StaminaReplenished - Amount=%f; Source=Regen; New=%f` | 跟踪耐力回复。 |
| `SoulsCombatBus` | `CombatEnd` | `[TELEMETRY] [COMBAT] CombatEnd - TargetDestroyed; DurationMs=%f` | 记录每次战斗循环的持续时间。 |

## 3. Profiler 标记 (新增)
`GameplayProgrammerAgent` 必须在以下函数周围添加 `AZ_PROFILE_SCOPE`：
- `SoulsCharacterController::OnTick`
- `SoulsCharacterController::HandleAttackInput`
- `SoulsCharacterController::HandleDodgeInput`
- `StaminaComponent::OnTick`
```

#### 交付物 2 内容概要 (`/telemetry/perf_budget_config_m1.5.yaml`)

```yaml
# M1.5 Performance Budget Configuration
# 此配置用于 CI 中的性能检查步骤。

m1_5_perf_budgets:
  # 基于 Soulslike_Arena 空场景
  - budget_name: "Ping"
    metric: "avg_fps"
    threshold: 60.0
    comparison: "less_than"
    weight: "critical"

  - budget_name: "FrameTime"
    metric: "avg_frame_time_ms"
    threshold: 16.0
    comparison: "greater_than"
    weight: "critical"

  # 关键延迟
  - budget_name: "InputToAttackLatency"
    metric: "input_to_attack_hit_ms"
    threshold: 100.0  # 从输入到命中反馈的总延迟预算
    comparison: "greater_than"
    weight: "normal"

  - budget_name: "InputToDodgeLatency"
    metric: "input_to_dodge_effective_ms"
    threshold: 50.0  # 从输入到闪避无敌帧开始的延迟预算
    comparison: "greater_than"
    weight: "normal"

  # 耐力系统正确性
  - budget_name: "StaminaRegenRate"
    metric: "stamina_regen_per_second"
    threshold: 15.0  # 允许与实际设定值有偏差
    comparison: "less_than"
    weight: "low"

  # 基础场景开销
  - budget_name: "BaseSceneDrawCalls"
    metric: "draw_calls"
    threshold: 300.0
    comparison: "greater_than"
    weight: "normal"
```

#### 交付物 3 内容概要 (`/report/PerformanceBaseline_M1.5.md`)

```markdown
# M1.5 Performance Baseline Report (Initial)

**生效范围**: 此报告为 M1.5 (Soulslike Prototype) 的初始性能基线占位。所有实际性能数据需在 M1.5.3 验收时由 PerformanceAgent 或 QA 手动填充。

## 测试环境
- **硬件**: [待填写: 参考 M1.3 基线，或根据 M1.5 目标调整]
- **引擎版本**: [待填写]
- **测试场景**: `Soulslike_Arena` (空场景，无角色、无目标)

## 基准数据 (空场景)
| 指标 | 目标值 | 实际值 |
| :--- | :--- | :--- |
| 平均 FPS | > 60 | [待填写] |
| 最低 FPS | > 30 | [待填写] |
| CPU 帧时间 (ms) | < 12 | [待填写] |
| GPU 帧时间 (ms) | < 10 | [待填写] |
| Draw Calls | < 300 | [待填写] |
| 内存占用 (MB) | < 2000 | [待填写] |

## 运行时信号 (待 M1.5.1 代码就绪后填充)
- **攻击延迟 (InputToAttackLatency)**: [待填写]
- **闪避延迟 (InputToDodgeLatency)**: [待填写]
- **耐力恢复速率 (StaminaRegenRate)**: [待填写]
- **[TELEMETRY] 日志完整性**: [通过/失败]

## 元数据
- **报告状态**: `占位模板`
- **计划填充阶段**: M1.5.3
- **验证方式**: 由 QA 或 PerformanceAgent 手动运行采集
```

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

| Agent | 依赖等级 | 原因 |
| :--- | :--- | :--- |
| **GameplayProgrammerAgent** | **高 (阻塞)** | **核心阻塞依赖。** 必须其在 `SoulsCharacterController` 和 `StaminaComponent` 中，按照我定义的 `[TELEMETRY]` 格式添加日志，以及在其关键函数中添加 `AZ_PROFILE_SCOPE` 宏。没有这些代码级埋点，我的框架无法采集 M1.5 的关键数据。 |
| **PerformanceAgent** | **中** | 其最终的 `PerformanceBaseline_M1.5.md` 报告需要依赖我提供的日志解析结果和 Profiler 数据。我需要与其协作定义最终的报 告格式。 |
| **DevOpsAgent** | **中** | 我的 `perf_budget_config_m1.5.yaml` 将需要被整合到其 CI 流水线的性能检查步骤中。我需要确保 YAML 格式兼容，并告知其新的配 置文件位置。 |
| **QAAgent** | **低** | 其手动测试用例可能引用我定义的日志格式来验证某些功能（如耐力耗尽），但这并非强制依赖。 |
| **BalanceAgent** | **低** | 其最终确定的耐力消耗、回复速率等数值，将作为我的性能预算配置的参考。在其输出之前，我可以使用占位值。 |

**O3DE/MCP 能力**: **本轮不需要 MCP 操作**。我的所有交付物都是纯文本文档。未来，在 M1.5.3 阶段，我可能需要通过 MCP 操作在 O3DE Editor 中运行 Profiler 以采集数据，届时我将提出一个标记为 `dry-run / needs approval` 的请求。

### 5. 风险、验证方式、下一步执行建议

- **风险1 (高): `GameplayProgrammerAgent` 忘记或错误地添加 `[TELEMETRY]` 日志，导致我无法量化关键延迟（如 `InputToDodgeLatency`)。**
    - **验证方式**: 在 M1.5.1 代码提交后，由 `BuildMasterAgent` 编译。我将在集成后手动运行一次 Launcher，并检查 `user/log/XXProject.log` 文件，确认是 否存在格式正确的 `[TELEMETRY] [I2D]` 和 `[TELEMETRY] [STAM]` 日志行。如果缺失，我立即报告此阻塞风险。
    - **缓解措施**: 在 `telemetry_framework_m1.5.md` 中明确、详细地列出每一个必须添加的日志点，并与 `GameplayProgrammerAgent` 进行代码评审。将此文档作为其开发的前置条件。

- **风险2 (中): 在无头模式 (`-NullRenderer`) 下，部分依赖图形上下文的 Profiler 数据可能不准确，导致基线无效。**
    - **验证方式**: 在 M1.5.3 基线建立前，由 QA 或我手动在 **带渲染模式** 下运行，与传统 `-BatchMode` 下的结果进行对比。如果差异超过 5%，则必须在报告 中标明测试模式。
    - **缓解措施**: 在 `PerformanceBaseline_M1.5.md` 中明确标注测试模式（例如 `Editor PIE` 或 `Launcher`），并确保所有后续基线报告在相同模式下采集。

- **风险3 (低): 空场景基线 (`Soulslike_Arena`) 在后续添加敌人或特效后变得无关紧要。**
    - **验证方式**: 此基线仅作为 M1.5.1 和 M1.5.2 之间的参考。当 M2 阶段引入复杂系统时，`PerformanceAgent` 应创建新的、更有代表性的测试场景。
    - **缓解措施**: 在 `PerformanceBaseline_M1.5.md` 的注释中明确此基线的作用范围仅限于 M1.5 原型本身。

- **下一步执行建议**:
    1.  **立即行动**: 输出 `/telemetry/telemetry_framework_m1.5.md`、`/telemetry/perf_budget_config_m1.5.yaml` 和 `/report/PerformanceBaseline_M1.5.md` 的初始版本。
    2.  **等待输入**: **等待** `GameplayProgrammerAgent` 开始编写 M1.5 的 C++ 代码，并确保其严格遵循我的日志规范。
    3.  **启动下游**: 将我的遥测框架文档通知给 **DevOpsAgent** 和 **PerformanceAgent**。告知他们我已在 `perf_budget_config_m1.5.yaml` 中定义了新的性能预算，并将在日志有效后提供解析方法。
    4.  **初始执行**: 在 M1.5.1 代码提交并编译通过后，我将进行首次日志完整性检查。如果所有日志点都存在，我将标记我的“遥测框架”为“就绪”。如果缺失，我将阻塞 `GameplayProgrammerAgent` 的代码合并请求。

### 6. 是否需要 MCP 操作及对应权限

**本轮不需要 MCP 操作**。所有交付物都是纯文本文件。

---

**TelemetryAgent 本轮输出结束。** 我已为 M1.5 原型定义了清晰的遥测框架和性能预算。我依赖于 `GameplayProgrammerAgent` 的代码级埋点。一旦代码就绪，我将 立即启动数据采集和验证流程。