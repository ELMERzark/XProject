# MAF + O3DE 游戏生产总架构蓝图

## 0. 文档信息

| 项目 | 内容 |
|---|---|
| 文档名称 | MAF + O3DE 游戏生产总架构蓝图 |
| 输出路径 | `G:/AXX/O3DE/Projects/XXProject/maf/mcp/docs/MAF_O3DE_Game_Production_Architecture.md` |
| 生成日期 | 2026-04-28 |
| 项目目录 | `G:/AXX/O3DE/Projects/XXProject` |
| 引擎目录 | `G:/AXX/O3DE/o3de` |
| MAF 目录 | `G:/AXX/O3DE/agent-framework` |
| 项目名称 | `XXProject` |
| O3DE 项目版本 | `project.json` 中 `version = 1.0.0` |
| O3DE 引擎版本 | `project.json` 中 `engine_version = 4.2.0` |
| 文档定位 | 大而全的终局架构设计，不是第一阶段最小实现说明 |

本文件用于定义 `XXProject` 的长期目标：把 MAF、MCP、O3DE Editor、O3DE Runtime、项目 Gem、资产流水线、构建测试和 AI 多角色协作整合成一套可持续扩展的游戏生产系统。

本文档不假设当前所有能力已经实现。它先描述终局架构，再把能力拆成可落地阶段。

## 1. 总目标

目标是把 `XXProject` 建成一个 AI 辅助的 O3DE 游戏生产环境：

```text
人类主创 / 开发者
        |
        v
MAF 游戏生产中枢
        |
        +-- 多角色 Agent 团队
        +-- 工作流编排
        +-- 任务记忆与知识库
        +-- 审批与安全策略
        |
        v
MCP 工具层
        |
        +-- O3DE Editor 控制
        +-- 项目文件读写
        +-- 资产流水线控制
        +-- 构建 / 测试 / 校验
        +-- 运行时调试与遥测
        |
        v
O3DE Editor / Asset Processor / Runtime / Project Gem
```

核心思想：

- 人类负责方向、审美、最终审批和关键取舍。
- MAF 负责把目标拆成岗位、任务、工作流和工具调用。
- MCP 负责把 AI 意图转换成可审计、可回滚、可验证的具体操作。
- O3DE 负责实际内容生产、运行时逻辑、渲染、物理、输入、资产、构建与运行。
- `XXProject` 是所有游戏内容和项目规则的落地容器。

## 2. 当前已确认事实

### 2.1 工作边界

本阶段允许使用的目录：

- `G:/AXX/O3DE/o3de`：O3DE 引擎源码。
- `G:/AXX/O3DE/Projects/XXProject`：游戏项目目录。
- `G:/AXX/O3DE/agent-framework`：MAF / MCP 源码目录。

约束：

- 不读取已删除或弃用的 `docs`、`docs_claud`、`docs_coplit` 作为依据。
- 不主动修改 `3rdParty/`、`build/`、`Cache/`、`.git/`、`user/`。
- 不做 `git commit` / `git push`。
- 设计和实现必须以当前源码为准，不编造 O3DE 或 MAF API。

### 2.2 XXProject 当前 Gem 配置

`G:/AXX/O3DE/Projects/XXProject/project.json` 中当前项目名为 `XXProject`，已启用的关键 Gem 包括：

- `Atom`
- `AudioSystem`
- `CameraFramework`
- `DebugDraw`
- `EditorPythonBindings`
- `EMotionFX`
- `GameState`
- `ImGui`
- `LyShine`
- `MiniAudio`
- `PhysX5`
- `PrefabBuilder`
- `SaveData`
- `ScriptCanvasPhysics`
- `ScriptEvents`
- `StartingPointInput`
- `WhiteBox`
- `RemoteTools`

其中和 AI 控制 Editor 特别相关的是：

- `EditorPythonBindings`：提供 Editor Python 脚本能力，是 MCP 控制 Editor 的优先桥接点之一。
- `RemoteTools`：可作为后续远程调试、运行时连接、工具通信方向的基础。
- `PrefabBuilder`：有利于把 AI 生成内容固化为 Prefab/资产。
- `WhiteBox`：有利于早期用程序化方式快速搭关卡灰盒。
- `ScriptEvents` / `ScriptCanvasPhysics`：有利于低代码玩法事件和物理脚本化。

### 2.3 MAF / MCP 当前源码形态

在 `G:/AXX/O3DE/agent-framework` 中已确认的 MCP 相关能力：

- `python/packages/core/agent_framework/_mcp.py` 中存在：
  - `MCPTool`
  - `MCPStdioTool`
  - `MCPStreamableHTTPTool`
  - `MCPWebsocketTool`
- `python/packages/core/agent_framework/_agents.py` 中存在：
  - `Agent.as_mcp_server()`
