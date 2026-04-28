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


## 防死循环和询问深度

工作流必须是有限状态执行，不允许自动无限追问或无限派发 Agent。默认边界：

```bat
--max-agent-runs 24
--ask-depth basic
```

规则：

- `--max-agent-runs` 是本轮模型 Agent 调用硬上限，默认 24。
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