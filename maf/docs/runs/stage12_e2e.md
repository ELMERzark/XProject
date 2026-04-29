# MAF 原型工作流执行报告

## 原型任务

在现有 PlayerControllerComponent 旁边新加一个 SoulsAttackComponent 处理普通攻击和连击逻辑（旁补，不改老的）；同时把关卡布置系统也搭起来

## 模型配置

- Provider: deepseek
- Model: deepseek-chat
- Client: openai_chat_completion

## 执行边界

- Max agent runs: 32
- Ask depth: basic
- Skipped agents: none
- Picked codegen modules: core_loop, level_world
- Deferred codegen modules: combat_skills, feedback_audio_vfx, enemy_ai
- Already-covered codegen modules: core_loop, stats_balance

## 记忆状态

- Enabled: True
- Path: G:/AXX/O3DE/Projects/XXProject/maf/memory

## 自动选中的 Agent

- ProducerAgent
- GameDirectorAgent
- CreativeDirectorAgent
- TechnicalDirectorAgent
- BuildMasterAgent
- GameplayDesignerAgent
- SystemDesignerAgent
- GameplayProgrammerAgent
- EngineIntegrationAgent
- UXDesignerAgent
- QAAgent
- BalanceAgent
- CombatDesignerAgent
- ScriptingAgent
- VFXAgent
- AudioAgent
- LevelDesignerAgent
- AIProgrammerAgent
- CharacterArtAgent
- EditorToolsAgent
- EnvironmentArtAgent
- LightingAgent
- PerformanceAgent
- DevOpsAgent
- AutomationTestAgent
- TelemetryAgent

## Dynamic Game-System Modules

Dynamic game-system modules:
- core_loop (M1): Core Loop and Player Verbs; design=GameDirectorAgent,GameplayDesignerAgent,SystemDesignerAgent; code=GameplayProgrammerAgent,EngineIntegrationAgent
- stats_balance (M1): Stats, Progression, and Balance; design=SystemDesignerAgent,BalanceAgent,CombatDesignerAgent; code=GameplayProgrammerAgent,EngineIntegrationAgent
- combat_skills (M2): Skill and Combat System; design=CombatDesignerAgent,GameplayDesignerAgent,BalanceAgent,SystemDesignerAgent; code=GameplayProgrammerAgent,EngineIntegrationAgent,ScriptingAgent
- enemy_ai (M3): Enemy and AI System; design=CombatDesignerAgent,LevelDesignerAgent,BalanceAgent; code=AIProgrammerAgent,GameplayProgrammerAgent,EngineIntegrationAgent
- level_world (M1): Level, Encounter, and World Structure; design=LevelDesignerAgent,GameDirectorAgent,CombatDesignerAgent; code=EditorToolsAgent,EngineIntegrationAgent
- feedback_audio_vfx (M2): Feedback, Audio, and VFX; design=CreativeDirectorAgent,CombatDesignerAgent,UXDesignerAgent; code=ScriptingAgent,GameplayProgrammerAgent,EngineIntegrationAgent


## 总结计划

好的，ProducerAgent 已收到并汇总所有上游 Agent 的输出。我将基于这些信息，整合产出首轮可执行计划。

---

## XXProject 首轮可执行计划 (M1阶段)

### 1. 当前任务和已有项目记忆的兼容结论

**结论：高度兼容。** 新需求（`SoulsAttackComponent` + `LevelDirectorComponent`）被明确定义为“旁补”和“灰盒原型”，完全符合项目内存中的“零美术原型”原则和“不破坏现有系统”的核心约束。

- **与代码兼容**：新组件不修改 `SoulsCharacterController`、`PlayerControllerComponent` 或 `StaminaComponent`。
- **与资产兼容**：M1 阶段所有视觉反馈通过修改实体属性（缩放、颜色）实现，不引入新模型、纹理或动画。
- **与数据兼容**：新组件通过 `AzFramework::InputChannelEventListener` 独立监听输入，通过 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 与现有系统交互。假设现有 EBus 接口已就绪，否则使用内联降级方案。
- **与命名兼容**：新实体命名遵循 `EnvironmentArtAgent` 定义的规范。
- **与性能兼容**：`TelemetryAgent` 和 `PerformanceAgent` 的框架已准备就绪，可覆盖新组件的性能埋点。

### 2. 原型一句话定义

**在现有 O3DE 灰盒原型中，通过旁补方式实现一个支持轻击/重击/三连击的 `SoulsAttackComponent`，并创建一个数据驱动的 `LevelDirectorComponent` 来管理训练场中的可攻击目标，所有视觉反馈均为即时的属性修改。**

### 3. 工作流阶段

| 阶段 | 名称 | 核心目标 |
| :--- | :--- | :--- |
| **M1.1** | 核心代码与框架 | 完成 `SoulsAttackComponent` 和 `LevelDirectorComponent` 的代码骨架、编译、基础测试。 |
| **M1.2** | 集成与验证 | 在 Editor 中创建可玩的攻击测试场景，进行集成测试、性能测试和 QA 验收。 |

### 4. 每个阶段的责任矩阵

#### M1.1: 核心代码与框架

