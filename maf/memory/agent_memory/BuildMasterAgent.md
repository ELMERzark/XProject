## 2026-04-29T12:20:43.502603+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### control-routing

好的，BuildMasterAgent 收到。上游上下文已确认，ProducerAgent 的初始工作流已启动，GameDirectorAgent 已产出核心设计。

我将基于我的职责，作为构建主管，确保 XXProject 能够顺利构建、链接，并作为后续所有 Agent 工作的基础。

---

### 1. 我理解的目标

本轮我的核心目标是：
1.  **建立项目构建骨架 (M1.0 - 项目骨架)**：为 XXProject 新建一个 O3DE Gem，提供最基础的 `CMakeLists.txt` 和 Gem 声明文件，使得该 Gem 能被 O3DE 的构建系统识别并顺利编译。
2.  **与设计对齐**：我构建的 Gem 结构必须能够承载 GameDirectorAgent 定义的核心 EBus 接口和 GameplayProgrammerAgent 将要编写的 C++ 组件。我的产出是后续所有代码集成的起点。
3.  **输出构建配置**：产出明确的构建配置文件和 Gem 注册文件，这是其他 Agent（特别是 EngineIntegrationAgent）知道如何将代码放入正确目录和构建目标中的基础。

### 2. 当前需求与已有系统的兼容性

- **判断：无冲突，全新项目。**
- **当前需求：** ProducerAgent 和 GameDirectorAgent 定义了 M1.0 项目骨架的需求：一个空的、可识别的 O3DE Gem。
- **兼容策略：** 我将创建一个标准的 O3DE Gem 目录结构，遵循 O3DE 的官方项目规范（`o3de manifest`, `Gem.json`, `CMakeLists.txt`）。这不会与任何已有系统冲突，因为尚无任何系统。我的输出将**定义初始的项目构建契约**。
- **命名约定 (依据上游)：**
    - **项目名称：** `XXProject` (根据 Project Persistent Memory)
    - **Gem 名称：** `XXProject.Gem` (用于包含所有游戏性代码的Gem)
    - **Gem UUID：** 我将生成一个固定的 UUID，这将作为此 Gem 的唯一标识符，并在所有后续构建配置中使用。 (后续由 TechnicalDirectorAgent 最终确认，我提供占位符)
    - **TypeIds / EBus 契约：** 我依赖 TechnicalDirectorAgent 产出 `xxproject_typeids.h` 和 `xxproject_bus.h`。我的 `CMakeLists.txt` 不会定义这些，但会确保这些头文件路径能被正确包含。

### 3. 我的交付清单

我将产出以下构建配置文件：

#### 交付物 1: XXProject Gem 构建声明 (`Gem.json`)
- **路径：** `Gems/XXProject/`
- **内容：**
    - `gem_name`: `XXProject`
    - `display_name`: `XXProject Gameplay Gem`
    - `uuid`: `{固定的UUID，例如: a1b2c3d4-e5f6-7890-abcd-ef1234567890}` (注意：这是示例，实际需要生成一个真实UUID)
    - `version`: `0.1.0`
    - `type`: `Asset` 或 `Code` (M1阶段为 `Code`，因为包含C++源代码)
    - `dependencies`: `[]` (M1阶段可能暂时无依赖，后续可能依赖 `LmbrCentral`, `Atom_RPI` 等)
    - `additional_info`: `{}`

#### 交付物 2: Gem 构建文件 (`CMakeLists.txt`)
- **路径：** `Gems/XXProject/`
- **内容：** 包含以下关键部分：
    - **Gem 声明**: `ly_add_target()`
        - `NAME`: `XXProject.Static` (静态库目标)
        - `TYPE`: `STATIC_LIBRARY`
        - `NAMESPACE`: `Gem`
        - `FILES_CMAKE`: `Files.cmake`
    - **构建目标**: 定义目标包含的源文件和头文件路径，以及链接的其他库。
    - **平台支持**: 设置为 `"Windows;Linux;Mac"` (根据项目需求调整，假设全平台)。
    - **包含路径**: 
        - `PUBLIC_INCLUDE_DIRECTORIES`: `Include` (让其他模块可以找到 XXProject 的公共头文件)
        - `PRIVATE_INCLUDE_DIRECTORIES`: `Source` (私有头文件)

#### 交付物 3: 代码文件清单 (`Files.cmake`)
- **路径：** `Gems/XXProject/`
- **内容：** 定义一个初始的空文件清单，用于声明 Gem 的源代码文件。GameplayProgrammerAgent 之后会在此文件中添加他们的组件文件。初始内容：
    ```cmake
    set(FILES_CMAKE_VERSION 1)

    set(FILES
        Source/XXProjectSystemComponent.cpp
        Source/XXProjectSystemComponent.h
    )
    ```
    我还会创建一个基础的 `XXProjectSystemComponent` 桩代码，以使构建系统能够成功编译。

#### 交付物 4: 构建配置报告 (`build_config_report.md`)
- **路径：** `maf/build/`
- **内容：** 
    - 报告 Gem 结构、UUID、构建目标名。
    - 列出构建此 Gem 所需的环境依赖（如 O3DE SDK 路径、编译器）。
    - 说明如何将此 Gem 注册到 O3DE 项目 (`o3de register -gp Gems/XXProject`)。
    - 说明 GameplayProgrammerAgent 如何将他们的 `.cpp` 文件添加到 `Files.cmake` 并为其组件注册 EBus 接口。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖的 Agent：**
    - **TechnicalDirectorAgent (高依赖):** 我必须等待它确认 Gem 的 `UUID`，并定义 `xxproject_typeids.h` 和 `xxproject_bus.h` 的具体内容。这些头文件是 Gem 编译通过的关键。虽然我可以在其产出之前生成骨架，但最终构建必须对齐。
    - **GameplayProgrammerAgent (中等依赖):** 我的 `Files.cmake` 需要列出其将要编写的 C++ 组件文件。我可以先提供一个空占位，他需要后续更新。
    - **EngineIntegrationAgent (低依赖，本轮)：** 他的 `o3de_codegen_spec` 将定义组件在 Editor 中的反射，这会影响我的构建配置，但 M1 阶段可以先不包含特殊代码生成文件。