- `python/samples/02-agents/mcp/agent_as_mcp_server.py` 展示了把 MAF Agent 暴露为 MCP Server 的方式。
- `python/scripts/local_mcp_streamable_http_server.py` 展示了本地 Streamable HTTP MCP Server 的方式。
- `python/samples/02-agents/declarative/mcp_tool_yaml.py` 展示了 YAML 声明式 MCP Tool 配置，包括：
  - `kind: mcp`
  - `url`
  - `approvalMode`
  - `allowedTools`

因此本项目可以同时支持两类方向：

- MAF 作为 MCP Client，连接 O3DE Editor 暴露出来的 MCP Server。
- MAF Agent 也可以通过 `as_mcp_server()` 暴露为 MCP Server，被其他工具或宿主调用。

本项目优先设计为：MAF 内部托管游戏生产 Agent，项目启动后拉起 MCP Server 相关代码，MCP 工具层连接并控制 O3DE Editor。

## 3. 总体架构分层

```text
L0 人类决策层
  - 创意、审美、验收、风险确认、里程碑取舍

L1 MAF 游戏生产中枢
  - Agent 定义
  - Workflow 编排
  - 任务队列
  - 共享上下文
  - 审批策略
  - 记忆与知识库

L2 MCP 工具网关层
  - Tool 注册
  - Tool schema
  - 权限策略
  - 参数校验
  - 操作日志
  - 回滚计划

L3 O3DE Editor 控制层
  - Editor Python
  - AzToolsFramework / Editor API
  - Entity / Component / Prefab / Level 操作
  - 资产导入与检查

L4 O3DE 项目实现层
  - XXProject Gem
  - Gameplay 组件
  - ScriptCanvas / Lua / ScriptEvents
  - 关卡、Prefab、材质、音频、UI

L5 构建测试运行层
  - AssetProcessor
  - CMake / Build
  - Test / Smoke Test
  - GameLauncher / Editor Run
  - 日志、崩溃、性能数据
```

每层都应保持明确边界：

- Agent 不直接随意改 O3DE 文件，而是通过 Tool 能力层发起受控操作。
- MCP Tool 不负责做创意判断，只负责把明确请求转成 Editor 或项目操作。
- O3DE 项目逻辑不依赖 AI 存在，AI 只是生产与调试加速层。
- 所有高风险操作都要有预检、日志、审批、回滚或人工确认。

## 4. 大而全的 Agent 岗位体系

本节把传统游戏生产岗位映射为 MAF Agent。早期可以合并，终局可以拆分。

### 4.1 总控类 Agent

| Agent | 对应岗位 | 主要职责 | 主要输出 |
|---|---|---|---|
| `GameDirectorAgent` | 游戏总监 | 把控整体体验、玩法方向、风格统一性 | 体验目标、设计原则、验收标准 |
| `ProducerAgent` | 制作人 | 拆里程碑、排任务、协调依赖、控制范围 | 任务计划、里程碑、风险清单 |
| `TechnicalDirectorAgent` | 技术总监 | 技术路线、O3DE 架构、MAF/MCP 策略 | 技术方案、模块边界、风险评估 |
| `CreativeDirectorAgent` | 创意总监 | 世界观、题材、美术/叙事方向 | 创意圣经、风格准则 |
| `BuildMasterAgent` | 构建负责人 | 管理构建、打包、自动化验证 | 构建报告、失败分析 |

### 4.2 设计类 Agent

| Agent | 对应岗位 | 主要职责 | 主要输出 |
|---|---|---|---|
| `GameplayDesignerAgent` | 玩法策划 | 核心循环、交互、技能、机制 | 玩法设计文档、原型需求 |
| `SystemDesignerAgent` | 系统策划 | 成长、背包、任务、经济、解锁 | 系统规则、数据表结构 |
| `CombatDesignerAgent` | 战斗策划 | 武器、技能、敌人、受击、节奏 | 战斗规格、参数表 |
| `LevelDesignerAgent` | 关卡策划 | 地图结构、路径、敌人布置、事件触发 | Level blockout 指令、Prefab 布局 |
| `NarrativeDesignerAgent` | 叙事设计 | 任务故事、角色动机、对白触发 | 剧情节点、任务链、对白草案 |
| `UXDesignerAgent` | UX 设计 | 菜单、HUD、操作流程、可理解性 | UI flow、交互规范 |
| `BalanceAgent` | 数值/平衡 | 数值曲线、掉落、资源、难度 | 数值表、平衡报告 |

### 4.3 工程类 Agent