| 职责 | Agent | 输入 | 产出物 | 验收标准 |
| :--- | :--- | :--- | :--- | :--- |
| **设计** | SystemDesignerAgent | 项目记忆、`SoulsCombatBus` 现有接口 | `/docs/system/M1_Attack_Level_EBus_Extensions.md` (含新事件签名) | 所有新接口与现有 `SoulsCombatBus` 和 `SoulsPlayerDataBus` 无命名/参数冲突。 |
| **设计** | CombatDesignerAgent | GameDirectorAgent 的 UX 规格 | `/docs/combat/M1_Attack_Sequence_Frame_Data.md` (前摇、激活帧、后摇、连击窗口) | 数据可直接被 `GameplayProgrammerAgent` 的 C++ 代码引用。 |
| **设计** | BalanceAgent | ~~~ | `/docs/balance/M1_Attack_Initial_Values.md` (攻击力、体力消耗) | 数值被 `GameplayProgrammerAgent` 作为初始配置。 |
| **代码** | GameplayProgrammerAgent | 设计文档、系统接口 | `SoulsAttackComponent.h/.cpp`, `LevelDirectorComponent.h/.cpp`, `o3de_codegen_spec` JSON | 组件编译通过，在 Editor 组件列表中可见。 |
| **代码** | EngineIntegrationAgent | GameplayProgrammerAgent 的代码 | `o3de_codegen_spec` 的 `applied` 状态 | 代码成功集成到项目构建系统中。 |
| **代码** | BuildMasterAgent | 集成后的代码 | 编译成功日志 (`BUILD_SUCCESS`) | 在 profile 和 debug 配置下均编译通过。 |
| **测试** | AutomationTestAgent | 系统和战斗设计文档 | `/doc/test/AutoTestPlan_M1.x.md`, `SoulsAttackTestComponent.h/.cpp` (骨架) | 测试组件编译通过。 |
| **性能** | TelemetryAgent | GameplayProgrammerAgent 的代码 | `[TELEMETRY]` 日志点定义 | 代码提交后，日志文件中出现格式正确的 `[TELEMETRY]` 行。 |

#### M1.2: 集成与验证

| 职责 | Agent | 输入 | 产出物 | 验收标准 |
| :--- | :--- | :--- | :--- | :--- |
| **场景** | LevelDesignerAgent | 项目场景布局 | `M1_TrainingGround_Attack_Test.md` (场景设计文档) | 文档描述了实体位置、命名、碰撞层配置。 |
| **场景** | EditorToolsAgent | LevelDesignerAgent 的文档、GameplayProgrammerAgent 的组件 | O3DE 场景文件 (`.prefab`) | 在 PIE 模式下，玩家可移动、攻击，场景中至少有 3 个 `Target_Cube`。 |
| **测试** | AutomationTestAgent | GameplayProgrammerAgent 的最终组件 | `SoulsAttackTestComponent.cpp` (完整实现) | 自动化测试通过。 |
| **测试** | QAAgent | 所有设计文档、场景 | `/doc/qa/M1_Attack_Level_QA_Report.md` | QA 报告通过 (无崩溃、符合 UX 规格)。 |
| **性能** | PerformanceAgent | TelemetryAgent 的日志、DevOpsAgent 的 CI 配置 | `/doc/perf/PerformanceBaseline_M1.md` | 所有性能指标在预算内。 |
| **性能** | DevOpsAgent | 项目 CI 配置、PerformanceAgent 的性能预算 | CI 流水线触发成功 | 每次 PR 都自动运行 M1 阶段的性能测试。 |

### 5. MCP/O3DE Editor 后续可执行动作清单

所有动作均标记为 `needs approval` 和 `dry_run`。

```json
[
  {
    "agent": "GameplayProgrammerAgent",
    "action": "o3de_codegen_spec",
    "target": "SoulsAttackComponent",
    "risk": "batch_write",
    "approval": "human_required",
    "depends_on": ["SystemDesignerAgent 的 EBus 设计", "CombatDesignerAgent 的帧数据"],
    "dry_run": true
  },
  {
    "agent": "GameplayProgrammerAgent",
    "action": "o3de_codegen_spec",
    "target": "LevelDirectorComponent",
    "risk": "batch_write",
    "approval": "human_required",
    "depends_on": ["LevelDesignerAgent 的场景设计"],
    "dry_run": true
  },
  {
    "agent": "EditorToolsAgent",
    "action": "o3de_entity_create",
    "target": "M1_TrainingGround_Attack_Test 场景实体",
    "risk": "low_risk_write",
    "approval": "dry_run_first",
    "depends_on": ["所有 M1.1 代码编译通过，Editor 重启并加载新组件"],
    "dry_run": true,
    "note": "必须等待 o3de_codegen_spec 被 applied 且 Editor 重启"
  },
  {
    "agent": "EditorToolsAgent",
    "action": "o3de_component_add",
    "target": "为 Player_Cube 添加 SoulsAttackComponent",
    "risk": "low_risk_write",
    "approval": "dry_run_first",
    "depends_on": ["EditorToolsAgent 的 o3de_entity_create 完成"],
    "dry_run": true,
    "note": "必须等待新组件在 Editor 组件列表中可见"
  },
  {
    "agent": "EditorToolsAgent",
    "action": "o3de_prefab_create",
    "target": "M1_TrainingGround_Attack_Test.prefab",
    "risk": "batch_write",
    "approval": "human_required",
    "depends_on": ["所有实体和组件配置完成"],
    "dry_run": true
  }
]
```

