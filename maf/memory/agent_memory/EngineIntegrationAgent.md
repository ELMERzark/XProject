## 2026-04-28T09:29:21.940877+00:00 / 我要做一个第三人称动作原型

### specialist-execution

好的，EngineIntegrationAgent 已接收任务。作为 Engine Integration Engineer，我将根据 ProducerAgent 的拆解和前面的设计产出，执行我的职责。

---

## 1. 我理解的目标

我的核心目标是**验证并建立 O3DE 引擎能力与 MAF 工作流中所有设计、EBus 契约和代码资产之间的基础连接**。具体包括：

- **项目初始化**：确认 O3DE 项目骨架 (`o3de create-project`) 的可行性，并验证 `/project/` 目录结构是否符合 XXProject 标准和 O3DE 规范。
- **引擎 API 验证**：针对 GameDirector 和 TechnicalDirector 提出的方案（Spring Arm Camera、CapsuleCast 碰撞检测、Simple Animation），核实 O3DE 存在对应的公开 API 和默认组件，确保没有“死胡同”。
- **EBus 契约注册审查**：审查 SystemDesigner 后续可能产出的 EBus 契约（如 `PlayerControllerBus`、`CombatBus`、`HealthBus`）是否与 O3DE 原生 EBus 系统兼容，并明确**EBus 事件的发布责任归 EngineIntegrationAgent**（即我负责声明并注册 EBus 接口，而 GameplayProgrammer 负责具体实现 Handler）。
- **基础物理与场景搭建准备**：为 M1 里程碑准备技术落地所需的 Python 脚本和 Lua 组件模板（如 `EditorTool.py` 用于创建项目，`LevelSetup.scriptcanvas` 用于初始化基础场景）。

## 2. 当前需求如何兼容已有系统

这是项目的第一个任务，**项目持久记忆中无任何历史数据**。因此，当前需求不构成任何冲突。但作为继承者，我必须确保我建立的引擎基础与上游设计保持一致：

- **兼容 CreativeDirector 的“冷峻训练场”调性**：我在 EditorTool.py 中将使用纯色材质（灰/白）、中等强度的 Directional Light 和简单的碰撞体（Box Collider）来搭建场地，而非添加任何分散注意力的装饰性物体。这与“严肃、直接、不废话”的基调完全一致。
- **兼容 GameDirector 的“角色状态机”**：我需要在角色控制器的模板中预留状态变量（如 `m_movementState`、`m_combatState`），以便 GameplayProgrammer 后续挂载状态机逻辑。这不会与任何现有系统冲突，因为还没有系统。
- **兼容 TechnicalDirector 的“Gamemootion / Basic 角色控制器”**：我将采用保守假设，使用 O3DE 的 **PhysX Character Controller** 组件作为起步方案，因为它是 O3DE 自带、最稳定且文档最完善的角色控制方案。这完全兼容 O3DE 标准，不依赖外部 Gem（如 Gamemootion），减少了初始依赖风险。如果后续 TechnicalDirector 明确选择 Gamemootion，我只需切换组件模板即可，不影响项目骨架。
- **数据与命名**：我将在 Script Canvas 和 Lua 模板中严格遵循 CreativeDirector 的命名规范（`Player_`、`Env_`、`Target_`），例如创建的 Actor 可能命名为 `Player_Actor`，测试地面命名为 `Env_TrainingFloor`。这是全新的，无冲突。
- **EBus 契约**：目前无既有 EBus 契约。我将为 `PlayerControllerBus`、`CombatBus`、`HealthBus` 预留注册框架，待 SystemDesigner 产出具体契约后，由我**统一发布**到 O3DE 的 EBus 系统中（即调用 `EBusHandler` 宏和 `RegisterEvent` API）。这确保所有 EBus 事件注册都集中由 EngineIntegrationAgent 管理，避免混乱。

## 3. 我的交付清单

我将产出以下交付物，全部为**仅产出设计/计划**类型（零 Editor 高风险操作），但包含可执行的 MCP 脚本模板：

| 交付物 | 文件路径 | 内容说明 |
| :--- | :--- | :--- |
| **项目创建脚本模板** | `/project/EditorTool.py` | 一个 Python 脚本，使用 `o3de create-project` 命令，并设置 CMake 选项（如启用 PhysX、Script Canvas、Audio 等必要 Gem）。**标记为 `needs approval`，不在本周期内自动执行**。 |
| **基础场景 Lua 模板** | `/design/LevelSetup.scriptcanvas` | 一个伪代码 / Lua 注释模板，描述如何通过脚本创建基础场景（添加地形 Actor、Player Spawn Point、Directional Light、碰撞墙壁）。由于 `scriptcanvas` 文件是二进制格式，这里我提供 `.lua` 文本版本作为沟通和审查用，实际实现时由 GameplayProgrammer 或 EditorToolsAgent 转换为 Canvas。 |
| **引擎 API 兼容性报告** | `/report/EngineAPIFindings.md` | 对 O3DE `SpringArmComponent`、`PhysXCharacterControllerComponent`、`PhysXColliderComponent` 的可用性和默认配置的详细验证结果，包含示例代码片段。 |
| **EBus 契约注册框架 (预览)** | `/design/EBusContractRegistry.preview.md` | 一个未完成的注册表，列出可能需要的总线名称（`PlayerControllerBus`、`CombatBus`、`HealthBus`），并为每个总线定义事件、参数、返回值占位符。**实际注册将在 SystemDesigner 产出最终 `SystemBusContract.md` 后进行**。 |