| Agent | 对应岗位 | 主要职责 | 主要输出 |
|---|---|---|---|
| `EngineIntegrationAgent` | 引擎程序集成 | O3DE API、Gem 接入、引擎能力确认 | API 调查、接入方案 |
| `GameplayProgrammerAgent` | Gameplay 程序 | Runtime 组件、EBus、玩法逻辑 | C++ 组件、脚本接口 |
| `EditorToolsAgent` | 工具程序 | Editor 扩展、自动化命令、MCP Tool | Editor 工具、MCP Tool schema |
| `ScriptingAgent` | 脚本工程 | Lua / ScriptCanvas / ScriptEvents 接入 | 脚本、事件接口、示例 |
| `AIProgrammerAgent` | AI 程序 | NPC 行为、感知、导航、状态机 | AI 组件、行为配置 |
| `NetworkAgent` | 网络程序 | 同步、会话、多人游戏可行性 | 网络方案、同步边界 |
| `PerformanceAgent` | 性能工程 | CPU/GPU/内存/IO 分析 | 性能报告、优化建议 |
| `DevOpsAgent` | DevOps | CMake、CI、打包、版本产物 | 构建脚本、流水线配置 |

### 4.4 内容类 Agent

| Agent | 对应岗位 | 主要职责 | 主要输出 |
|---|---|---|---|
| `EnvironmentArtAgent` | 场景美术 | 场景资源规划、材质、摆放规范 | 场景资产清单、搭建指令 |
| `CharacterArtAgent` | 角色美术 | 角色需求、骨骼、动画资源要求 | 角色资产规格 |
| `VFXAgent` | 特效美术 | 技能、环境、反馈特效 | VFX 需求、特效清单 |
| `LightingAgent` | 灯光美术 | 场景光照、后处理、气氛 | 灯光配置建议 |
| `AudioAgent` | 音频设计 | 音乐、音效、触发、混音 | 音频事件表、接入方案 |
| `UIArtAgent` | UI 美术 | HUD、菜单、图标、动效 | UI 资源规范 |

### 4.5 质量与运营类 Agent

| Agent | 对应岗位 | 主要职责 | 主要输出 |
|---|---|---|---|
| `QAAgent` | QA | 测试用例、回归、缺陷复现 | Bug 报告、回归结果 |
| `AutomationTestAgent` | 自动化测试 | 自动跑 Editor/Launcher、校验资产 | 测试脚本、测试报告 |
| `TelemetryAgent` | 数据分析 | 运行数据、日志、性能采样 | 数据看板、异常报告 |
| `ReleaseAgent` | 发行 | 版本说明、打包清单、合规检查 | Release notes、发布检查表 |
| `LiveOpsAgent` | 运营 | 活动、版本节奏、玩家反馈 | 运营计划、热修建议 |

## 5. MCP 工具能力分层

MCP Tool 不应该一开始就做成“万能执行器”。应按风险分层注册，并配合 `approvalMode` / `allowedTools` 管理。

### 5.1 只读工具

优先落地，风险最低。

| Tool | 目标 | 示例 |
|---|---|---|
| `o3de_project_read_manifest` | 读取项目基础信息 | 读取 `project.json`、启用 Gem |
| `o3de_editor_get_state` | 获取 Editor 状态 | 当前 level、选中实体、运行状态 |
| `o3de_entity_list` | 列出实体 | level 中实体树、组件概览 |
| `o3de_component_describe` | 查询组件 | 组件类型、属性、反射字段 |
| `o3de_asset_list` | 查询资产 | 资产路径、类型、处理状态 |
| `o3de_log_read` | 读取日志 | Editor、AssetProcessor、GameLauncher 日志 |

### 5.2 低风险写工具

需要记录操作日志，通常可以不要求人工逐步审批，但要可撤销。

| Tool | 目标 | 示例 |
|---|---|---|
| `o3de_entity_create` | 创建实体 | 创建空实体、命名、父子关系 |
| `o3de_entity_rename` | 重命名实体 | 修改实体名 |
| `o3de_component_add` | 添加组件 | 添加 Transform、Mesh、Camera |
| `o3de_component_set_property` | 设置组件属性 | 设置 Transform、颜色、资源引用 |
| `o3de_prefab_create` | 创建 Prefab | 将实体组保存为 Prefab |
| `o3de_level_save` | 保存 Level | 保存当前关卡 |

### 5.3 中风险生成工具

会批量修改内容，需要预览、diff、回滚点。

| Tool | 目标 | 示例 |
|---|---|---|
| `o3de_level_blockout_generate` | 生成关卡灰盒 | 使用 WhiteBox 创建房间、走廊、平台 |
| `o3de_encounter_place` | 摆放战斗遭遇 | 敌人、触发器、掩体、奖励 |
| `o3de_lighting_setup` | 自动灯光配置 | Directional Light、PostFX、曝光 |
| `o3de_asset_import_plan` | 生成资产导入计划 | 检查命名、路径、依赖 |
| `o3de_scriptcanvas_generate` | 生成脚本图或脚本事件 | 初期可先生成描述或半自动模板 |

### 5.4 高风险工程工具

默认需要人工审批。