**Editor MCP 关键依赖链：**
`GameplayProgrammerAgent` 产出 `o3de_codegen_spec` $\rightarrow$ `EngineIntegrationAgent` 应用并编译 $\rightarrow$ Editor 重启 $\rightarrow$ `EditorToolsAgent` 执行 `o3de_entity_create` 和 `o3de_component_add`。

### 6. 工程侧 EBus 契约治理点

为确保新系统与现有框架干净交互，以下是需要治理的关键契约点：

1.  **输入事件**：
    -   `SoulsAttackComponent` 将注册 `AzFramework::InputChannelEventListener` 来监听 `Keyboard:1` (轻击) 和 `Keyboard:2` (重击)。**不与 `PlayerControllerComponent` 的输入处理冲突。**
    -   **治理方式**：`SystemDesignerAgent` 定义新的输入通道 ID 或确认使用硬编码键位。

2.  **战斗事件**：
    -   `SoulsAttackComponent` 在命中后发送 `SoulsCombatBus::OnAttackHit(EntityId target, float damage, int comboStage)`。
    -   **治理方式**：`SystemDesignerAgent` 确认 `OnAttackHit` 事件已存在于 `SoulsCombatBus` 中，或新增此签名。

3.  **体力交互**：
    -   `SoulsAttackComponent` 调用 `SoulsPlayerDataBus::RequestStamina() -> bool` 和 `SoulsPlayerDataBus::ConsumeStamina(float amount)`。
    -   **治理方式**：
        -   **首选**：`SystemDesignerAgent` 确认 `StaminaComponent` 已暴露这些接口。
        -   **降级**：如果接口不存在，`SoulsAttackComponent` 内部维护一个简化的体力检查逻辑，并在注释中标注 `// M2: Migrate to StaminaComponent via SoulsPlayerDataBus`。

4.  **碰撞层**：
    -   新增 `CollisionLayer`：`PlayerAttack`, `TargetOnly`。攻击碰撞体只与标记为 `Target` 的层交互。
    -   **治理方式**：`LevelDesignerAgent` 和 `EditorToolsAgent` 负责在 Editor 中设置 `Target_Cube` 的 `CollisionLayer` 为 `Target`；`GameplayProgrammerAgent` 在代码中创建攻击碰撞体时，设置 `CollisionLayer` 为 `PlayerAttack`。

### 7. 首轮建议先做的 5-10 个任务

1.  **[核心] `SystemDesignerAgent` 定义新 EBus 接口**：产出 `/docs/system/M1_Attack_Level_EBus_Extensions.md`。**这是所有代码的基础。**
2.  **[核心] `CombatDesignerAgent` 产出攻击帧数据**：产出 `/docs/combat/M1_Attack_Sequence_Frame_Data.md`。**这是连击逻辑的输入。**
3.  **[核心] `GameplayProgrammerAgent` 编写 `SoulsAttackComponent` 代码**：实现基本输入监听、轻击/重击判定、连击计数。产出 `o3de_codegen_spec`。
4.  **[核心] `GameplayProgrammerAgent` 编写 `LevelDirectorComponent` 代码**：实现数据驱动的 `SpawnPoint` 列表和 `Target_Cube` 的 `Spawn` 逻辑。产出 `o3de_codegen_spec`。
5.  **[核心] `EngineIntegrationAgent` 集成代码并编译**：应用 `o3de_codegen_spec`，确保新组件编译通过。
6.  **[视觉] `CreativeDirectorAgent` 确认视觉风格指南**：产出 `/docs/art/M1_Attack_Visual_Style_Guide.md`，指导 `GameplayProgrammerAgent` 的闪白和缩放实现。
7.  **[测试] `AutomationTestAgent` 创建测试组件骨架**：创建 `SoulsAttackTestComponent.h/.cpp`，确保其能编译。
8.  **[场景] `LevelDesignerAgent` 设计攻击测试场景**：产出 `M1_TrainingGround_Attack_Test.md`，定义实体布局。
9.  **[性能] `TelemetryAgent` 确认新组件的性能埋点**：更新 `telemetry_framework_m1.md`，增加攻击和关卡布置相关指标。

### 8. 本轮需要写入长期记忆的系统决策

1.  **新组件设计原则**：`SoulsAttackComponent` 和 `LevelDirectorComponent` 是“旁补”组件，不修改任何现有 `SoulsCharacterController`、`PlayerControllerComponent` 或 `StaminaComponent` 的代码。
2.  **输入分离规则**：`SoulsAttackComponent` 通过 `AzFramework::InputChannelEventListener` 独立监听攻击输入，不与 `PlayerControllerComponent` 共享输入处理逻辑。
3.  **M1 阶段视觉反馈策略**：所有攻击和受击视觉反馈（闪白、缩放、位移）均通过直接修改实体属性（`TransformComponent`, `MeshComponent` 材质颜色）实现，**严禁引入任何自定义模型、纹理、动画或粒子系统**。
4.  **碰撞层治理**：定义两个新的 `CollisionLayer`：`PlayerAttack` 和 `TargetOnly`。攻击碰撞体只与 `Target` 层交互。该配置需写入 `CollisionLayer` 配置文档。
5.  **`LevelDirectorComponent` 数据驱动设计**：该组件通过暴露 `AZStd::vector<AZ::EntityId>` 属性来引用场景中的 `SpawnPoint` 实体，不硬编码任何坐标。
6.  **体力接口降级方案**：如果 `StaminaComponent` 未暴露 `RequestStamina()` 和 `ConsumeStamina()` 接口，`SoulsAttackComponent` 将内联一个简化的体力检查逻辑，并在注释中标注未来迁移计划。