- **依赖 O3DE/MCP 能力：**
    - **O3DE CLI 工具:** 需要 `o3de` 命令行工具来注册 Gem 到项目中（`o3de register ...`）。如果我不执行此注册，Editor 将无法识别该 Gem。
    - **CMake 构建系统:** 依赖 CMake 进行实际构建。我的 `CMakeLists.txt` 是 CMake 的输入。

### 5. 风险、验证方式、下一步执行建议

- **风险评估：**
    - **风险 1：UUD 冲突或格式错误。** 如果我的 `Gem.json` 中的 UUID 格式有误或与 O3DE 项目中的其他 Gem 冲突，项目将无法加载。
    - **缓解**：提供一个生成的 UUID 占位符，并敦促 TechnicalDirectorAgent 尽快确认一个有效 UUID。在 `build_config_report.md` 中明确说明如何生成新的 UUID。
    - **风险 2：构建依赖链缺失。** `CMakeLists.txt` 可能缺少对 O3DE 核心库（如 `AzCore`, `AzFramework`）的链接依赖，导致链接错误。
    - **缓解**：Gem 构建目标自动链接 O3DE 的核心运行时库。我需要在 `CMakeLists.txt` 中显式声明对 `AzCore` 的依赖（通常 O3DE 的默认 Gem 模板会自动处理，但我需要确认）。
- **验证方式：**
    1.  **代码审查：** 将 `Gem.json`, `CMakeLists.txt`, `Files.cmake` 的文本输出给 TechnicalDirectorAgent 审查，确保符合 O3DE 规范。
    2.  **构建测试（未来 MCP 操作）：** 我无法直接执行此操作。QAAgent 或 EditorToolsAgent 需要在系统环境配置好后，尝试运行 `o3de build` 来验证 Gem 是否能被正确编译。
- **下一步执行建议：**
    1.  **TechnicalDirectorAgent:** 请尽快确定 UUID 和核心 EBus 头文件 `xxproject_typeids.h` / `xxproject_bus.h` 的路径和初始内容。这将是我的关键依赖。
    2.  **GameplayProgrammerAgent:** 在编写代码时，请记住你的 `.cpp` 文件将被列出在 `Gems/XXProject/Files.cmake` 中。请确保文件名与该文件中的条目一致。
    3.  **EngineIntegrationAgent:** 请等待 TechnicalDirectorAgent 和 GameplayProgrammerAgent 的产出，然后生成 `o3de_codegen_spec`，并告诉我是否需要修改 `CMakeLists.txt` 来包含这些规范文件。

本轮执行完毕，等待核心依赖（TechnicalDirectorAgent 的 UUID 和头文件）的解决。
## 2026-04-29T12:20:53.164536+00:00 / Codegen / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

Applied: True

## O3DE Codegen Apply Report

- Plan: MAF agent O3DE codegen plan
- Applied: True

### Changed Files
- `Gem/Include/XXProject/PlayerInputRequestBus.h`
- `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp`
- `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h`
- `Gem/Include/XXProject/PlayerStateNotificationBus.h`
- `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp`
- `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h`
- `Gem/Include/XXProject/StatsRequestBus.h`
- `Gem/Include/XXProject/StatsNotificationBus.h`
- `Gem/Include/XXProject/StaminaRegenConfigBus.h`
- `Gem/Source/StatsBalance/StatsBalanceGlue.h`
- `Gem/Source/StatsBalance/StatsBalanceGlue.cpp`
- `Gem/Include/XXProject/LevelSpawnBus.h`
- `Gem/Include/XXProject/EncounterTriggerBus.h`
- `Gem/Include/XXProject/LevelConfigBus.h`
- `Gem/Source/LevelWorld/LevelConfigGlue.h`
- `Gem/Source/LevelWorld/LevelConfigGlue.cpp`
- `Gem/Source/CombatSkills/SkillComponent.h`
- `Gem/Source/CombatSkills/SkillComponent.cpp`
- `Gem/Source/CombatSkills/SkillActivatorComponent.h`
- `Gem/Source/CombatSkills/ComboManagerComponent.h`
- `Gem/Source/CombatSkills/ComboManagerComponent.cpp`
- `Gem/Include/XXProject/SkillRequestBus.h`
- `Gem/Include/XXProject/SkillNotificationBus.h`
- `Gem/Include/XXProject/StaminaBlockBus.h`
- `maf/design/game_director/core_loop_design_doc.md`
- `maf/design/game_director/combat_params_design.md`
- `maf/design/creative/creative_style_guide.md`
- `maf/design/creative/content_consistency_review.md`
- `maf/design/gameplay/player_state_machine_design.md`
- `maf/design/gameplay/input_mapping_design.md`
- `maf/design/system/stats_system_design.md`
- `maf/design/system/damage_flow_design.md`
- `maf/design/ux/hud_interaction_flow_design.md`
- `maf/design/ux/hud_data_contract_and_usability.md`
- `maf/design/qa/m1_qa_test_cases.md`
- `maf/design/balance/M1_BalanceTable.md`
- `maf/design/combat/M1_CombatSystemDesign.md`
- `maf/design/vfx/m1_vfx_event_list_design.md`
- `maf/design/audio/audio_event_table.md`
- `maf/design/audio/mixing_requirements.md`
- `maf/design/level/level_blockout_plan.md`
- `maf/design/ai_programmer/M1_StaticEnemyDesign.md`
- `maf/design/ai_programmer/AI_System_Contract.md`
- `maf/design/character_art/m1_character_visual_specs.md`
- `maf/design/environment_art/M1_Level_Blockout_Plan.md`
- `maf/design/lighting/m1_lighting_postfx_design.md`
- `maf/design/lighting/m2_m3_lighting_upgrade_path.md`
- `maf/design/ui/ui_visual_asset_plan.md`
- `maf/design/narrative/core_narrative_design.md`
- `maf/design/narrative/narrative_ebus_contract.md`
- `maf/build/CMakeLists.txt`
- `maf/build/Platform/Windows/CMakeLists.txt`
- `maf/design/performance/M1_PerformanceBudget.md`
- `maf/design/performance/M1_PerformanceMonitoringContract.md`
- `maf/qa/m1_qa_test_cases.md`
- `maf/design/telemetry/M1_telemetry_spec.md`
- `Assets/Scripts/LevelFlowEvents.scriptevents`
- `Assets/Scripts/encounter_manager.lua`
- `Assets/Scripts/Combat/AttackHitEvent.scriptevents`
- `Assets/Scripts/Combat/StaminaDepletedEvent.scriptevents`
- `Assets/Scripts/Combat/EnemyDefeatedEvent.scriptevents`
- `Gem/PythonTests/test_M1_Attack_Hit.py`
- `Gem/PythonTests/test_M1_EditorReady.py`
- `Gem/Include/XXProject/XXProjectTypeIds.h`
- `Gem/xxproject_files.cmake`
- `Gem/Source/XXProjectModule.cpp`