| Tool | 目标 | 示例 |
|---|---|---|
| `o3de_cpp_component_create` | 新建 C++ 组件 | 修改 `.h/.cpp/.cmake/module` |
| `o3de_gem_modify` | 修改 Gem 结构 | 修改 Gem 配置和文件清单 |
| `o3de_build_run` | 执行构建 | `cmake --build ...` |
| `o3de_project_config_modify` | 改项目配置 | 修改 `project.json`、Registry、CMake |
| `o3de_destructive_cleanup` | 清理生成物 | 删除临时文件、缓存等，高危，默认禁止 |

### 5.5 工具安全策略

建议工具层统一执行以下规则：

- 每个 Tool 声明：名称、描述、参数 schema、返回 schema、风险等级、是否可撤销。
- 所有写操作生成 operation id。
- 所有写操作记录 before/after 摘要。
- 批量操作必须支持 dry-run。
- 高风险操作必须走人工确认。
- 禁止默认开放任意 shell。
- 禁止默认开放任意 Python eval。
- 禁止直接写 `build/`、`Cache/`、`.git/`、`user/`。
- 改 C++ 前先产出计划，确认影响文件。
- 改 O3DE 反射类必须检查 SerializeContext 版本、CMake 文件、Module 注册。

## 6. O3DE Editor 控制通道设计

长期可以有多条控制通道，但应分阶段引入。

### 6.1 Editor Python 通道

优先级最高。

```text
MAF Agent
  -> MCP Tool
  -> O3DE Editor MCP Bridge
  -> Editor Python / azlmbr
  -> Editor 实体、组件、Level、Prefab、资产操作
```

适合：

- 创建实体。
- 添加组件。
- 设置组件属性。
- 查询 Editor 状态。
- 执行已有 Python 脚本。
- 执行灰盒搭建和快速原型。

依据：`XXProject` 当前启用了 `EditorPythonBindings`。

### 6.2 Editor C++ Bridge 通道

当 Python 绑定不足时，再扩展 C++ Editor Gem。

```text
MCP Tool
  -> 本地 IPC / HTTP / WebSocket
  -> XXProject Editor Bridge Gem
  -> AzToolsFramework / Editor API / EBus
```

适合：

- 更稳定的 Editor 内部状态访问。
- 复杂事务。
- 精准 Undo/Redo。
- 自定义面板。
- 暴露项目专用 Editor API。

需要注意：

- Runtime 组件不能 include Qt / AzToolsFramework。
- Editor 组件和 Runtime 组件 UUID 必须不同。
- 新 C++ 文件要登记到对应 `*_files.cmake`。

### 6.3 Remote Tools / Runtime 通道

面向运行时调试与遥测。

```text
MAF / MCP
  -> Remote Tools / 自定义网络工具
  -> GameLauncher / Editor Game Mode
  -> Runtime 组件 / 调试数据 / 性能数据
```

适合：

- 查询运行时实体状态。
- 采样性能。
- 改运行时调试变量。
- 自动播放测试。
- 收集日志和崩溃信息。

依据：`XXProject` 当前启用了 `RemoteTools`。

## 7. 游戏生产主流水线

### 7.1 从想法到可玩原型

```text
人类输入：一句玩法目标 / 世界观方向
  -> GameDirectorAgent 定义体验目标
  -> ProducerAgent 拆第一阶段任务
  -> GameplayDesignerAgent 输出核心循环
  -> TechnicalDirectorAgent 判断 O3DE 实现路径
  -> LevelDesignerAgent 输出灰盒需求
  -> MCP 调用 Editor 创建 level / entity / component / prefab
  -> GameplayProgrammerAgent 补 C++ 或脚本能力
  -> QAAgent 生成测试清单
  -> BuildMasterAgent 构建并运行验证
  -> 人类验收
```

### 7.2 从策划文档到 O3DE 内容

```text
设计文档
  -> 结构化需求
  -> 任务拆解
  -> MCP dry-run 计划
  -> Editor 操作
  -> 保存 Level / Prefab / 资源引用
  -> 自动检查
  -> 变更记录
```

关键点：

- AI 不直接“凭感觉”改场景，而是先输出结构化操作计划。
- 对 Editor 的每次批量写入要可追踪。
- 生成内容应尽量固化为 Prefab、Level、数据资产或项目脚本，而不是只存在于临时状态。

### 7.3 从原型到产品化

```text
灰盒玩法
  -> 玩法验证
  -> 系统化组件
  -> 资产替换
  -> UI/音频/特效接入
  -> 性能预算
  -> 自动化测试
  -> 可发布构建
```

此阶段 Agent 的重点从“生成”转向：

- 规范化。
- 可维护性。
- 性能。
- 测试覆盖。
- 版本稳定。

## 8. 数据与目录建议

建议在 `XXProject` 下建立 MAF 专用目录，不污染 O3DE 原始结构。