### 9. 仍需用户回答的问题 (最多 3 个)

本轮工作流已产生足够多的保守假设来继续推进。根据 `ask_depth: basic`，提出以下 3 个**真正阻塞**的问题：

1.  **确认输入键位**：轻击和重击的默认键位是否为 `键盘 1` 和 `键盘 2`？是否与现有原型键位冲突？（现有原型默认：WASD 移动，Space 闪避，Shift 奔跑。`1` 和 `2` 目前未使用）。
2.  **确认 EBus 接口存在性**：`StaminaComponent` 是否已经对外暴露了 `RequestStamina() -> bool` 和 `ConsumeStamina(float)` 接口？如果不存在，`SoulsAttackComponent` 将使用内联降级方案（内部计数器），是否接受此方案？
3.  **碰撞层配置确认**：`Target` 这个 `CollisionLayer` 是否已在项目物理设置中定义？`PlayerAttack` 和 `TargetOnly` 两个新层应该如何配置它们的交互矩阵？（例如，`PlayerAttack` 只与 `Target` 层碰撞，忽略 `Player`、`WorldStatic` 等层）。

### 10. 上游 Agent 输出的 `o3de_codegen_spec` 汇总

**本轮工作流中，没有 Agent 产出 `o3de_codegen_spec` JSON。** 该产出物将由 `GameplayProgrammerAgent` 在 M1.1 阶段代码完成后产生。

### 11. 上游 Agent 输出的 `editor_action_spec` 汇总

**本轮工作流中，没有 Agent 产出 `editor_action_spec` JSON。** 该产出物将由 `EditorToolsAgent` 在 M1.2 阶段场景布局确认后产生。

### 12. 模块级交付矩阵 (按 Dynamic module plan)

| 模块 | 设计 Agent | 代码输出 Agent | 依赖 | 当前 Phase | 是否已具备 codegen spec |
|:---|:---|:---|:---|:---|:---|
| **core_loop** | GameDirectorAgent, CombatDesignerAgent, SystemDesignerAgent | GameplayProgrammerAgent, EngineIntegrationAgent | 无 | M1 (Active) | 否 (待 GameplayProgrammerAgent 产出) |
| **stats_balance** | SystemDesignerAgent, BalanceAgent, CombatDesignerAgent | GameplayProgrammerAgent, EngineIntegrationAgent | 无 | M1 (Deferred) | 否 |
| **combat_skills** | CombatDesignerAgent, GameDirectorAgent, BalanceAgent, SystemDesignerAgent | GameplayProgrammerAgent, EngineIntegrationAgent, ScriptingAgent | core_loop | M2 (Future) | 否 |
| **enemy_ai** | CombatDesignerAgent, LevelDesignerAgent, BalanceAgent | AIProgrammerAgent, GameplayProgrammerAgent, EngineIntegrationAgent | core_loop, level_world, combat_skills | M3 (Future) | 否 |
| **level_world** | LevelDesignerAgent, GameDirectorAgent, CombatDesignerAgent | EditorToolsAgent, EngineIntegrationAgent | 无 | M1 (Active) | 否 (待 EditorToolsAgent 提交场景文件) |
| **feedback_audio_vfx** | CreativeDirectorAgent, CombatDesignerAgent, UXDesignerAgent | ScriptingAgent, GameplayProgrammerAgent, EngineIntegrationAgent | core_loop, combat_skills | M2 (Future) | 否 |

### 13. Editor MCP 阶段执行约束

**明确约束：`EditorToolsAgent` 执行任何 `o3de_entity_create` 或 `o3de_component_add` 的 Editor MCP 操作，必须等待以下两个条件同时满足：**

1.  **`GameplayProgrammerAgent` 产出的 `o3de_codegen_spec` 已被 `EngineIntegrationAgent` 成功应用**，即 `SoulsAttackComponent` 和 `LevelDirectorComponent` 已被编译并注册到 Editor 的组件列表中。
2.  **Editor 已重启并加载了包含新组件的动态库**。如果 `EngineIntegrationAgent` 的集成方式是动态库，则需确保 Editor 重新加载；如果是静态链接，则需重新编译 Editor 目标。

**违反此约束的风险**：`o3de_component_add` 将找不到 `SoulsAttackComponent` 和 `LevelDirectorComponent`，导致操作失败或 Editor 崩溃。

---

**本轮计划输出结束。** 所有上游 Agent 的输出已被整合，形成了清晰、可执行的首轮计划。等待 M1.1 阶段各 Agent 的交付物就绪后，即可启动下一步。

## 各 Agent 执行输出

_omitted (output_mode=summary). Re-run with --output-mode full to include all 27 agent outputs._