### Skipped Files
- `Gem/Source/StatsBalance/StatsComponent.h`
- `Gem/Source/StatsBalance/StatsComponent.cpp`
- `Gem/Source/CombatSkills/SkillActivatorComponent.cpp`
- `Source/StatsBalance/StatsComponent.h (file not applied)`
- `Source/StatsBalance/StatsComponent.cpp (file not applied)`
- `Source/CombatSkills/SkillActivatorComponent.cpp (file not applied)`
- `#include "StatsBalance/StatsComponent.h" (target file not applied)`

### Auto Include Rewrites
- `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp`
  - `+ #include <AzCore/Math/Vector2.h>`
  - `+ #include <AzCore/RTTI/BehaviorContext.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
- `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h`
  - `+ #include <AzCore/Math/Vector2.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
- `Gem/Include/XXProject/PlayerStateNotificationBus.h`
  - `+ #include <AzCore/std/string/string.h>`
- `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp`
  - `+ #include <AzCore/Component/EntityId.h>`
  - `+ #include <AzCore/RTTI/BehaviorContext.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
  - `+ #include <AzCore/std/string/string.h>`
- `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
  - `+ #include <AzCore/std/string/string.h>`
- `Gem/Source/StatsBalance/StatsComponent.h`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
- `Gem/Source/StatsBalance/StatsComponent.cpp`
  - `+ #include <AzCore/Component/Component.h>`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Component/TickBus.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
- `Gem/Source/StatsBalance/StatsBalanceGlue.cpp`
  - `+ #include <AzCore/Memory/SystemAllocator.h>`
- `Gem/Include/XXProject/LevelSpawnBus.h`
  - `+ #include <AzCore/std/containers/vector.h>`
- `Gem/Source/CombatSkills/SkillComponent.h`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
- `Gem/Source/CombatSkills/SkillComponent.cpp`
  - `+ #include <AzCore/Component/Component.h>`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Component/TickBus.h>`
  - `+ #include <AzCore/Math/Vector3.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
  - `+ #include <AzCore/std/string/string.h>`
- `Gem/Source/CombatSkills/SkillActivatorComponent.h`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
  - `+ #include <AzCore/std/containers/vector.h>`
  - `+ #include <AzCore/std/string/string.h>`
  - `+ #include <AzFramework/Input/Channels/InputChannel.h>`
- `Gem/Source/CombatSkills/SkillActivatorComponent.cpp`
  - `+ #include <AzCore/Component/Component.h>`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Component/EntityId.h>`
  - `+ #include <AzCore/RTTI/BehaviorContext.h>`
  - `+ #include <AzCore/std/string/string.h>`
  - `+ #include <AzFramework/Input/Events/InputChannelEventListener.h>`
- `Gem/Source/CombatSkills/ComboManagerComponent.h`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
- `Gem/Source/CombatSkills/ComboManagerComponent.cpp`
  - `+ #include <AzCore/Component/Component.h>`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Component/TickBus.h>`
  - `+ #include <AzCore/RTTI/BehaviorContext.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
  - `+ #include <AzCore/std/string/string.h>`