```text
XXProject/
  maf/
    mcp/
      docs/
        MAF_O3DE_Game_Production_Architecture.md
      schemas/
        tools/
        operations/
        editor_state/
      server/
        o3de_editor_bridge/
        tools/
        transports/
      workflows/
        prototype/
        level_design/
        build_verify/
      agents/
        director/
        design/
        engineering/
        art/
        qa/
      logs/
        operations/
        tool_calls/
        approvals/
      memory/
        project_knowledge/
        design_decisions/
        api_index/
```

说明：

- `docs/`：架构和设计文档。
- `schemas/`：MCP Tool 参数和返回值 schema。
- `server/`：项目侧 MCP Server 或 Bridge 代码。
- `workflows/`：MAF 工作流定义。
- `agents/`：Agent 角色定义、提示词、权限。
- `logs/`：操作日志和审计数据。
- `memory/`：项目知识库和长期设计决策。

## 9. 知识库设计

大而全的生产系统不能只依赖模型上下文，必须沉淀项目知识。

### 9.1 知识类型

| 类型 | 内容 | 来源 |
|---|---|---|
| `engine_api_index` | O3DE API、EBus、组件、Gem 能力索引 | 扫描 O3DE 源码 |
| `project_api_index` | XXProject 自定义组件和接口 | 扫描项目 Gem |
| `design_bible` | 游戏定位、玩法原则、世界观、风格 | 人类主创 + Agent 整理 |
| `asset_catalog` | 资产清单、路径、类型、依赖、使用位置 | Asset Processor / 文件扫描 |
| `level_index` | Level、Prefab、实体结构 | Editor 查询 |
| `operation_history` | MCP 工具调用历史 | MCP 日志 |
| `decision_log` | 关键决策和原因 | 人类确认 + Agent 记录 |
| `test_history` | 构建、测试、性能结果 | CI / 本地验证 |

### 9.2 检索优先级

Agent 回答或执行前应按以下顺序取事实：

1. 当前项目文件和 O3DE 源码。
2. MCP 查询到的 Editor 当前状态。
3. 项目知识库中已确认的设计决策。
4. 之前生成的架构文档和 API 索引。
5. 模型通用知识。

当来源冲突时，以当前源码和项目状态为准。

## 10. 工作流编排设计

### 10.1 立项工作流

```text
输入：游戏概念
输出：项目愿景、核心循环、技术路线、第一阶段任务

步骤：
1. CreativeDirectorAgent 生成创意方向。
2. GameDirectorAgent 提炼体验目标。
3. GameplayDesignerAgent 设计核心循环。
4. TechnicalDirectorAgent 判断 O3DE 可行性。
5. ProducerAgent 拆里程碑。
6. 人类确认。
```

### 10.2 原型工作流

```text
输入：已确认的核心玩法
输出：可运行的 O3DE 原型

步骤：
1. GameplayDesignerAgent 输出机制说明。
2. LevelDesignerAgent 输出原型场景结构。
3. EditorToolsAgent 生成 MCP 操作计划。
4. MCP dry-run。
5. 人类确认中高风险操作。
6. MCP 执行 Editor 操作。
7. GameplayProgrammerAgent 补齐组件或脚本。
8. QAAgent 验证。
```

### 10.3 关卡生产工作流

```text
输入：关卡目标、节奏、资源约束
输出：Level / Prefab / 测试报告

步骤：
1. LevelDesignerAgent 设计空间结构。
2. NarrativeDesignerAgent 设计事件和叙事点。
3. EnvironmentArtAgent 规划资产。
4. MCP 创建灰盒。
5. MCP 添加触发器、灯光、相机、调试标记。
6. QAAgent 跑路径、碰撞、性能初查。
7. 人类进入 Editor 验收。
```

### 10.4 玩法组件工作流

```text
输入：玩法需求
输出：Runtime 组件、Editor 配置、测试步骤

步骤：
1. GameplayDesignerAgent 定义行为。
2. TechnicalDirectorAgent 选实现方式：C++ / Lua / ScriptCanvas / ScriptEvents。
3. GameplayProgrammerAgent 输出文件改动计划。
4. 人类确认。
5. 修改项目 Gem。
6. 构建。
7. Editor 添加组件验证。
```

### 10.5 构建验证工作流

```text
输入：变更集
输出：构建结果、错误归因、修复建议

步骤：
1. BuildMasterAgent 选择构建目标。
2. MCP 执行允许的构建命令。
3. 日志解析。
4. EngineIntegrationAgent 或 GameplayProgrammerAgent 修复。
5. QAAgent 生成回归清单。
```

## 11. MCP Server 形态建议

由于用户已说明“项目启动之后，MCP Server 相关代码会直接拉起”，建议本项目设计为项目托管式 MCP。

### 11.1 项目托管式 MCP