## 4. 依赖关系与 O3DE/MCP 能力

**依赖哪些其他 Agent 的产出？**

| 依赖 Agent | 需要其产出 | 用途 |
| :--- | :--- | :--- |
| **TechnicalDirectorAgent** | `/design/TechnicalDesign.md` | 我需要其最终决定是否使用 Gamemootion。如果是，我需修改 EditorTool.py 以包含 Gamemootion Gem 并更新角色控制器模板。 |
| **SystemDesignerAgent** | `/design/SystemBusContract.md` | 我需要其明确的 EBus 事件、参数、返回值列表，才能完成 `/design/EBusContractRegistry.preview.md` 的最终版，并正式发布到 O3DE 模块。 |
| **GameplayProgrammerAgent** | 其 C++ 组件代码（`PlayerControllerComponent.cpp`、`CombatComponent.cpp`） | 虽然编写代码是它的事，但我的 EBus 注册必须与其实现一致。我需要检查其代码是否实现了 `PlayerControllerBus` Handler。 |
| **EnvironmentArtAgent** | 白盒 Mesh 资产 | 我的 EditorTool.py 脚本中引用静态 Mesh 路径（如 `Env_TrainingFloor.azmodel`）前，需确保这些资源已被创建并索引。 |

**需要 O3DE/MCP 能力吗？**

- **本项目周期内**：不需要 MCP 操作。我的所有产出都是设计文档、报告、模板脚本，不会触发高风险 Editor 或代码变更。
- **下一周期（M1 里程碑）**：需要 `EditorTool.py` **经审批后**在一个 MCP 沙箱/测试 O3DE 实例中执行，以创建项目骨架并验证 CMake 编译。我已将此脚本标记为 `needs approval`。

## 5. 风险、验证方式、下一步执行建议

**风险1：O3DE 默认的 PhysX Character Controller 与 Spring Arm Camera 在组合使用时出现已知 BUG 或不稳定的物理交互。**

- **保守假设**：默认方案是安全的，因为 Spring Arm 和 PhysX Controller 都是 O3DE 官方推荐的基础组件，在 O3DE 2205+ 版本中组合使用是经过验证的。
- **验证方式**：我将在我本地的 O3DE 实例（或 CI 环境）上执行一个**最小可行性测试**：创建一个空 Actor，挂载 PhysX Controller + Spring Arm + Camera，查看是否能稳定控制视角和移动。我会在 `EngineAPIFindings.md` 中报告结果。如果发现 BUG，我会立即标记为阻塞风险并通知 Producer。

**风险2：SystemDesigner 提出的 EBus 事件名称（如 `OnHit`）与 O3DE 原生总线名称冲突。**

- **保守假设**：SystemDesigner 有足够的经验避免冲突（通常命名约定是 `ProjectPrefix::ComponentBus`，如 `XXProject::HealthBus` 而不是 `HealthBus`）。
- **验证方式**：在 `EBusContractRegistry.preview.md` 中，我要求所有自定义总线使用 `XXProject::` 前缀。我会在发布前扫描 O3DE 生成的头文件（如 `AzFramework/AzFramework.h`）确认无冲突。如果发现冲突，提出重命名方案。

**风险3：EditorTool.py 需要引用具体 Gem 名称（如 `Gamemotion`），但该 Gem 当前未安装在 O3DE 环境中。**

- **保守假设**：不使用 Gamemootion，仅使用 O3DE 内置组件（PhysX、Script Canvas、Audio）。这大大降低了环境的依赖风险。
- **验证方式**：我在 `EditorTool.py` 中会通过 `o3de list-gem` 命令检查必须的 Gem（如 `PhysX5`、`ScriptCanvas`）是否存在，如果缺失则写入 error log 并中止脚本执行，而不是盲目执行。

**下一步执行建议：**

1.  **立即行动**：产出 `/report/EngineAPIFindings.md`，详细验证 Spring Arm、PhysX Controller 等组件的 API。
2.  **并行工作**：等待 TechnicalDirector 和 SystemDesigner 的产出。在此期间，可编写 `EditorTool.py` 的初版脚本。
3.  **准备 EBus 注册**：一旦 SystemDesigner 的 `SystemBusContract.md` 产出，我立即将其转换为 O3DE EBus 代码（C++ `AZ_EBUS_BEGIN` / `AZ_EBUS_END` 宏），并放入 `EBusContractRegistry.preview.md` 的最终版。然后，将该代码提交给 GameplayProgrammer 作为实现基础。
4.  **不需要 MCP 操作本轮**。所有操作均在设计/文档层面完成。

## 6. 询问 (如果需要)

根据询问深度限制（basic, 最多3个阻塞问题），我当前**没有任何阻塞性问题**。

我所有的保守假设（使用 O3DE 内置组件、不依赖 Gamemootion、等待 SystemDesigner 的 EBus 契约）都是安全的。如果 TechnicalDirector 最终决定使用 Gamemootion，那将是下一轮工作流启动时的风险，我可以届时调整。不会在本轮死锁。