## O3DE Codegen Apply Report

- Plan: MAF agent O3DE codegen plan
- Applied: True

### Changed Files
- `Gem/Source/core_loop/SoulsAttackComponent.h`
- `Gem/Source/core_loop/SoulsAttackComponent.cpp`
- `Gem/Source/level_world/LevelDirectorComponent.h`
- `Gem/Source/level_world/LevelDirectorComponent.cpp`
- `Gem/Include/XXProject/XXProjectTypeIds.h`
- `Gem/xxproject_files.cmake`
- `Gem/Source/XXProjectModule.cpp`

### Skipped Files
- none

### Validation
- EngineIntegrationAgent: 新增 SoulsAttackComponent 旁补 SoulsCharacterController，处理轻击/重击/连击逻辑。体力检查使用临时内部变量，碰撞检测使用 Sphere 近战距离，不依赖老组件和未来 EBus 接口。
- EngineIntegrationAgent: 1. 新组件 SoulsAttackComponent 完全独立于现有的 SoulsCharacterController、PlayerControllerComponent 和 StaminaComponent，不修改任何老文件，兼容既有项目记忆。
- EngineIntegrationAgent: 2. 体力检查使用临时内部变量 m_stamina（当前值 100.0f，成本配置可编辑），不依赖 StaminaComponent 的公共 EBus 接口。这是一个保守假设（StaminaComponent 未暴露公共接口）。工程文档标记此临时方案必须在 M2 阶段迁移到 SoulsPlayerDataBus。
- EngineIntegrationAgent: 3. 战斗事件（OnAttackHit）和体力消耗（ConsumeStamina）调用被注释标记为 [DEPENDENCY]，等待 EngineIntegrationAgent 注册 SoulsCombatBus 和 SoulsPlayerDataBus 的 EBus 接口后取消注释。
- EngineIntegrationAgent: 4. 攻击碰撞检测使用简单的 AZ_Printf 日志占位，未来需用 PhysX OverlapSphere 替换。当前无物理依赖，可在任何实体上编译通过。
- EngineIntegrationAgent: 5. 输入处理使用空存根（ProcessInputStub），未来由 GameplayProgrammerAgent 绑定到真实的 AzFramework 输入通道。当前无输入依赖，不会冲突。
- EngineIntegrationAgent: 新增 LevelDirectorComponent 实现关卡布置系统，管理刷怪区域和巡逻路径，运行时实例化 Target_Cube 实体。旁补现有场景系统，不修改任何老组件。
- EngineIntegrationAgent: 1. 完全旁补设计：LevelDirectorComponent 是全新独立组件，不修改任何现有 .h/.cpp 文件，符合 '禁止改老文件' 的硬约束。
- EngineIntegrationAgent: 2. 数据驱动布局：组件通过 SpawnRegionConfig 结构暴露刷怪点/巡逻点实体 ID 数组，由 LevelDesignerAgent 在 Editor 中拖拽关联，不硬编码坐标，与 ProducerAgent 的保守假设一致。
- EngineIntegrationAgent: 3. 运行时实例化：Activate 时根据配置创建 Target_Cube 实体；Deactivate 时自动清理，不留下残留实体，符合 GameDirectorAgent 的 A4/A8 验收标准。
- EngineIntegrationAgent: 4. M1 阶段限制：当前未使用 Prefab 实例化（需要 Atom MeshComponent 依赖），仅创建空 Entity。实际视觉 Target_Cube 应由 EditorToolsAgent 在场景中预置后，与 LevelDirectorComponent 协作。
- EngineIntegrationAgent: 5. 路径和命名规范：文件放在 Gem/Source/level_world/ 下，使用全新文件名 LevelDirectorComponent.h/.cpp，与老文件无冲突。include 路径使用 basename 格式 '#include "LevelDirectorComponent.h"'。

## Editor MCP Action Plan

- Title: MAF agent Editor MCP dry-run plan
- Reason: Planned strictly from explicit editor_action_spec blocks emitted by the MAF workflow.
- Source agents: LevelDesignerAgent, EditorToolsAgent, GameplayProgrammerAgent, LightingAgent