### Validation
- EngineIntegrationAgent: Publish PlayerInputRequestBus and PlayerStateNotificationBus EBus contracts for core_loop module, including glue code for registration.
- EngineIntegrationAgent: core_loop module EBus contracts released: PlayerInputRequestBus for input events, PlayerStateNotificationBus for state change notifications.
- EngineIntegrationAgent: PlayerInputRequestBus uses Single address policy with Single handler to centralize input routing to the player state machine.
- EngineIntegrationAgent: PlayerStateNotificationBus uses ById address policy with Multiple handlers, allowing each player entity to have its own notification bus and multiple subscribers (Combat, Stats, Camera, etc.).
- EngineIntegrationAgent: Glue classes provide default stub implementations and reflection; they are not the final component but serve as a start point for GameplayProgrammerAgent.
- EngineIntegrationAgent: EBus signatures match GameDirectorAgent's combat design (OnAttackHit with EntityId, OnStaminaDepleted with action name string).
- EngineIntegrationAgent: All files placed under Gem/Include/XXProject/ (public) and Gem/Source/CoreLoop/ (module folder PascalCase). Include paths follow O3DE rules: public headers use angle-bracket with <XXProject/...>, local headers use quoted basename.
- GameplayProgrammerAgent: 实现 StatsComponent，管理角色生命值和体力值，包含自动恢复逻辑。
- GameplayProgrammerAgent: StatsComponent 实现了 GameDirectorAgent 定义的核心属性（HP, Stamina）和体力恢复逻辑（15/s, 0.5s延迟）。
- GameplayProgrammerAgent: ApplyDamage 和 ConsumeStamina 触发对应的 StatsNotificationBus 事件，供其他模块（如战斗、UI）监听。
- GameplayProgrammerAgent: StatsComponent 依赖 `XXProject/StatsBus.h`，该文件由 EngineIntegrationAgent 在本轮同步创建。
- GameplayProgrammerAgent: Stamina 恢复在 TickBus 中实现，每次动作后重置延迟计时器。
- GameplayProgrammerAgent: 组件属性（MaxHealth, MaxStamina, RegenRate, RegenDelay）已通过 Editor 反射暴露，可在 Inspector 中调整。
- GameplayProgrammerAgent: 攻击力、防御力等属性未包含在 M1 中，将在后续 CombatComponent 或扩展中实现。
- EngineIntegrationAgent: 发布 StatsBalance 模块的 3 个 EBus 契约（StatsRequest、StatsNotification、StaminaRegenConfig）及 glue 实现
- EngineIntegrationAgent: EBus 设计严格遵循 GameDirectorAgent 的设计文档数值：HP=100, Stamina=100, AttackPower=10, regen=15/s, cost for attack=20, cost for dodge=15.
- EngineIntegrationAgent: StatsRequestBus 使用 ById 寻址模式，允许每个实体独立查询/修改属性。
- EngineIntegrationAgent: StatsNotificationBus 使用 Multiple 处理器模式，允许 UI、Combat 等多个系统监听同一个实体的属性变化。
- EngineIntegrationAgent: StaminaRegenConfigBus 提供 regen rate, delay, 以及 pause 控制，满足‘体力恢复过程中如果执行动作，恢复立即停止’的需求。
- EngineIntegrationAgent: StatsBalanceGlue 是一个轻量级 glue 文件，负责将 EBus 系统与 Component 系统连接，但不包含 Component 实现本身。
- EngineIntegrationAgent: 所有 EBus 文件名遵循 XXProjectBus.h 风格，使用 <XXProject/...> 角括号包含路径。
- EngineIntegrationAgent: module_includes 路径使用推荐的 PascalCase 文件夹名（StatsBalance），与现有 Gem 结构一致。
- EngineIntegrationAgent: StatsRequestBus 的 IsDead() 方法返回 health <= 0，这是被 GameDirectorAgent 指定的死亡条件。
- EngineIntegrationAgent: StatsRequestBus 的 ResetStats() 方法用于敌人重生或玩家重新开始的场景。
- EngineIntegrationAgent: Companion-header 规则已满足：StatsBalanceGlue.cpp 的 companion 头文件 StatsBalanceGlue.h 已包含在 files 列表中。
- EngineIntegrationAgent: EBus contracts for level_world module: spawn points, encounter triggers, world config.
- EngineIntegrationAgent: No new AZ::Component defined; glue is a standalone Handler, not a component, so no TypeId or descriptor needed.
- EngineIntegrationAgent: LevelConfigGlue is a minimal singleton glue; a full system component for level_world will be created in a later phase.
- EngineIntegrationAgent: EncounterTriggerBus uses entity ID addressing (trigger volume entity) for direct listener wiring.
- EngineIntegrationAgent: LevelSpawnBus uses entity ID addressing (level area entity) for spatial queries.
- EngineIntegrationAgent: LevelConfigBus uses single-policy addressing for global constants; no per-level variation needed in M1.
- EngineIntegrationAgent: Header include path matches existing XXProjectBus.h style: angle-bracket include <XXProject/FooBus.h> from any location.
- GameplayProgrammerAgent: 实现 combat_skills 模块的核心 C++ 组件：SkillComponent, SkillActivatorComponent, ComboManagerComponent
- GameplayProgrammerAgent: Implements the core combat_skills module: SkillComponent manages skill definitions and cooldowns, SkillActivatorComponent maps input to skills, ComboManagerComponent tracks combo chains.
- GameplayProgrammerAgent: Assumes StatsComponent (from stats_balance module) provides stamina via SoulsPlayerDataBus. Input mapping uses mouse left/right buttons for light/heavy attack respectively.
- GameplayProgrammerAgent: SkillComponent.Init() registers two default skills (LightAttack, HeavyAttack) with prototype values from combat design doc. These can be overridden from Editor via the reflected SkillDefinition struct.
- GameplayProgrammerAgent: SkillActivatorComponent uses skeleton EBus call placeholders (TODO) because the actual SkillComponentRequestBus hasn't been defined by EngineIntegrationAgent yet. The input handling and routing logic is complete.
- GameplayProgrammerAgent: ComboManagerComponent has a 1.5s default combo window (exposed to Editor). Resets combo when window expires or when an explicit ResetCombo() is called.
- GameplayProgrammerAgent: All three components require SkillService. SkillActivatorComponent and ComboManagerComponent also require SkillService as a mandatory dependency, ensuring they are placed on the same entity as SkillComponent.
- EngineIntegrationAgent: 为 combat_skills 模块发布技能管理、冷却和体力阻断相关的 EBus 接口契约。定义了 SkillRequestBus（技能释放请求/取消）、SkillNotificationBus（技能状态广播）、StaminaBlockBus（体力消耗约束与阻断逻辑）。
- EngineIntegrationAgent: 三个 EBus header 都放在 Gem/Include/XXProject/ 下，与已有的 XXProjectBus.h 同级。
- EngineIntegrationAgent: SkillRequestBus 使用 Single 地址策略——技能系统组件作为单例 handler（M1 原型阶段合理假设）。
- EngineIntegrationAgent: SkillNotificationBus 使用 ById 寻址+Multiple handler，以便多个监听者（如动画、反馈）订阅同一个实体的技能事件。
- EngineIntegrationAgent: StaminaBlockBus 是体力消耗的委托接口，与 StatsBalance 模块的 StatsComponent 配合使用。StaminaNotificationBus 作为广播单独列出。
- EngineIntegrationAgent: 所有 EBus 方法签名完整，无占位符，无未来/外部接口依赖。
- EngineIntegrationAgent: 体力恢复阻断逻辑通过 SetStaminaRegenPaused 方法暴露，GameplayProgrammerAgent 可以在攻击/闪避开始时调用暂停，0.5s 后调用恢复。
- GameDirectorAgent: 定义 M1 核心循环的玩家体验目标和战斗逻辑设计。包含核心体验柱、验收标准、战斗参数和攻击碰撞盒具体尺寸假设。
- GameDirectorAgent: These two docs define the Game Director's intent for M1. All subsequent design and code agents must treat these as the authoritative source for player experience goals, combat flow, and core numeric tuning values.
- GameDirectorAgent: The blocking assumptions regarding hit detection (box size 2x1x1) and attribute list (only HP, Stamina, Attack) are now resolved and must be adopted by TechnicalDirector and Programmers without change for this milestone.
- CreativeDirectorAgent: 为项目定义极简抽象风格的视觉指南和叙事基调，确保所有M1产出物的内容一致性。
- CreativeDirectorAgent: These two docs define the creative north star for M1. All subsequent art, design, and code work must align with the 'Abstract Geometric' style and 'Functional Color' feedback model.
- CreativeDirectorAgent: The blocking assumption regarding the 'Semi-Transparent Attack Hitbox' must be technically verified by TechnicalDirectorAgent before GameplayProgrammerAgent implements it.
- CreativeDirectorAgent: The `content_consistency_review.md` is an active contract; violations will block other agent outputs.
- TechnicalDirectorAgent: Defines the unique TypeIds and Uuids for all custom components and RTTI types used in the XXProject M1 milestone.
- TechnicalDirectorAgent: TypeId header created. This is a foundational file that must be included and correctly referenced by all component registrations.
- TechnicalDirectorAgent: design doc path `maf/technical_director/xxproject_typeids.h` must end with one of: .json, .markdown, .md, .txt, .yaml, .yml. Use codegen_spec for source code (.h/.cpp), editor_action_spec for Editor scene operations, and design_doc_spec for these text/config artifacts only.
- TechnicalDirectorAgent: Defines the bus interfaces used for communication between the player state, stats, and combat components during M1.
- TechnicalDirectorAgent: The EBus interfaces are now defined. They formalize the communication between the Stats, PlayerState, and Combat systems. This is the 'contract' that must be respected by all programming agents.
- TechnicalDirectorAgent: design doc path `maf/technical_director/xxproject_bus.h` must end with one of: .json, .markdown, .md, .txt, .yaml, .yml. Use codegen_spec for source code (.h/.cpp), editor_action_spec for Editor scene operations, and design_doc_spec for these text/config artifacts only.
- GameplayDesignerAgent: 定义 M1 玩家状态机 (Idle, Move, Attack, Dodge, Hit, Death) 的切换逻辑、阻塞条件和输入映射方案。
- GameplayDesignerAgent: These two docs define the Gameplay Designer's intent for M1. GameplayProgrammerAgent must treat these as the authoritative source for state machine logic and input handling.
- GameplayDesignerAgent: The state machine design explicitly resolves the 'stamina-depleted-can't-act' blocking condition and the 'attack cannot be dodged' design decision.
- SystemDesignerAgent: 设计 M1 核心属性系统和伤害/体力恢复流程。定义 StatsComponent 的数据结构、EBus 接口和 StaminaRegenerationSystemComponent 的恢复逻辑。
- SystemDesignerAgent: These two design docs define the data model, EBus contract, and runtime flow for the M1 stats & combat systems. They are authoritative for TechnicalDirector, GameplayProgrammer, and CombatDesigner agents.
- SystemDesignerAgent: The TryConsumeStamina() atomicity must be guaranteed by using AZStd::atomic<float> or by performing the deduction only in the component's OnTick, to avoid double deductions from simultaneous input events.
- SystemDesignerAgent: All file paths start with maf/ as required by the MAF artifact boundary policy.
- UXDesignerAgent: 定义M1阶段玩家HUD反馈的交互逻辑（基于控制台输出）和未来UI的EBus数据契约。设计HP和Stamina变化的监听事件，规定控制台输出格式和实体颜色闪烁规则。
- UXDesignerAgent: The UXDesignerAgent's output provides the bridge between pure gameplay logic and player-facing feedback. The console logging implementation fulfills M1 requirements, while the Ebus event contract ensures M3 UI implementation is backward-compatible.
- UXDesignerAgent: If the TechnicalDirectorAgent fails to include the Ebus events listed here, the entire M1 feedback loop (and future UI) will break. This is a critical dependency.
- QAAgent: 为 M1 里程碑（核心循环与战斗）定义可执行的测试用例清单。
- QAAgent: 这份文档为 QAAgent 的交付物，用于指导后续的测试执行。
- QAAgent: 所有测试用例都将反映在 QAAgent 的未来 Python 测试脚本中。
- BalanceAgent: M1阶段数值平衡表：定义玩家/敌人属性初始值、动作消耗、伤害公式、体力恢复曲线，以及数值增长预留插槽。
- BalanceAgent: This balance table is the single source of truth for M1 numeric tuning. Any code or design agent that deviates from these values must be flagged by the workflow orchestrator as a data inconsistency.
- BalanceAgent: The reserved slots ensure that M2's weapons/skills modules can extend the system without modifying existing balance values, maintaining backward compatibility.
- CombatDesignerAgent: M1阶段战斗系统详细设计，包含攻击判定规约、时间轴、受击反馈、体力恢复机制及所有数值参数，直接指导GameplayProgrammerAgent编写CombatComponent和StatsComponent。
- CombatDesignerAgent: 本文档是 GameDirectorAgent 设计意图的直接细化。它解决了程序员需要知道但 GameDirector 未明确的精确参数（如碰撞体大小、时间轴）。
- CombatDesignerAgent: QAAgent 应基于此文档的 Timing Values 和 Hit Reaction 编写具体的测试用例。例如，验证攻击前摇是否为0.3秒，硬直是否为0.2秒。
- VFXAgent: 定义 M1 阶段最小可行的 VFX 事件列表和实现方案。所有特效使用引擎默认资产和 C++ 代码实现，为 M2 的粒子系统升级提供接口。
- VFXAgent: This design is the bridge between game logic and player perception. It is intentionally low-fi to match the prototype constraints.
- VFXAgent: The 'Enemy Death Shatter' effect requires a manual Editor Slice creation task, which is the highest-risk item in this doc.
- AudioAgent: 定义 M1 原型的音频事件表、混音需求和 EBus 事件依赖。所有听觉反馈在本阶段通过控制台日志实现，为 M2 的真实音频资源替代做好准备。
- AudioAgent: These documents define the minimal viable audio feedback system for M1. They rely on upstream EBus events (`OnDamageDealt`, `OnStaminaDepleted`, etc.) being defined and implemented by TechnicalDirectorAgent and GameplayProgrammerAgent.
- AudioAgent: The console log approach ensures QA can verify audio feedback without any external audio files or runtime dependencies.
- AudioAgent: M2 will provide real SFX assets and replace the `AudioControllerComponent`'s log with actual audio playback.
- LevelDesignerAgent: 为 M1 原型定义灰盒测试关卡 'Prototype_Level' 的布局计划。包括竞技场地面、墙壁、玩家出生点和敌人放置坐标。
- LevelDesignerAgent: 这是 M1 阶段唯一的关卡设计交付物。它定义了最小可行的物理空间。后续 Agent (EditorToolsAgent) 将据此构建地图。
- LevelDesignerAgent: 此设计完全依赖于 GameDirectorAgent 的假设（攻击碰撞盒尺寸、敌人距离）。如果这些假设在后续开发中改变，我的布局计划需要相应更新。
- LevelDesignerAgent: 没有需要直接向我提出的阻塞性问题。我的假设（平坦竞技场）已被 GameDirectorAgent 的玩法逻辑所证实。
- AIProgrammerAgent: 为 M1 定义静态立方体敌人的行为和组件设计，并为 M3 的 AI 系统打下可扩展的 EBus 和组件接口契约基础。
- AIProgrammerAgent: AIProgrammerAgent's design is forward-looking but its M1 deliverable (`M1StaticEnemyComponent`) is a simple, safe implementation that works without any M3 AI system. The `AI_System_Contract.md` is a planning document that must be ratified by TechnicalDirectorAgent.
- AIProgrammerAgent: The polling fallback for damage detection ensures no dependency on a missing EBus, making the M1 implementation robust.
- AIProgrammerAgent: All paths start with `maf/` and are not in project root.
- CharacterArtAgent: 为M1核心循环定义字符美术视觉规范和动画替代方案，基于引擎默认立方体实现Souls-like核心战斗反馈。
- CharacterArtAgent: This spec defines the M1 visual feedback contract. All visual feedback for core combat (Hit, Death, Attack, Dodge) is now specified. The use of child entity for attack hitbox ensures correct orientation. The naming convention is established for all subsequent code agents.
- CharacterArtAgent: No blocking questions remain for CharacterArtAgent. I assume the EBus events for health and damage will be defined by TechnicalDirectorAgent.
- EnvironmentArtAgent: M1 原型灰盒场景的设计计划。定义地面、围墙、战斗区域和障碍物的布局与尺寸。
- EnvironmentArtAgent: 最终产出物是 'editor_action_spec'，它指示 EditorToolsAgent 如何具体实施此设计计划。
- EnvironmentArtAgent: 此设计文档的路径 'maf/design/environment_art/M1_Level_Blockout_Plan.md' 符合 MAF 文档边界。
- EnvironmentArtAgent: 我已确定此工作流无阻塞性问题，所有假设基于 GameDirectorAgent 的保守决策。
- LightingAgent: 为 M1 立方体原型定义基础光照、曝光和后期处理参数，确保清晰度和 Souls-like 氛围。
- LightingAgent: M1 阶段，光照和 PostFX 的配置完全由 Editor 手动完成（通过 Editor 属性面板）。MCP 计划仅为 `dry-run`，不触发实际文件修改。
- LightingAgent: 本设计中，`LightingAgent` 没有涉及任何 C++代码或 EBus 事件，因此与项目原有的代码层无冲突。
- UIArtAgent: 定义了 M3 项目中 HUD 和菜单的 UI 视觉资产规划，包括核心 HUD 布局、图标清单和整体视觉风格指南。为 M1 阶段的其他设计（属性、战斗）提供了 UI 数据消费端的要求。
- UIArtAgent: 这份文档定义了 UI 视觉资产的整体方向，并为 M1 的其他系统设计提供了明确的 UI 数据接口要求。它是连接前端（UI）和后端（Gameplay/Stats）的关键桥梁。
- NarrativeDesignerAgent: 定义《XXProject》M1 阶段的叙事基调、核心冲突和世界观设定。为未来的任务/对话系统预留 EBus 接口和叙事事件总线。
- NarrativeDesignerAgent: 这两个文档共同定义了项目的叙事基础。它们是设计文档，非代码。
- NarrativeDesignerAgent: core_narrative_design.md 为整个项目的后续迭代提供了一致的世界观和叙事美学。
- NarrativeDesignerAgent: narrative_ebus_contract.md 通过预留接口，避免了未来在 M4 阶段进行破坏性重构，确保系统间依赖关系的松耦合。
- NarrativeDesignerAgent: 目前无待决问题，等待 TechnicalDirectorAgent 和 SystemDesignerAgent 的产出。
- DevOpsAgent: XXProject Gem 项目骨架构建配置和构建脚本。包含 CMakeLists.txt，平台配置文件，以及自动化构建脚本，确保项目可被 O3DE 编辑器和 QAAgent 正确编译。
- DevOpsAgent: TechnicalDirectorAgent 必须确认 TypeIds 和 EBus 头文件的存放路径，我会在必要时调整 CMakeLists.txt 的 TARGETS 或 INCLUDES 区域。
- DevOpsAgent: 当前 CMakeLists.txt 以最简依赖为主。如果后续发现需要其他 Gem（如 `AzGameFramework` 用于游戏状态），我会在 M2 构建迭代中更新。
- DevOpsAgent: build_xxproject.py 脚本假设构建环境已安装 CMake 和 Visual Studio 2022。QAAgent 在运行前需确保环境变量正确。
- DevOpsAgent: 此构建配置旨在通过 CMake 配置阶段（无语法错误）。实际编译需要 GameplayProgrammerAgent 的新代码。
- DevOpsAgent: design doc path `maf/scripts/build_xxproject.py` must end with one of: .json, .markdown, .md, .txt, .yaml, .yml. Use codegen_spec for source code (.h/.cpp), editor_action_spec for Editor scene operations, and design_doc_spec for these text/config artifacts only.
- PerformanceAgent: 定义 M1 原型的性能基线、CPU/GPU/内存/I/O 预算以及性能监控契约。确保当前代码路径的延迟和内存消耗在可接受范围内，并为后续迭代建立约束条件。
- PerformanceAgent: GameplayProgrammerAgent must embed AZ_PROFILE macros in StatsComponent and PlayerStateComponent.
QAAgent must create T_PERF_001 as a locked test case.
TechnicalDirectorAgent must enforce the direct-member-access rule for StatsComponent in code review.
PerformanceAgent will review Profiler snapshots after M1.2 is merged to verify budget adherence.
- AutomationTestAgent: 为 M1 里程碑定义自动化测试用例：编辑器加载、主角移动、攻击命中、体力消耗和回退、体力不足处理、击败敌人。
- TelemetryAgent: 定义 XXProject M1 里程碑的遥测基础设施、性能基准、事件日志格式和异常检测规则。所有代码 Agent 必须遵守此规范以确保系统可观测。
- TelemetryAgent: TechnicalDirectorAgent 必须将本文档中的 EBus 事件列表集成到 xxproject_bus.h 中，否则 GameplayProgrammerAgent 无法触发信号，TelemetryAgent 将无法工作。
- TelemetryAgent: GameplayProgrammerAgent 必须遵守日志格式规范，在战斗中触发 EBus 事件后打印日志。这是 QAAgent 验证 M1.2 可观测性的前置条件。
- TelemetryAgent: 这些信号和日志是 TelemetryAgent 在后续工作流中进行回归检测和异常告警的唯一输入源。缺失将导致遥测系统不可用。
- EditorToolsAgent: 定义关卡流程相关的 ScriptEvents 契约。用于 Lua 脚本与 Gameplay C++ 组件通信。
- EditorToolsAgent: This ScriptEvents asset MUST be loaded before any Lua script that references it.
- EditorToolsAgent: OnLevelStart should be broadcast by the Level/World initialization system (e.g., a game state component).
- EditorToolsAgent: OnEnemyDefeated should be broadcast by the CombatComponent when it resolves a kill.
- EditorToolsAgent: OnPlayerDied is declared but not wired in M1.
- EditorToolsAgent: M1 遭遇管理器 Lua 脚本。监听关卡启动事件，查询敌人实体，监听击败事件并做出响应。
- EditorToolsAgent: This script depends on the existence of script events asset 'LevelFlowEvents.scriptevents'.
- EditorToolsAgent: The OnEnemyDefeated event is expected to be broadcast by the CombatComponent registered on the enemy entity.
- EditorToolsAgent: EntityManagerRequestBus.Broadcast.FindEntityByName requires the entity to be tagged with a component that exposes this function.
- EditorToolsAgent: This script is self-contained and does not require ScriptCanvas.
- ScriptingAgent: 为 combat_skills 模块创建 3 个 ScriptEvents 资产文件，定义 Lua 跨脚本事件契约。
- QAAgent: 自动化验证攻击命中后，玩家体力消耗和敌人生命值减少。
- AutomationTestAgent: 基础编辑器测试框架脚本，验证 XXProject Gem 能加载且核心组件可创建。作为 M1 所有后续自动化测试的起点。
- auto-rewrote 3 include line(s) in Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp: + #include <AzCore/Math/Vector2.h>; + #include <AzCore/RTTI/BehaviorContext.h>; + #include <AzCore/Serialization/SerializeContext.h>
- auto-rewrote 2 include line(s) in Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h: + #include <AzCore/Math/Vector2.h>; + #include <AzCore/Serialization/SerializeContext.h>
- auto-rewrote 1 include line(s) in Gem/Include/XXProject/PlayerStateNotificationBus.h: + #include <AzCore/std/string/string.h>
- auto-rewrote 4 include line(s) in Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp: + #include <AzCore/Component/EntityId.h>; + #include <AzCore/RTTI/BehaviorContext.h>; + #include <AzCore/Serialization/SerializeContext.h>; + #include <AzCore/std/string/string.h>
- auto-rewrote 2 include line(s) in Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h: + #include <AzCore/Serialization/SerializeContext.h>; + #include <AzCore/std/string/string.h>
- auto-rewrote 3 include line(s) in Gem/Source/StatsBalance/StatsComponent.h: + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Script/ScriptTimePoint.h>; + #include <AzCore/Serialization/SerializeContext.h>
- auto-rewrote 4 include line(s) in Gem/Source/StatsBalance/StatsComponent.cpp: + #include <AzCore/Component/Component.h>; + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Component/TickBus.h>; + #include <AzCore/Script/ScriptTimePoint.h>
- auto-rewrote 1 include line(s) in Gem/Source/StatsBalance/StatsBalanceGlue.cpp: + #include <AzCore/Memory/SystemAllocator.h>
- auto-rewrote 1 include line(s) in Gem/Include/XXProject/LevelSpawnBus.h: + #include <AzCore/std/containers/vector.h>
- auto-rewrote 3 include line(s) in Gem/Source/CombatSkills/SkillComponent.h: + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Script/ScriptTimePoint.h>; + #include <AzCore/Serialization/SerializeContext.h>
- auto-rewrote 6 include line(s) in Gem/Source/CombatSkills/SkillComponent.cpp: + #include <AzCore/Component/Component.h>; + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Component/TickBus.h>; + #include <AzCore/Math/Vector3.h>; + #include <AzCore/Script/ScriptTimePoint.h>; + #include <AzCore/std/string/string.h>
- auto-rewrote 5 include line(s) in Gem/Source/CombatSkills/SkillActivatorComponent.h: + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Serialization/SerializeContext.h>; + #include <AzCore/std/containers/vector.h>; + #include <AzCore/std/string/string.h>; + #include <AzFramework/Input/Channels/InputChannel.h>
- auto-rewrote 6 include line(s) in Gem/Source/CombatSkills/SkillActivatorComponent.cpp: + #include <AzCore/Component/Component.h>; + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Component/EntityId.h>; + #include <AzCore/RTTI/BehaviorContext.h>; + #include <AzCore/std/string/string.h>; + #include <AzFramework/Input/Events/InputChannelEventListener.h>
- auto-rewrote 3 include line(s) in Gem/Source/CombatSkills/ComboManagerComponent.h: + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Script/ScriptTimePoint.h>; + #include <AzCore/Serialization/SerializeContext.h>
- auto-rewrote 6 include line(s) in Gem/Source/CombatSkills/ComboManagerComponent.cpp: + #include <AzCore/Component/Component.h>; + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Component/TickBus.h>; + #include <AzCore/RTTI/BehaviorContext.h>; + #include <AzCore/Script/ScriptTimePoint.h>; + #include <AzCore/std/string/string.h>
- ERROR: Gem/Source/StatsBalance/StatsComponent.h: include `XXProject/StatsBus.h` references an XXProject public header that this run does not generate and that does not already exist on disk. Either let EngineIntegrationAgent emit the matching EBus header in the same round (preferred), or defer this file to a later run after the dependency lands.
- ERROR: Gem/Source/StatsBalance/StatsComponent.cpp: include `XXProject/StatsBus.h` references an XXProject public header that this run does not generate and that does not already exist on disk. Either let EngineIntegrationAgent emit the matching EBus header in the same round (preferred), or defer this file to a later run after the dependency lands.
- ERROR: Gem/Source/CombatSkills/SkillActivatorComponent.cpp: include `XXProject/SoulsPlayerDataBus.h` references an XXProject public header that this run does not generate and that does not already exist on disk. Either let EngineIntegrationAgent emit the matching EBus header in the same round (preferred), or defer this file to a later run after the dependency lands.
- Verified generated file path: `Gem/Include/XXProject/PlayerInputRequestBus.h`.
- Verified generated file path: `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp`.
- Verified generated file path: `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h`.
- Verified generated file path: `Gem/Include/XXProject/PlayerStateNotificationBus.h`.
- Verified generated file path: `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp`.
- Verified generated file path: `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h`.
- Verified generated file path: `Gem/Include/XXProject/StatsRequestBus.h`.
- Verified generated file path: `Gem/Include/XXProject/StatsNotificationBus.h`.
- Verified generated file path: `Gem/Include/XXProject/StaminaRegenConfigBus.h`.
- Verified generated file path: `Gem/Source/StatsBalance/StatsBalanceGlue.h`.
- Verified generated file path: `Gem/Source/StatsBalance/StatsBalanceGlue.cpp`.
- Verified generated file path: `Gem/Include/XXProject/LevelSpawnBus.h`.
- Verified generated file path: `Gem/Include/XXProject/EncounterTriggerBus.h`.
- Verified generated file path: `Gem/Include/XXProject/LevelConfigBus.h`.
- Verified generated file path: `Gem/Source/LevelWorld/LevelConfigGlue.h`.
- Verified generated file path: `Gem/Source/LevelWorld/LevelConfigGlue.cpp`.
- Verified generated file path: `Gem/Source/CombatSkills/SkillComponent.h`.
- Verified generated file path: `Gem/Source/CombatSkills/SkillComponent.cpp`.
- Verified generated file path: `Gem/Source/CombatSkills/SkillActivatorComponent.h`.
- Verified generated file path: `Gem/Source/CombatSkills/ComboManagerComponent.h`.
- Verified generated file path: `Gem/Source/CombatSkills/ComboManagerComponent.cpp`.
- Verified generated file path: `Gem/Include/XXProject/SkillRequestBus.h`.
- Verified generated file path: `Gem/Include/XXProject/SkillNotificationBus.h`.
- Verified generated file path: `Gem/Include/XXProject/StaminaBlockBus.h`.
- CMake entry `Source/StatsBalance/StatsComponent.h` was requested but is not visible in xxproject_files.cmake.
- CMake entry `Source/StatsBalance/StatsComponent.cpp` was requested but is not visible in xxproject_files.cmake.
- CMake entry `Source/CombatSkills/SkillActivatorComponent.cpp` was requested but is not visible in xxproject_files.cmake.
## 2026-04-29T12:25:05.850124+00:00 / Game Feature Package / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

