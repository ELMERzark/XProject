# XXProject MAF 工作流代码

本目录把 `XXProject/maf` 下的游戏开发流程图固化为可运行的 MAF 工作流骨架。外部 MAF 运行在开发侧 Python 3.13；O3DE Editor 内 MCP Server 仍运行在 O3DE Python 3.10，两边不要混用依赖。

## 默认用法

你不需要手动指定 `--chat` 或 `--agent`。直接把原型任务描述交给入口即可：

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "我要做一个第三人称动作原型，玩家能探索小关卡、拾取道具、和敌人战斗"
```

默认会启动自动原型工作流：

1. `ProducerAgent` 读取需求并拆里程碑。
2. 控制层 Agent 继续补齐体验、创意、技术和构建路线。
3. 系统根据任务关键词和 `--depth` 自动选择设计、工程、内容、质量 Agent。
4. 各专业 Agent 产出自己的交付物、依赖、风险和下一步。
5. `ProducerAgent` 汇总成首轮可执行计划。
6. 工作流结束后写入 `XXProject/maf/memory`，下一次运行会自动读取。

所有 MCP/O3DE Editor 操作默认只会进入 `needs approval` 规划状态，不会直接改 Editor 或项目内容。

## 连续需求和记忆

工作流现在带持久记忆。第一次运行：

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "我要做一个第三人称动作原型，玩家能探索小关卡、拾取道具、和敌人战斗"
```