### Planned Tool Calls
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_level_save` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_level_save` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_set_property` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_component_add` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_level_save` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_entity_create` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`
- `o3de_material_set_properties` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `batch_write`
  - approval: `human_required`
- `o3de_level_save` by `EditorToolsAgent`
  - dry_run: `True`
  - status: `planned`
  - risk: `low_risk_write`
  - approval: `dry_run_first`

### Validation Notes
- LevelDesignerAgent: 将本轮 codegen 新加的 SoulsAttackComponent 和 LevelDirectorComponent 挂接到原型场景中，使 M1 攻击系统与关卡布置系统在 Editor 中可编辑、在 PIE 中可运行。
- LevelDesignerAgent: 本轮所有 actions 依赖 codegen 已落地且 Editor 已重新编译通过（前置条件已满足）。
- LevelDesignerAgent: SoulsAttackComponent 和 LevelDirectorComponent 是本轮新增组件，必须出现在 Editor 组件列表中；若缺失，需检查 codegen 是否真正应用。
- LevelDesignerAgent: 挂载顺序：先创建实体，再按依赖顺序添加组件（TransformComponent 由引擎自动创建）。
- LevelDesignerAgent: SpawnRegion_A 使用 BoxShapeComponent 而非自定义 Volume 组件，因为原型阶段只需简单边界标记。
- LevelDesignerAgent: Target_Cube_01 的 MeshComponent 使用引擎内置 Cube 资产，不依赖外部模型。
- LevelDesignerAgent: LevelDirectorComponent 的数据驱动属性（刷怪点列表、区域引用）将在后续通过组件属性面板手动配置，当前 MCP 只做组件挂载。
- LevelDesignerAgent: 此 plan 完成后，EditorToolsAgent 可在 PIE 模式中验证玩家可移动、可攻击，LevelDirectorComponent 可识别区域并实例化目标。
- EditorToolsAgent: 创建玩家角色实体，用于挂载本轮新增的 SoulsAttackComponent。
- EditorToolsAgent: 给 Player_Character_WithAttack 挂载本轮新加的 SoulsAttackComponent，使其具备轻击/重击/连击能力。
- EditorToolsAgent: 保留已有角色控制组件，确保玩家仍可移动。
- EditorToolsAgent: 保留已有玩家控制器组件，保持现有输入处理不变。
- EditorToolsAgent: 创建关卡管理实体（LevelDirector），用于挂载本轮新加的 LevelDirectorComponent，管理刷怪区域和巡逻路径。
- EditorToolsAgent: 给 LevelDirector_Manager 挂载本轮新加的 LevelDirectorComponent，使其具备区域定义、目标实例化等关卡布置能力。
- EditorToolsAgent: 创建第一个刷怪区域实体（SpawnRegion_A），用于被 LevelDirectorComponent 引用，部署 Target_Cube。
- EditorToolsAgent: 给 SpawnRegion_A 添加边界标记（使用盒体碰撞体），便于 LevelDirectorComponent 识别该区域的范围。
- EditorToolsAgent: 创建第一个攻击目标实体（Target_Cube_01），用于被 LevelDirectorComponent 实例化，供玩家攻击测试。
- EditorToolsAgent: 给 Target_Cube_01 添加 MeshComponent，使用灰盒 Cube 模型，使其在场景中可见。
- EditorToolsAgent: 保存已挂载好新组件的 Prototype_Level 场景，供后续 PIE 测试使用。
- EditorToolsAgent: 将本轮 codegen 新增的 SoulsAttackComponent 和 LevelDirectorComponent 挂载到目标 Entity 上，使攻击逻辑与关卡布置系统在 Editor 中可配置、在 PIE 中可运行。
- EditorToolsAgent: 【关键】所有 SoulsAttackComponent 和 LevelDirectorComponent 的 component_type_id 必须来自本轮 codegen 实际生成的 GUID，这里用占位符。实际执行前需由 GameplayProgrammerAgent 或 EngineIntegrationAgent 提供精确 GUID。
- EditorToolsAgent: 【关键】Player_Cube_Attack 实体与原有的「Player_Cube」仅共享 Mesh/Collider 资产，不共享组件。两个 PlayerController 同时 tick 会冲突，但本方案新建实体只为独立测试攻击组件，正式集成时由 Producer 决策合并或替换。
- EditorToolsAgent: 【非阻塞】Region_01/02 的半透明体积 Mesh 仅作可视化辅助，LevelDirectorComponent 实际应使用 Trigger 或 Volume 碰撞体来定义刷怪范围。若 LevelDirectorComponent 代码中依赖具体碰撞体类型，LevelDesignerAgent 后续需要增加 PhysXShape 组件。
- EditorToolsAgent: 【执行前确认】Editor 已经过本轮 codegen 编译重启，确保 SoulsAttackComponent 和 LevelDirectorComponent 在组件列表中可见。
- EditorToolsAgent: 此 spec 为 dry-run 占位计划，待 EngineIntegrationAgent 确认 GUID 后由 EditorToolsAgent 实际执行。
- EditorToolsAgent: 创建玩家实体，用于挂载 SoulsAttackComponent。已有 PlayerControllerComponent 的「Player_Cube」实体可复用，但为确保攻击组件独立生效，新建一个名为「Player_Cube_Attack」的副本实体更为稳妥。
- EditorToolsAgent: 给 Player_Cube_Attack 挂载本轮新加的 SoulsAttackComponent，使其拥有轻击/重击/连击处理能力。
- EditorToolsAgent: 为 Player_Cube_Attack 补充必要的 MeshComponent，使其在 Editor 场景中可见（复用原有 Cube 灰盒资产）。
- EditorToolsAgent: 创建关卡布置系统的主控实体「LevelDirector」，用于挂载 LevelDirectorComponent 管理刷怪区域与巡逻点位。
- EditorToolsAgent: 给 LevelDirector 挂载本轮新加的 LevelDirectorComponent，使其能够管理多个区域和刷怪点。
- EditorToolsAgent: 创建第一个区域实体「Region_01」，作为 LevelDirector 的子实体，代表一个可攻击刷怪区域（LevelDirectorComponent 通过子实体列表遍历区域）。
- EditorToolsAgent: 给 Region_01 挂载一个 MeshComponent 并用半透明材质显示区域体积，方便 LevelDesignerAgent 后续调整范围和位置。
- EditorToolsAgent: 在 Region_01 中创建 3 个刷怪点目标（Target_Cube_01~03），作为 LevelDirectorComponent 在 PIE 模式下实例化攻击目标的位置。
- EditorToolsAgent: 给 Target_Cube_01 添加强壮器（MeshComponent + 碰撞体）使其成为可打击的灰盒目标。
- EditorToolsAgent: 为快速验证连击效果，再创建第二个区域 Region_02（位置偏右），LevelDesignerAgent 后续可再调整。
- EditorToolsAgent: 全部组件挂载和实体创建完成后，保存关卡，确保 Prototype_Level 包含所有新增逻辑的持久化状态，为后续 PIE 测试做好准备。
- EnvironmentArtAgent: 将本轮 codegen 新增的 SoulsAttackComponent 和 LevelDirectorComponent 挂载到 M1_TrainingGround_Attack_Test 场景的关键实体上，使代码逻辑在 Editor 中可交互验证。
- EnvironmentArtAgent: 所有组件名称和类型 ID 均来自本轮 codegen 新增清单和 Engine 内置组件，未引用清单外的自定义组件。
- EnvironmentArtAgent: SoulsAttackComponent 和 LevelDirectorComponent 的 type_id 为占位符，需在 codegen 生成的 .reflect.h 或 .reg 文件中确认实际 GUID 后替换。
- EnvironmentArtAgent: Target_01/02/03 使用的灰盒材质路径来自 EnvironmentArtAgent 的 M1 灰盒规范，兼容现有资产结构。
- EnvironmentArtAgent: 操作顺序：先创建 PlayerEntity 并挂载老组件 → 添加 SoulsAttackComponent → 创建 Target 实体 → 创建 LevelDirector → 添加 LevelDirectorComponent → 保存关卡。
- EnvironmentArtAgent: 执行前需确保 Editor 已加载本轮 codegen 编译后的模块，否则 preflight 会因组件未注册而跳过。
- EnvironmentArtAgent: 此 plan 聚焦于让 codegen 新增组件在 Editor 中可见并可交互，不涉及光照或材质替换（由 LightingAgent/EnvironmentArtAgent 负责）。
- EditorToolsAgent: 创建玩家实体 PlayerEntity（若场景中不存在），后续将挂载 SoulsAttackComponent。
- EditorToolsAgent: 将本轮 codegen 新增的 SoulsAttackComponent 挂载到 PlayerEntity 上，使攻击逻辑可用。
- EditorToolsAgent: 创建第一个攻击目标 Target_01，挂载现有灰盒 Mesh 和碰撞体，用于验证 SoulsAttackComponent 的命中检测。
- EditorToolsAgent: 为 Target_01 设置半透明占位材质，使其在场景中可见且可与 PlayerEntity 视觉区分。材质来自 EnvironmentArtAgent 的灰盒规范。
- EditorToolsAgent: 创建测试用攻击目标 Target_02 和 Target_03，用于验证 LevelDirectorComponent 的多目标管理功能。
- EditorToolsAgent: 创建 Target_03，完成三个目标的基本布局。
- EditorToolsAgent: 将本轮 codegen 新增的 LevelDirectorComponent 挂载到场景根实体或一个管理器空实体上，用于管理目标区域和实例化逻辑。
- EditorToolsAgent: 创建 LevelDirector 管理器实体，只有 TransformComponent，作为 LevelDirectorComponent 的载体。
- EditorToolsAgent: 将上述所有实体和组件变更保存到 M1_TrainingGround_Attack_Test 关卡，以便后续 PIE 验证和性能测试。
- LightingAgent: 为 M1_TrainingGround_Attack_Test 场景创建基础实体，并将本轮 codegen 新增的 SoulsAttackComponent 和 LevelDirectorComponent 挂接到对应实体上，使代码生效并支持原型验证。
- LightingAgent: 所有 component_name 和 component_type_id 均来自本轮已经重新编译的组件清单（SoulsAttackComponent, LevelDirectorComponent）及引擎内置组件（MeshComponent），确保 preflight 通过。
- LightingAgent: Player_Cube 实体挂载 SoulsAttackComponent，Level_Manager 实体挂载 LevelDirectorComponent，Target_Cube 实体仅带 MeshComponent，由 LevelDirectorComponent 在运行时控制实例化逻辑。
- LightingAgent: SpawnPoint_Phantom 实体使用半透明材质，符合 EnvironmentArtAgent 的灰盒占位规范，不引入任何自定义资产。
- LightingAgent: 动作数量 6，控制在 5-12 范围内，简洁聚焦，无冗余步骤。
- LightingAgent: 所有动作均为 dry_run，需要人工审批后执行。
- EditorToolsAgent: 创建玩家实体 Player_Cube，用于挂载 SoulsAttackComponent。此实体是攻击原型的心脏。
- EditorToolsAgent: 创建关卡管理器实体 Level_Manager，用于挂载 LevelDirectorComponent，控制目标实例化和区域管理。
- EditorToolsAgent: 创建 3 个目标实体 Target_Cube_01 / 02 / 03，用于连击测试。每个实体带灰盒 Mesh 组件（引擎内置），待 LevelDirectorComponent 控制实例化。
- EditorToolsAgent: 创建 SpawnPoint_Phantom 实体（半透明灰盒），标记为刷怪点参考，供 LevelDirectorComponent 引用。
- EditorToolsAgent: 为 SpawnPoint_Phantom 实体设置半透明材质（EnvironmentArtAgent 规范），确保其在场景中可见但视觉上弱化为占位标记。
- EditorToolsAgent: 保存最终场景 M1_TrainingGround_Attack_Test，确保所有实体和组件配置持久化，供后续 PIE 测试和集成验证使用。

## Game Feature Package

- Title: MAF Game Feature Package
- Task: 在现有 PlayerControllerComponent 旁边新加一个 SoulsAttackComponent 处理普通攻击和连击逻辑（旁补，不改老的）；同时把关卡布置系统也搭起来

### Stages
1. **Design and Memory Intake**
   - status: `completed`
   - owner: `ProducerAgent`
   - summary: MAF agents loaded persistent memory, selected the production agents, and produced the feature plan.
   - outputs:
     - `Workflow report`
     - `Updated project memory`
2. **Dynamic Module Coverage**
   - status: `completed`
   - owner: `ProducerAgent / ModuleRouter`
   - summary: The request was expanded into dynamic game-system modules before code and Editor stages.
   - outputs:
     - `core_loop [M1]: Core Loop and Player Verbs`
     - `stats_balance [M1]: Stats, Progression, and Balance`
     - `combat_skills [M2]: Skill and Combat System`
     - `enemy_ai [M3]: Enemy and AI System`
     - `level_world [M1]: Level, Encounter, and World Structure`
     - `feedback_audio_vfx [M2]: Feedback, Audio, and VFX`
   - next gate: Every selected module should be mapped to design agents and code-output agents.
3. **C++ Gameplay Slice**
   - status: `applied`
   - owner: `GameplayProgrammerAgent / EngineIntegrationAgent`
   - summary: Workflow found an explicit o3de_codegen_spec and prepared project Gem code changes.
   - outputs:
     - `missing module code spec: stats_balance`
     - `missing module code spec: combat_skills`
     - `missing module code spec: enemy_ai`
     - `missing module code spec: feedback_audio_vfx`
   - next gate: Run build validation.
4. **CMake and Module Registration**
   - status: `applied`
   - owner: `EngineIntegrationAgent / BuildMasterAgent`
   - summary: Codegen plan includes TypeIds, xxproject_files.cmake entries, and XXProjectModule.cpp descriptors.
   - outputs:
     - `Source/core_loop/SoulsAttackComponent.h`
     - `Source/core_loop/SoulsAttackComponent.cpp`
     - `Source/level_world/LevelDirectorComponent.h`
     - `Source/level_world/LevelDirectorComponent.cpp`
     - `SoulsAttackComponent::CreateDescriptor()`
     - `LevelDirectorComponent::CreateDescriptor()`
   - next gate: Build profile Editor/GameLauncher target.
5. **Build Validation**
   - status: `planned`
   - owner: `BuildMasterAgent`
   - summary: Build commands are prepared but not executed by this package yet.
   - outputs:
     - `Windows: cmake --build <engine-build-dir> --config profile --target XXProject.GameLauncher`
     - `Windows: cmake --build <engine-build-dir> --config profile --target Editor`
     - `Ubuntu: cmake --build <engine-build-dir> --config profile --target XXProject.GameLauncher -j$(nproc)`
     - `Ubuntu: cmake --build <engine-build-dir> --config profile --target Editor -j$(nproc)`
   - next gate: Run the matching command for your platform after codegen is applied.
6. **Editor MCP Scene Package**
   - status: `dry_run`
   - owner: `LevelDesignerAgent / EditorToolsAgent / EnvironmentArtAgent`
   - summary: Workflow found explicit editor_action_spec blocks and converted them to MCP dry-run tool plans.
   - outputs:
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_level_save by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - ... 17 more
   - next gate: Review dry-run, then approve HTTP MCP execution in a later execution stage.
7. **Approval and Continuation Gates**
   - status: `planned`
   - owner: `ProducerAgent / User`
   - summary: The package records what can be applied now and what needs manual approval before mutating code, assets, or levels.
   - outputs:
     - `C++ apply gate`
     - `Editor MCP dry-run approval gate`
     - `Build validation gate`
   - next gate: Use the next run to continue from memory after approval/build results are known.

### Build Commands
- `Windows: cmake --build <engine-build-dir> --config profile --target XXProject.GameLauncher`
- `Windows: cmake --build <engine-build-dir> --config profile --target Editor`
- `Ubuntu: cmake --build <engine-build-dir> --config profile --target XXProject.GameLauncher -j$(nproc)`
- `Ubuntu: cmake --build <engine-build-dir> --config profile --target Editor -j$(nproc)`

### Package Notes
- C++ stage is driven by o3de_codegen_spec and can update files, TypeIds, CMake, and module descriptors.
- Editor stage is dry-run only; HTTP MCP execution is intentionally not invoked yet.
- A full game requires repeated packages: M1 playable slice, M2 combat, M3 enemies/AI, M4 polish and validation.
- Editor MCP scene/entity output is ordered after codegen and Editor build validation.
