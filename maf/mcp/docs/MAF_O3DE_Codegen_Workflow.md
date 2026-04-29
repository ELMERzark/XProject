# MAF O3DE Codegen Workflow

版本描述：

- 项目：XXProject
- 更新时间：2026-04-28
- 适用范围：`maf/run_maf.bat`、`maf/run_maf.sh`
- 目标：让 MAF agent 的工作流输出驱动分阶段 GameFeaturePackage，包括 O3DE C++ 代码生成、Editor MCP dry-run 计划、构建验证计划和后续审批门。

## 核心原则

当前规则已经改为：

```text
用户需求 -> MAF 多 Agent 分析 -> Agent 输出结构化 spec -> 工作流校验 -> GameFeaturePackage -> 人工确认 -> 写入代码或形成 Editor dry-run 计划
```

工作流不会再因为“第三人称、动作、拾取、敌人、背包”等关键词自动生成固定 C++ 文件。  
所有 C++ 文件、TypeId、CMake 项、Module 注册项都必须来自 agent 明确输出的 `o3de_codegen_spec`。

Editor 里的场景、Entity、组件挂载、Prefab、材质、灯光、关卡 blockout 等操作也必须来自 `editor_action_spec`。当前阶段只形成 dry-run 计划，不直接修改 Editor。

如果本轮 agent 只输出设计文档，没有输出 `o3de_codegen_spec`，codegen 阶段会报告：

```text
No O3DE codegen spec found
```

并且不会修改任何项目代码。

## 运行方式

Windows：

```bat
maf\run_maf.bat "我要做一个第三人称动作原型"
```

Ubuntu：

```bash
./maf/run_maf.sh "我要做一个第三人称动作原型"
```

默认 `--codegen-mode ask`，会在发现有效 `o3de_codegen_spec` 后先打印计划，再询问是否写入 `XXProject/Gem`。

默认 `--editor-mode after-build`，Editor MCP 场景/Entity/Prefab 阶段会等待代码生成和 Editor 编译通过。

默认 `--package-mode plan`，会把本轮产物组织为一个分阶段 GameFeaturePackage。

当用户确认应用 codegen 后，工作流会暂停，等待用户手动编译 Editor。编译成功后在同一窗口输入：

```text
continue
```

然后才会继续后续 MCP gate。

## GameFeaturePackage

GameFeaturePackage 是 `run_maf` 当前的主执行包。它不是单个文件，而是一次游戏功能开发的阶段化结果。

默认阶段：

```text
1. Design and Memory Intake
2. C++ Gameplay Slice
3. CMake and Module Registration
4. Build Validation
5. Editor MCP Scene Package
6. Approval and Continuation Gates
```

每个阶段都会标记状态：

```text
completed  已完成
ready      已准备好，等待确认或应用
applied    已应用
planned    已规划，尚未执行
dry_run    只生成 dry-run 计划
waiting    缺少必要结构化 spec
skipped    本轮被参数关闭
```

这就是为什么一次 soullike 需求不会马上变成完整游戏：完整游戏会拆成多轮 package。

推荐拆分：

```text
M1: 可移动主角 + 灰盒训练场 + 摄像机
M2: 攻击、生命、受击反馈
M3: 敌人、简单 AI、锁定/距离判断
M4: 关卡扩展、道具、存档、UI
M5: 构建验证、QA、性能和自动化测试
```

如果本轮只看到几个 C++ 文件，说明本轮只完成了某个阶段的 Gameplay Slice。后续需要继续运行 workflow，让记忆接上上一轮结果。

## Codegen Mode

```bat
--codegen-mode off
```

只跑 MAF agent 和 memory，不解析或应用 C++ 代码生成规格。

```bat
--codegen-mode plan
```

解析 agent 输出中的 `o3de_codegen_spec` 并打印计划，但不写文件。

```bat
--codegen-mode ask
```

默认模式。打印计划后等待人工确认。

```bat
--codegen-mode apply
```

不询问，直接应用有效代码生成计划。

也可以使用：

```bat
--yes
```

等价于本轮使用 `--codegen-mode apply`。

## Package Mode

```bat
--package-mode off
```

不输出 GameFeaturePackage，只保留原始 agent 报告、codegen 计划和 Editor dry-run 计划。

```bat
--package-mode plan
```

默认模式。输出分阶段 GameFeaturePackage，并写入长期记忆。

## Agent 输出格式

需要 C++ 代码时，`GameplayProgrammerAgent` 和 `EngineIntegrationAgent` 必须输出类似下面的 JSON：

```json
{
  "o3de_codegen_spec": {
    "version": 1,
    "summary": "添加一个示例 gameplay 组件。",
    "source_agents": ["GameplayProgrammerAgent", "EngineIntegrationAgent"],
    "modules": ["core_loop"],
    "type_ids": [
      {"name": "ExampleComponentTypeId", "value": "{AUTO_UUID}"}
    ],
    "files": [
      {
        "path": "Gem/Source/Gameplay/ExampleComponent.h",
        "content": "完整头文件内容"
      },
      {
        "path": "Gem/Source/Gameplay/ExampleComponent.cpp",
        "content": "完整 cpp 文件内容"
      }
    ],
    "cmake_entries": [
      "Source/Gameplay/ExampleComponent.h",
      "Source/Gameplay/ExampleComponent.cpp"
    ],
    "module_includes": [
      "#include \"Gameplay/ExampleComponent.h\""
    ],
    "module_descriptors": [
      "ExampleComponent::CreateDescriptor()"
    ],
    "validation_notes": [
      "说明该代码如何兼容已有记忆、道具系统、背包系统和 EBus 契约。"
    ]
  }
}
```