```text
XXProject 启动 / 开发工具启动
  -> 初始化 MAF runtime
  -> 拉起 MCP Server
  -> 注册 O3DE Tool 集合
  -> 等待 Agent / Workflow 调用
```

优点：

- 与项目上下文绑定清晰。
- 可以读取 `XXProject` 配置。
- 可以注册项目专用 Tool。
- 方便维护项目级权限策略。

### 11.2 Editor 伴随式 MCP

```text
O3DE Editor 启动项目
  -> Editor Bridge 初始化
  -> 暴露 Editor 控制端点
  -> MAF MCP Tool 连接端点
```

优点：

- Editor 当前状态最准确。
- 可调用 Editor 内部 API。
- 更容易支持 Undo/Redo 和当前 Level 上下文。

建议最终采用“双进程协作”：

```text
MAF Project MCP Server
  <-> O3DE Editor Bridge
  <-> O3DE Editor
```

其中：

- MAF Project MCP Server 面向 Agent 暴露稳定工具。
- O3DE Editor Bridge 面向 Editor 提供实际执行能力。
- 两者之间用 HTTP / WebSocket / stdio / 本地 IPC 均可，优先选择 MAF 已支持的 transport。

## 12. Tool 调用生命周期

每个写操作建议按以下生命周期执行：

```text
1. receive_request
2. validate_schema
3. check_scope
4. classify_risk
5. collect_current_state
6. dry_run_plan
7. request_approval_if_needed
8. execute
9. verify
10. persist_log
11. return_summary
```

返回值建议统一包含：

```json
{
  "operation_id": "op_20260428_0001",
  "tool": "o3de_entity_create",
  "risk": "low",
  "status": "success",
  "changed": true,
  "summary": "Created entity PlayerStart under Root.",
  "artifacts": [],
  "warnings": [],
  "rollback_hint": "Delete entity with id ... if needed."
}
```

## 13. Editor 对象模型抽象

MCP 不应直接暴露零散脚本，应抽象成稳定对象模型。

### 13.1 Project

- 项目名。
- 引擎版本。
- 启用 Gem。
- 平台配置。
- 项目 Gem。
- Registry 配置。

### 13.2 Level

- 当前 Level。
- Level 路径。
- 保存状态。
- 实体树。
- Prefab 引用。
- 灯光与后处理。

### 13.3 Entity

- EntityId。
- 名称。
- 父子关系。
- Transform。
- 组件列表。
- 激活状态。
- Prefab 所属关系。

### 13.4 Component

- 类型名。
- TypeId。
- 组件属性。
- 是否可编辑。
- 依赖服务。
- 提供服务。
- 不兼容服务。

### 13.5 Asset

- 源文件路径。
- Product 路径。
- AssetId。
- 类型。
- 处理状态。
- 引用关系。

### 13.6 Runtime Session

- 是否运行。
- 当前场景。
- FPS / frame time。
- 日志。
- 输入状态。
- 关键 gameplay 状态。

## 14. 权限与审批模型

建议按 Agent 和 Tool 双维度授权。

### 14.1 Agent 权限等级

| 等级 | 允许行为 | 示例 Agent |
|---|---|---|
| `read_only` | 只读查询、生成建议 | QAAgent、Design Reviewer |
| `editor_low_risk` | 创建实体、设置普通属性 | LevelDesignerAgent |
| `editor_batch` | 批量生成关卡、Prefab | EditorToolsAgent |
| `code_change` | 修改 C++ / CMake / 脚本 | GameplayProgrammerAgent |
| `build_execute` | 执行构建和测试 | BuildMasterAgent |
| `admin` | 修改项目级配置 | TechnicalDirectorAgent，经人工批准 |

### 14.2 操作审批

| 风险 | 审批策略 |
|---|---|
| 只读 | 不需要审批 |
| 低风险写 | 记录日志，可自动执行 |
| 中风险批量写 | 先 dry-run，再人类确认 |
| 高风险代码/配置 | 必须人类确认计划 |
| 破坏性操作 | 默认禁止，除非用户明确要求 |

MAF 中可对应使用 `approvalMode`、`allowedTools` 和项目自定义审批状态。

## 15. 审计与回滚

大而全系统必须默认可追踪。

### 15.1 操作日志

建议每次 MCP Tool 调用写入：

```text
XXProject/maf/mcp/logs/operations/YYYY-MM-DD/*.jsonl
```

字段：

- operation id。
- 时间。
- Agent 名称。
- Tool 名称。
- 参数摘要。
- 风险等级。
- 审批人。
- 修改文件。
- Editor 对象变化。
- 验证结果。
- 错误信息。

### 15.2 回滚策略

| 操作类型 | 回滚方式 |
|---|---|
| 文档生成 | 保留旧版本或 diff |
| Entity 创建 | 删除 Entity 或 Undo |
| Component 修改 | 记录旧属性并恢复 |
| Prefab 修改 | 备份 Prefab 或使用版本控制 diff |
| C++ 修改 | git diff 审查，人工回滚 |
| 构建生成物 | 不纳入版本控制，可清理 |

