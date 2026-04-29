# MAF Dynamic GameFeature Workflow

版本描述：

- 项目：XXProject
- 更新时间：2026-04-28
- 目标：把 `run_maf` 从固定 Agent 原型流程升级为动态模块化 GameFeaturePackage 流程。

## 核心边界

Codex 只维护 MAF 工作流、路由、校验、落地器和执行 gate。

游戏相关内容必须由 MAF agent 输出：

- 游戏系统设计
- 数值设计
- 战斗设计
- 背包/道具设计
- Avatar、坐骑、武器、技能、剧情、对话等系统设计
- C++/Lua/ScriptCanvas 等游戏代码规格
- Editor MCP 场景、Entity、Prefab、材质操作规格

外部 orchestrator 不写任何游戏业务代码。

## 动态模块识别

工作流新增 `module_router.py`。

当输入类似：

```bat
maf\run_maf.bat "我要做一个第三人称soullike单机动作游戏"
```

会先推断游戏系统模块，例如：

```text
core_loop
stats_balance
combat_skills
weapons
enemy_ai
inventory_items
avatar_character
level_world
ui_hud
feedback_audio_vfx
save_persistence
```

如果需求提到坐骑、剧情、对话、任务等，会继续追加：

```text
mounts
narrative_dialogue
quest_progress
```

## 模块到 Agent 的映射

每个模块会映射到多类 Agent：

```text
design_agents   负责系统设计、玩法规则、数值、交互文档
code_agents     负责 o3de_codegen_spec、EBus、C++/脚本代码规格
content_agents  负责素材、关卡、美术、音频、VFX、UI 计划
qa_agents       负责验收、测试、自动化、遥测
```

示例：

```text
combat_skills
- design: CombatDesignerAgent, GameplayDesignerAgent, BalanceAgent, SystemDesignerAgent
- code: GameplayProgrammerAgent, EngineIntegrationAgent, ScriptingAgent
- content: VFXAgent, AudioAgent
```

## 执行顺序

强制顺序：

```text
1. 需求输入
2. 动态模块识别
3. 动态 Agent 编排
4. 策划/系统设计输出模块级设计
5. 工程 Agent 统一输出 o3de_codegen_spec
6. codegen 落地 C++/CMake/Module
7. 工作流暂停，等待人工编译 Editor / GameLauncher
8. 用户输入 `continue`，BuildMasterAgent 记录 build passed
9. Editor-facing Agent 输出 editor_action_spec
10. Editor MCP dry-run
11. 人工审批后执行 Editor HTTP MCP
12. 结果写入 memory，下一轮继续
```

原则：

```text
代码先于 Editor MCP。
未编译通过的自定义组件不能被挂到 Entity 上。
Editor 场景/Entity/Prefab 操作默认被 build gate 阻挡。
```

## CLI 默认行为

默认：

```bat
--codegen-mode ask
--editor-mode after-build
--package-mode plan
--build-status not-run
```

含义：

- C++ 代码规格存在时，先询问是否应用。
- Editor MCP 默认等待 build 通过。
- GameFeaturePackage 默认输出。
- 未提供 build 通过状态时，不输出可执行 Editor MCP 计划。
- codegen 应用后会暂停，给用户人工编译 Editor 的机会。

暂停点：

```text
[BUILD 1/1] Codegen has been applied. Manual Editor build gate is now paused.
Manual build status [continue/failed/stop]:
```

用户在另一个终端完成编译后，回到该窗口输入：

```text
continue
```

如果编译失败，输入：

```text
failed
```

此时 Editor MCP 仍会保持 gated。

如果只是想预览 Editor dry-run：

```bat
--editor-mode plan
```

如果已经完成 Editor 编译并想让 MCP 阶段解锁：

```bat
--build-status passed
```

## MCP 进度

MCP 阶段现在会像 Agent 阶段一样打印进度：

```text
[MCP 0/0] gated: waiting for Editor build to pass. build_status=not-run
```

或：

```text
[MCP 1/4] o3de_entity_create by EditorToolsAgent dry_run=True status=planned
[MCP 2/4] o3de_component_add by EditorToolsAgent dry_run=True status=planned
```

当前 MCP 仍然是 dry-run 计划，不直接执行 HTTP Editor 修改。

## 模块覆盖检查

`o3de_codegen_spec` 现在需要带 `modules` 字段：

```json
{
  "o3de_codegen_spec": {
    "modules": ["core_loop", "stats_balance"],
    "files": []
  }
}
```

GameFeaturePackage 会显示哪些动态模块已经有代码规格，哪些模块还缺 codegen 覆盖。

## GameFeaturePackage 阶段

当前 GameFeaturePackage 会输出：

```text
1. Design and Memory Intake
2. C++ Gameplay Slice
3. CMake and Module Registration
4. Build Validation
5. Editor MCP Scene Package
6. Approval and Continuation Gates
```

其中 `Editor MCP Scene Package` 在默认情况下会显示为 gated，直到 build 状态为 passed。

## 后续升级点

下一步应该继续补：

- BuildMasterAgent 的真实构建执行和结果采集
- build passed 后自动解锁 Editor MCP dry-run
- Editor HTTP MCP 的人工审批执行
- 每个模块的独立 GameFeaturePackage 子包
- 模块间依赖检查，例如 weapons 依赖 inventory_items 和 combat_skills