## Game Feature Package

- Title: MAF Game Feature Package
- Task: 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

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
     - `inventory_items [M3]: Inventory and Item System`
     - `weapons [M2]: Weapon System`
     - `avatar_character [M2]: Avatar and Character System`
     - `narrative_dialogue [M4]: Narrative and Dialogue System`
     - `ui_hud [M3]: UI, HUD, and Menus`
     - `feedback_audio_vfx [M2]: Feedback, Audio, and VFX`
     - `quest_progress [M4]: Quest and Progress System`
     - `save_persistence [M4]: Save, Progression Persistence, and Runtime Data`
   - next gate: Every selected module should be mapped to design agents and code-output agents.
3. **C++ Gameplay Slice**
   - status: `applied`
   - owner: `GameplayProgrammerAgent / EngineIntegrationAgent`
   - summary: Workflow found an explicit o3de_codegen_spec and prepared project Gem code changes.
   - outputs:
     - `Gem/Include/XXProject/PlayerInputRequestBus.h`
     - `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp`
     - `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h`
     - `Gem/Include/XXProject/PlayerStateNotificationBus.h`
     - `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp`
     - `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h`
     - `Gem/Source/StatsBalance/StatsComponent.h`
     - `Gem/Source/StatsBalance/StatsComponent.cpp`
     - `Gem/Include/XXProject/StatsRequestBus.h`
     - `Gem/Include/XXProject/StatsNotificationBus.h`
     - `Gem/Include/XXProject/StaminaRegenConfigBus.h`
     - `Gem/Source/StatsBalance/StatsBalanceGlue.h`
     - `Gem/Source/StatsBalance/StatsBalanceGlue.cpp`
     - `Gem/Include/XXProject/LevelSpawnBus.h`
     - `Gem/Include/XXProject/EncounterTriggerBus.h`
     - `Gem/Include/XXProject/LevelConfigBus.h`
     - `Gem/Source/LevelWorld/LevelConfigGlue.h`
     - `Gem/Source/LevelWorld/LevelConfigGlue.cpp`
     - `Gem/Source/CombatSkills/SkillComponent.h`
     - `Gem/Source/CombatSkills/SkillComponent.cpp`
     - ... 11 more
   - next gate: Run build validation.