## 16. 资产生产体系

### 16.1 资产生命周期

```text
资产需求
  -> 资产规格
  -> 文件命名与路径规划
  -> 导入项目 Assets/
  -> AssetProcessor 处理
  -> Editor 中引用
  -> 场景 / Prefab 使用
  -> 自动检查引用和性能
```

### 16.2 AI 可辅助的资产任务

- 生成资产需求清单。
- 检查命名规范。
- 检查贴图尺寸、材质引用、缺失资源。
- 批量创建占位资产引用。
- 用 WhiteBox 做灰盒替代。
- 生成资产替换计划。
- 输出外包说明和验收标准。

### 16.3 不建议自动化的资产任务

- 未经人工审核直接替换关键美术资产。
- 未经授权使用外部版权资产。
- 自动覆盖源美术文件。
- 自动改动大型二进制资源且无备份。

## 17. 代码生产体系

### 17.1 Runtime 代码

放在：

```text
XXProject/Gem/Source/
XXProject/Gem/Include/XXProject/
```

适合：

- Gameplay 组件。
- 项目 EBus。
- 系统组件。
- Runtime 数据结构。

### 17.2 Editor 代码

后续如果需要 Editor Bridge，建议在项目 Gem 中增加 Editor 侧目标，或新建项目专用工具 Gem。

适合：

- Editor only 组件。
- 自定义面板。
- Editor 自动化桥。
- 更强的 Undo/Redo 和属性访问。

### 17.3 代码生成原则

- 任何 C++ 改动先给计划。
- 不编造 UUID，使用占位或由用户生成。
- 所有新文件登记到 CMake 文件。
- 组件类添加 `AZ_CLASS_ALLOCATOR`。
- Runtime 不 include Qt / AzToolsFramework。
- 反射字段变更要处理 SerializeContext 版本。
- 构建失败必须回读日志定位。

## 18. 测试与验收体系

### 18.1 验收层级

| 层级 | 内容 |
|---|---|
| 静态检查 | 文件存在、CMake 登记、JSON 合法、schema 合法 |
| Editor 检查 | Editor 能打开项目、Level 能加载、组件能添加 |
| Runtime 检查 | GameLauncher 或 Editor Game Mode 可运行 |
| 玩法检查 | 核心循环可操作、任务可完成、战斗可结束 |
| 性能检查 | FPS、内存、加载时间、日志错误 |
| 发布检查 | 构建产物、资源完整性、平台配置 |

### 18.2 Agent 验收职责

- `QAAgent`：写测试用例和手动验收步骤。
- `AutomationTestAgent`：尝试自动化执行测试。
- `PerformanceAgent`：分析性能指标。
- `BuildMasterAgent`：汇总构建与测试结果。
- `ProducerAgent`：判断是否满足里程碑。

## 19. 第一阶段落地路线

第一阶段目标：不追求全自动，先建立可靠的文档、只读工具和低风险 Editor 控制链路。

### 19.1 阶段 1：项目级 MAF/MCP 目录与文档

产出：

- `maf/mcp/docs/MAF_O3DE_Game_Production_Architecture.md`
- `maf/mcp/schemas/` 初始 schema 目录。
- `maf/mcp/logs/` 日志目录约定。
- Agent 角色清单。
- Tool 风险分级表。

### 19.2 阶段 2：只读 MCP 工具

优先实现：

- 读取 `project.json`。
- 列出启用 Gem。
- 查询项目目录结构。
- 查询 Editor 是否可连接。
- 读取 Editor/AssetProcessor 日志。
- 读取当前 Level 状态。

验收标准：

- MAF Agent 能通过 MCP 返回项目状态。
- 不修改任何项目文件。
- 所有调用有日志。

### 19.3 阶段 3：Editor Python 低风险写工具

优先实现：

- 创建空实体。
- 重命名实体。
- 添加 Transform / Mesh / Camera / Light 等基础组件。
- 设置 Transform。
- 保存 Level。

验收标准：

- 能在 Editor 当前 Level 中创建可见对象。
- 每次操作返回 operation id。
- 失败时有明确错误。

### 19.4 阶段 4：灰盒关卡生成

优先实现：

- 创建房间。
- 创建走廊。
- 创建平台。
- 添加灯光。
- 添加 PlayerStart / Camera。
- 保存为 Prefab 或 Level。

验收标准：

- 从文本需求生成可打开的灰盒场景。
- 人类能在 Editor 中继续编辑。

### 19.5 阶段 5：代码和构建接入

优先实现：

- 新建 Gameplay 组件的计划生成。
- C++ 文件生成前人工确认。
- 构建命令包装。
- 构建日志解析。

验收标准：