需要操作 Editor 时，`LevelDesignerAgent`、`EditorToolsAgent`、`EnvironmentArtAgent`、`LightingAgent` 必须输出类似下面的 JSON：

```json
{
  "editor_action_spec": {
    "version": 1,
    "summary": "生成第一版灰盒关卡。",
    "source_agents": ["LevelDesignerAgent", "EditorToolsAgent"],
    "actions": [
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_level_blockout_generate",
        "dry_run": true,
        "reason": "先创建可跑通第三人称动作原型的小关卡结构。",
        "arguments": {
          "level": "Prototype_Level",
          "style": "graybox",
          "asset_path_policy": "Assets/..."
        }
      }
    ],
    "validation_notes": [
      "该操作只生成 dry-run 计划，保存关卡需要人工确认。"
    ]
  }
}
```

## 落地规则

工作流会做这些事：

- 只允许写入 `Gem/Include` 和 `Gem/Source`。
- 拒绝包含 `..`、绝对路径、`build`、`Cache`、`user`、`.git`、`3rdParty` 的路径。
- `type_ids` 中的 `{AUTO_UUID}` 会在应用时替换为新的 UUID。
- 新文件不会覆盖已有文件，已有文件会被列入 skipped。
- `cmake_entries` 会写入 `Gem/xxproject_files.cmake`。
- `module_includes` 和 `module_descriptors` 会写入 `Gem/Source/XXProjectModule.cpp`。
- 所有写入文件使用 UTF-8 + CRLF。

## Codegen include preflight

Workflow now validates generated local `#include "..."` paths before applying files.

Typical blocked case:

```cpp
// Gem/Source/Gameplay/PlayerControllerComponent.cpp
#include "Gameplay/PlayerControllerComponent.h"
```

If the generated header is actually:

```text
Gem/Source/Gameplay/PlayerControllerComponent.h
```

then the `.cpp` should include:

```cpp
#include "PlayerControllerComponent.h"
```

For public headers under `Gem/Include/XXProject/...`, use:

```cpp
#include "XXProject/..."
```

When this check fails, `apply` is blocked and GameFeaturePackage marks the C++ stage as `blocked`; `GameplayProgrammerAgent` / `EngineIntegrationAgent` must emit a corrected `o3de_codegen_spec`.

## Editor MCP 规则

`editor_action_spec` 会在 build gate 通过后被解析为 MCP dry-run 计划：

- 只接受已登记的 MCP 工具名。
- 即使 agent 写了 `dry_run: false`，当前 workflow 也会强制改为 dry-run。
- 高风险或批量操作会显示风险等级和审批策略。
- 默认 `after-build` 模式下，未提供 `--build-status passed` 时不会输出可执行 Editor MCP 计划。
- MCP 阶段会打印 `[MCP x/y]` 进度，明确当前是 gated、无 spec、还是 dry-run planned。
- 当前阶段不直接调用 HTTP MCP 执行 Editor 修改。
- 后续接入执行时仍然需要 dry-run 报告和人工确认。

常用工具：

```text
o3de_entity_create
o3de_entity_rename
o3de_component_add
o3de_component_set_property
o3de_prefab_create
o3de_level_save
o3de_level_blockout_generate
o3de_encounter_place
o3de_lighting_setup
o3de_material_set_properties
o3de_asset_import_plan
o3de_scriptcanvas_generate
```

## EBus 治理

EBus 接口仍然由 `EngineIntegrationAgent` 统一发布或审核。

推荐分工：

- `GameplayProgrammerAgent`：提出组件实现、调用点、数据结构和局部 EBus 需求。
- `EngineIntegrationAgent`：确认 EBus 契约、AddressPolicy、HandlerPolicy、TypeId、模块边界和是否应该公开到 `Gem/Include`。
- `TechnicalDirectorAgent`：审核跨模块、跨 Gem 或高风险接口。

## 记忆规则

代码生成计划和应用结果会写入：

```text
maf/memory/project_memory.json
maf/memory/agent_memory/GameplayProgrammerAgent.md
maf/memory/agent_memory/EngineIntegrationAgent.md
maf/memory/agent_memory/BuildMasterAgent.md
```

这样后续继续说“加背包功能”“扩展道具系统”时，关键 agent 能看到前面已经生成或计划生成的工程结构，不会把新需求当成孤立项目。

## 当前边界

当前 codegen 层只负责 C++ 工程文件生成和注册，不自动编译。

当前 Editor MCP 层只负责 dry-run 计划，不直接保存关卡或资产。真正执行 Editor HTTP MCP 调用会作为下一阶段接入。