4. **CMake and Module Registration**
   - status: `applied`
   - owner: `EngineIntegrationAgent / BuildMasterAgent`
   - summary: Codegen plan includes TypeIds, xxproject_files.cmake entries, and XXProjectModule.cpp descriptors.
   - outputs:
     - `Include/XXProject/PlayerInputRequestBus.h`
     - `Include/XXProject/PlayerStateNotificationBus.h`
     - `Source/CoreLoop/PlayerInputRequestBusGlue.h`
     - `Source/CoreLoop/PlayerInputRequestBusGlue.cpp`
     - `Source/CoreLoop/PlayerStateNotificationBusGlue.h`
     - `Source/CoreLoop/PlayerStateNotificationBusGlue.cpp`
     - `Source/StatsBalance/StatsComponent.h`
     - `Source/StatsBalance/StatsComponent.cpp`
     - `Include/XXProject/StatsRequestBus.h`
     - `Include/XXProject/StatsNotificationBus.h`
     - `Include/XXProject/StaminaRegenConfigBus.h`
     - `Source/StatsBalance/StatsBalanceGlue.h`
     - `Source/StatsBalance/StatsBalanceGlue.cpp`
     - `Include/XXProject/LevelSpawnBus.h`
     - `Include/XXProject/EncounterTriggerBus.h`
     - `Include/XXProject/LevelConfigBus.h`
     - `Source/LevelWorld/LevelConfigGlue.h`
     - `Source/LevelWorld/LevelConfigGlue.cpp`
     - `Source/CombatSkills/SkillComponent.h`
     - `Source/CombatSkills/SkillComponent.cpp`
     - ... 14 more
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
     - `o3de_level_blockout_generate by LevelDesignerAgent`
     - `o3de_entity_create by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_entity_create by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_entity_create by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_level_save by LevelDesignerAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - ... 18 more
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
- C++ stage is blocked by codegen preflight errors; do not build until the emitting agents correct the spec.
- Editor stage is dry-run only; HTTP MCP execution is intentionally not invoked yet.
- A full game requires repeated packages: M1 playable slice, M2 combat, M3 enemies/AI, M4 polish and validation.
- Editor MCP scene/entity output is ordered after codegen and Editor build validation.