- 不跳过计划确认。
- 构建失败能定位到文件和错误类型。

## 20. 长期路线图

### 20.1 中期能力

- 项目专用 Editor Bridge Gem。
- 关卡自动生成与修改。
- Prefab 资产库管理。
- 自动截图与视觉验收。
- ScriptCanvas / Lua / ScriptEvents 自动接入。
- 玩法数据表管理。
- 行为树 / AI 配置生成。
- 自动性能采样。

### 20.2 远期能力

- 多 Agent 并行生产。
- 设计文档到可玩关卡的端到端自动化。
- 自动生成测试关卡。
- 自动生成版本候选包。
- 运行时遥测驱动的设计调整。
- 玩家反馈自动归因。
- LiveOps 活动自动配置。
- 可视化生产控制台。

## 21. 主要风险

| 风险 | 描述 | 应对 |
|---|---|---|
| Editor API 不稳定 | Python 绑定和 Editor 内部 API 可能随版本变化 | 每个 Tool 以当前源码验证，不编造 API |
| AI 批量误改场景 | 大量实体/组件被错误修改 | dry-run、日志、审批、回滚 |
| 工具权限过大 | 任意 shell 或任意写文件风险高 | Tool 白名单、风险分级、禁区目录 |
| 项目状态不同步 | Agent 记忆和 Editor 当前状态不一致 | 执行前查询 Editor 当前状态 |
| C++ 生成破坏构建 | CMake、反射、UUID、Module 注册遗漏 | 固定代码工作流和验收清单 |
| 资产版权与质量 | AI 或外部资产不可直接商用 | 人工审核、版权记录、占位资产优先 |
| 过早追求全自动 | 系统复杂度失控 | 先只读，再低风险写，再批量生成 |

## 22. 近期建议的下一份文档

本蓝图之后，建议继续输出三份更具体的文档：

1. `MAF_O3DE_MCP_Tool_Spec.md`
   - 定义第一批 MCP Tool 的 schema、风险等级、返回格式。

2. `MAF_O3DE_Agent_Roles.md`
   - 定义每个 Agent 的职责、权限、输入输出、可调用工具。

3. `O3DE_Editor_Bridge_Design.md`
   - 设计 O3DE Editor Bridge 的启动方式、通信协议、Python/C++ 边界。

## 23. 当前结论

`XXProject` 适合按“大而全，分阶段”的方式建设 MAF + O3DE 游戏生产体系。

当前最稳的起点是：

```text
MAF Agent / Workflow
  -> MCP Tool
  -> Editor Python Bridge
  -> O3DE Editor
  -> XXProject Level / Prefab / Gem
```

原因：

- `XXProject` 已启用 `EditorPythonBindings`。
- MAF 已有 MCP Tool 和 Agent as MCP Server 的基础能力。
- O3DE 的 Editor 操作天然适合先从只读和低风险写操作开始。
- 后续如果 Python 能力不足，再补项目专用 Editor Bridge Gem。

这套架构的核心不是让 AI 替代人类开发者，而是让 AI 成为一个受控、可审计、能调用 O3DE Editor 的生产团队。人类保留方向、审美和最终审批，MAF/MCP 负责把大量重复、结构化、可验证的生产动作自动化。
## 24. EBus 接口治理补充

工程实现层的模块解耦统一通过 O3DE EBus 契约完成。所有新增或修改的模块 EBus 不能由具体实现 Agent 私自发布，必须进入统一治理流程。

统一规则：

```text
GameplayProgrammerAgent / EditorToolsAgent / ScriptingAgent
  -> 提交 EBus 契约草案
  -> EngineIntegrationAgent 统一审核、登记、发布
  -> 重大跨模块或长期架构接口提交 TechnicalDirectorAgent 审批
  -> 对应实现 Agent 根据已发布契约写 C++ / Editor / Script 暴露
```

职责划分：

| Agent | EBus 相关职责 |
|---|---|
| `GameplayProgrammerAgent` | 提交 Runtime Gameplay RequestBus / NotificationBus 草案并实现已批准接口。 |
| `EditorToolsAgent` | 提交 Editor Bridge / MCP Tool 相关 Editor-only EBus 草案并实现已批准接口。 |
| `ScriptingAgent` | 提交 BehaviorContext、Lua、ScriptCanvas、ScriptEvents 暴露需求。 |
| `EngineIntegrationAgent` | 统一审核命名、AddressPolicy、HandlerPolicy、生命周期、线程限制、模块边界并发布契约。 |
| `TechnicalDirectorAgent` | 审批跨模块、高风险、长期稳定架构接口。 |

新增文档：

`G:/AXX/O3DE/Projects/XXProject/maf/mcp/docs/EBus_Interface_Governance.md`

代码模型：

`G:/AXX/O3DE/Projects/XXProject/maf/code/xxproject_maf/ebus_registry.py`