第二次可以直接续做：

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "继续给我加一个背包功能"
```

第二次启动时会自动读取：

- `maf/memory/project_memory.json`：项目级长期记忆，记录每轮任务、最终计划、选中的 Agent。
- `maf/memory/agent_memory/*.md`：Agent 级记忆，记录每个 Agent 之前负责过的输出。

这会要求 Producer、设计、工程、UI、EBus 相关 Agent 先检查和前面道具系统、交互系统、数据结构、EBus 契约是否兼容，再继续拆任务。

临时禁用记忆：

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "重新做一个完全独立的原型" --no-memory
```

查看记忆状态：

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat --memory-status
```

## 常用命令

```bat
# 检查模型配置，不调用模型
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat --check-config

# 查看静态工作流
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat --dry-run

# 查看 31 个 Agent
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat --agents

# 只看某个原型任务会选哪些 Agent，不调用模型
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "原型任务描述" --list-selected

# 输出报告到 markdown
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "原型任务描述" --output G:/AXX/O3DE/Projects/XXProject/maf/mcp/docs/Prototype_Workflow_Report.md

# 调试单 Agent 对话，保留但不是主入口
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat --chat "拆一个任务" --agent ProducerAgent
```

## 工作流深度

```bat
--depth compact   # 控制层 + 关键词命中的少量专业 Agent
--depth standard  # 默认，适合原型拆分
--depth full      # 尽量拉起完整 31 Agent 链路，成本和耗时更高
```


## 代码自动按模块分轮

工作流默认会自动把"写 C++"的工作按 dynamic module 分批，避免单次 prompt 让 LLM 输出截断（这是上一版 GameplayProgrammerAgent 试图一次写 6 个组件失败的根因）。

每轮会做这些事：

```text
1. 推导任务对应的 dynamic modules（已有 13 个，core_loop / combat_skills / ... 等）
2. 跳过 memory 里 codegen_runs.source_modules 已经覆盖的模块
3. 按 phase=M1 → M4 排序，挑前 N 个（默认 N=2）
4. 对每个挑中模块，逐一调用 module.code_agents
   （GameplayProgrammerAgent / EngineIntegrationAgent / ScriptingAgent，按模块定义的列表）
5. 每次只让该 agent 为这一个模块输出 o3de_codegen_spec
   （modules 字段强制等于 [module_id]，files[] ≤ 4 个）
6. 剩下的模块进 deferred，下一轮自动接力
```

调单批模块数量：

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "我要做一个第三人称类魂动作原型..." --codegen-modules-per-run 1
```

默认每轮做 4 个模块（max_tokens=32768 后从 2 提到了 4）。开 1-2 是最稳的（最不容易触发 token 截断或 LLM 内容偏移），开 6+ 需要确认 `--max-agent-runs` 预算够（建议 ≥ 48，已是默认）。

`--list-selected` 不调模型也能看到本轮会挑哪些模块，被跳过哪些：

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "原型任务描述" --list-selected
```

输出示例：

```text
Module codegen plan:
- Picked this run (2 cap):
    core_loop [M1]: Core Loop and Player Verbs
    stats_balance [M1]: Stats, Progression, and Balance
- Deferred to next run:
    combat_skills [M2]: Skill and Combat System
    ...
- Per-module agents this run: GameplayProgrammerAgent, EngineIntegrationAgent
```


## 模型输出 token 预算

每个 agent 的模型调用默认 max_tokens=32768。

DeepSeek v3.x / v4 的 API 接受大数值并自动 clamp 到该模型实际上限（写得高不会报错，只会被服务端按模型能力封顶），所以默认值倾向于"够用"而不是"卡线"。如果用更便宜模型或想压成本：

```dotenv
MAF_AGENT_MAX_TOKENS=8192
```

也可以反方向给 reasoner / 大模型做更大的输出窗口：

```dotenv
MAF_AGENT_MAX_TOKENS=65536
```

### 实现细节：为什么走 client_kwargs

agent-framework 的 `OPTION_TRANSLATIONS` 表会把 `options.max_tokens` 翻译成 `max_completion_tokens`（OpenAI 新一代 reasoning model 的字段名）。**DeepSeek 只认旧字段 `max_tokens`**——所以走 options 路径会被翻译，DeepSeek 收不到、模型走默认 cap。

[prototype_workflow.py:_run_agent](xxproject_maf/prototype_workflow.py) 现在把 max_tokens 通过 `agent.run(prompt, client_kwargs={"max_tokens": ...})` 直接送到 OpenAI Python SDK，绕过翻译，DeepSeek 能拿到原始字段。三层 fallback：

1. 优先 `client_kwargs={"max_tokens": ...}`（绕过翻译）
2. 不支持 client_kwargs 的旧框架 → fallback 到 `options={"max_tokens": ...}`（会被翻译，给 OpenAI / Azure 用）
3. 都不支持 → plain `agent.run(prompt)`（用 provider 默认 cap）

## 报告体量控制

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "原型任务" --output-mode summary
```

- `full`（默认）：完整报告，含所有 agent 原始输出。常 100-500KB，调试 / 审计用。
- `summary`：丢掉 per-agent 输出，只留 run header + module/agent 选择 + 最终 ProducerAgent 总结。典型 1-20KB，分享给项目成员看刚好。

实测：30 个 agent 的 full 报告 161KB → summary 1KB（瘦 **99.3%**）。

记忆系统不受影响——所有 agent 原始输出仍然写进 `maf/memory/project_memory.json` 和 `agent_memory/<Agent>.md`，下一轮 run 仍能读到完整上下文。


## 防死循环和询问深度

工作流必须是有限状态执行，不允许自动无限追问或无限派发 Agent。默认边界：

```bat
--max-agent-runs 48
--ask-depth basic
```

规则：

- `--max-agent-runs` 是本轮模型 Agent 调用硬上限，默认 48。
- 总调用数包含最后一次 `ProducerAgent` 汇总，所以实际可执行 Agent 数约为 `max-agent-runs - 1`。
- 超出预算的 Agent 会显示在 `Skipped by execution cap`，不会继续执行。
- `--ask-depth none`：不提澄清问题，只做保守假设并列风险。
- `--ask-depth basic`：默认，最多 3 个真正阻塞执行的问题。
- `--ask-depth deep`：最多 8 个问题，只适合大需求澄清。
- Agent 不允许为了等待回答递归启动新工作流；本轮输出结束后必须停止。

示例：

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "继续给我加一个背包功能" --ask-depth basic --max-agent-runs 12
```


## 错误 include 自动修补

[o3de_codegen.py](xxproject_maf/o3de_codegen.py) 在 `build_codegen_plan` 阶段会自动 rewrite 一类常见的 agent 失误：

```cpp
// agent 写的（broken）
// Gem/Source/Stats/StaminaComponent.cpp
#include "Stats/StaminaComponent.h"        // ← 从 Gem/Source/Stats 看，这指向 Stats/Stats/StaminaComponent.h，不存在

// 工作流自动 rewrite 成（correct）
#include "StaminaComponent.h"               // ← 同目录基名，能 resolve
```

规则：

1. 只在 `_resolve_local_include` 找不到目标且 `_suggest_include_fix` 给出明确建议时才改
2. rewrite 在 validation 之前发生，所以这类问题不会进 `file_errors`，文件能直接落地
3. 改动会出现在 `Auto Include Rewrites` 段（plan markdown + apply report 都能看到）
4. 仍无法 resolve 的 include 会留在 `file_errors`，对应文件单独 skip

具体到上一轮 e2e：agent 写错 6 个文件里 2 个 cpp 的 include → auto-rewrite 修好 → 6 个全落地，而不是只落 4 个、留 2 个 skip。

## 单模块 prompt 输出体量收紧

[prototype_workflow.py:_module_focused_prompt](xxproject_maf/prototype_workflow.py) 给 GameplayProgrammer / EngineIntegration 的 prompt 现在用硬约束控制输出大小：

```text
1. modules 字段必须等于 [<本模块 ID>]
2. 本次 spec 只能包含 1 对 .h/.cpp（恰好 2 个文件）
3. 单文件 content ≤ 200 行；复杂方法用 stub + // TODO(next-round): expand
4. 优先实现该模块最核心的 1 个 Component；其他 Component 进 validation_notes 等下一轮
5. validation_notes ≤ 5 条；JSON 之外的 markdown ≤ 200 字符
6. 严禁占位符（'...'、'omitted'、'省略' 等）
7. 严禁触及 deferred / other_picked 模块
8. include 路径硬规则：
   - .cpp 引同目录 .h 用 basename："Foo.h"
   - public header 用 "XXProject/Foo.h"
   - 系统/三方库用 <...>
```

为什么这么严：上一轮 core_loop 的 GameplayProgrammer 输出 30K 字符（≈ 12K tokens）被 token 上限截断 → 整个 spec 丢失。现在硬限到 1 对 .h/.cpp + 200 行内，每次 spec 控制在 5-8K 字符以内，留充足 headroom。

不够的部分？下一轮接力：上一轮 deferred 的、本轮没触及的 component 都会出现在 next run 的 picked 列表里。

## Codegen → Build → MCP 二段式（修复"组件没编译就用"的死锁）

之前的死锁：codegen 产出 `SoulsCharacterControllerComponent` → MCP 想把它挂到 Entity 上 → 但 Editor 没重新编译，组件没注册 → MCP 调用失败。同一轮 run 内拿不到"刚生成的组件"。

新流程通过两件事解决：

### B：post-build MCP pass（第二次模型调用）

当 `--editor-mode after-build` 默认 + codegen 应用 + 用户在 build 暂停后输入 `continue`（或显式 `--build-status passed`）：

```text
Phase 1-5: 模型 agent 第一轮（含 LevelDesigner/EditorTools/EnvArt/Lighting 第一次跑）
  ↓
codegen apply 落 .h/.cpp 到 Gem/
  ↓
wait_for_manual_build_if_needed  → 暂停问 continue/failed
  ↓
build_status = "passed"
  ↓
[POST-BUILD] 重新跑 4 个 editor-facing agent:
  LevelDesigner / EditorTools / EnvironmentArt / Lighting
  ↓
  prompt 注入: 现在可挂的组件清单（历史已编译 + 本轮新编译）
  ↓
  agent 输出新的 editor_action_spec (这次允许引用本轮新组件)
  ↓
build_editor_action_plan 用 post-build 输出当首选数据源
```

注意：post-build pass **只在 `--editor-mode after-build` + `build_status==passed`** 时触发。`--editor-mode plan` 不触发（因为没编译，agent 不能用新组件），`--editor-mode off` 也不触发。

### C：codegen 组件清单跨 run 累计

codegen apply 时，[o3de_codegen.py:extract_component_names](xxproject_maf/o3de_codegen.py) 从 `.h/.cpp` 里 regex 提 `AZ_COMPONENT(<ClassName>, ...)` 的类名，写进 `project_memory.json` 的 `codegen_runs[].applied_components`。

下次 run 时 [memory_store.get_applied_components()](xxproject_maf/memory_store.py) 把所有"applied=True"轮次的组件聚合起来——这就是 post-build prompt 里 "**历史已编译进 Editor 的项目自定义组件**"那个清单。

> 这里有个隐含假设：**用户在两次 run 之间确实重新编译了 Editor**。工作流没法验证。文档把这条写进 prompt 里，agent 也假定如此。如果用户跳过编译，下次 MCP 调用会直接失败（被 Editor MCP server 端 `FindComponentTypeIdsByEntityType` 返 type_not_found 兜底）。

### 实际效果对比

| 场景 | 老流程 | 新流程（B+C） |
|---|---|---|
| 同 run 想挂新组件 | agent 听 prompt 不敢挂，MCP plan 永远只有 engine 内置组件 | post-build pass 拿到组件清单，主动挂 SoulsCharacterController 到玩家 Entity |
| 跨 run 接力 | 第二轮 agent 完全不知道前轮编译过什么 | `historical` 字段告诉 agent "PlayerControllerComponent 已经在 build 里了，可以用" |
| 没编译就跑 MCP | agent 错挂新组件，HTTP MCP 调用失败 | post-build pass 不触发；MCP plan 退回保守模式（仅 engine 内置） |

### 命令

```bat
:: 默认就是 B+C 模式（--editor-mode after-build + --codegen-mode ask）
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "原型任务"

:: 自动 yes 应用 codegen，用户在编译完后输入 continue 触发 post-build pass
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "原型任务" --yes

:: 明确告诉工作流"我已经编译过了，直接进 post-build pass"
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "原型任务" --yes --no-build-pause --build-status passed
```

## 续做时的自动接力

每次执行 codegen apply 后，[memory_store.py](xxproject_maf/memory_store.py) 会把这次实现了哪些 module（`source_modules`）写进 `project_memory.json`。下次执行同一个或扩展任务时：

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat "继续给我加战斗系统"
```

工作流会：

```text
1. 读 codegen_runs[].source_modules → 知道 core_loop、stats_balance 已落地
2. 推导新任务的模块列表 → combat_skills、weapons、enemy_ai...
3. 自动跳过已落地的，挑下一批 phase=M2 模块
4. 提示新模块时，每个 module 的 prompt 里会明确："历史已落地模块：core_loop、stats_balance（不要重复实现）"
```

老版本 codegen_runs 没存 `source_modules` 字段也兼容：会从老 report 字符串里 regex 提取"Source modules: x, y, z"那行。

## env 加载

运行前会自动加载 env，顺序如下，已有系统环境变量优先：

1. `--env-file` 指定文件
2. `G:/AXX/O3DE/Projects/XXProject/maf/code/.env`
3. `G:/AXX/O3DE/Projects/XXProject/maf/.env`
4. `G:/AXX/O3DE/Projects/XXProject/.env`

优先使用 DeepSeek：

```dotenv
DEEPSEEK_API_KEY=你的_key
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

OpenAI 只作为 fallback：

```dotenv
OPENAI_API_KEY=你的_key
OPENAI_CHAT_COMPLETION_MODEL=gpt-4o-mini
```

## 代码结构

```text
maf/code/
  README.md
  run_workflow.py
  xxproject_maf/
    __init__.py
    agent_catalog.py
    agent_runtime.py
    client_factory.py
    ebus_registry.py
    env_loader.py
    memory_store.py
    mcp_tools.py
    prototype_workflow.py
    workflows.py
```

## EBus 契约治理

工程实现层的模块间解耦统一通过 O3DE EBus 契约治理：

```text
GameplayProgrammerAgent / EditorToolsAgent / ScriptingAgent
  -> 提交 EBus 契约草案
  -> EngineIntegrationAgent 统一审核、登记、发布
  -> 重大跨模块接口提交 TechnicalDirectorAgent 审批
```

代码模型位于 `xxproject_maf/ebus_registry.py`。自动原型工作流会在工程 Agent 的提示中持续强调这条规则。

## 依赖

MAF 外部运行统一使用：

```text
G:/AXX/O3DE/Projects/XXProject/maf_venv/Scripts/python.exe
```

缺依赖时在外部 Python 3.13 venv 中安装：

```bat
G:/AXX/O3DE/Projects/XXProject/maf_venv/Scripts/python.exe -m pip install -r G:/AXX/O3DE/Projects/XXProject/maf/code/requirements.txt
```