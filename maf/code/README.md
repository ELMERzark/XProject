# XXProject MAF 游戏开发工作流代码

本目录把 `XXProject/maf` 下两张流程图固化为 MAF 工作流代码骨架：

- `MAF_O3DE_Game_Development_Workflow.png`
- `MAF_O3DE_Agent_Interaction_Flow.png`

当前版本重点是“工作流编排”和“工具风险模型”，不会直接修改 O3DE Editor 或项目内容。真正写入 Editor 的能力后续通过 MCP Tool 接到 Editor Python Bridge / Editor C++ Bridge。

## 文件结构

```text
maf/code/
  README.md
  run_workflow.py
  xxproject_maf/
    __init__.py
    agent_catalog.py
    ebus_registry.py
    mcp_tools.py
    workflows.py
```

## Dry-run

```powershell
python G:/AXX/O3DE/Projects/XXProject/maf/code/run_workflow.py --dry-run
python G:/AXX/O3DE/Projects/XXProject/maf/code/run_workflow.py --agents
python G:/AXX/O3DE/Projects/XXProject/maf/code/run_workflow.py --mermaid
```

## 后续接入点

- `mcp_tools.py`：把 `MCPToolGateway.execute()` 替换为真实 MCP 调用。
- `workflows.py`：给 `create_maf_agents()` 传入真实 MAF ChatClient。
- 第一批建议接入 Tool：项目读取、Editor 状态读取、实体列表、实体创建、组件添加、组件属性设置、关卡保存。
## EBus 契约治理

工程实现层的模块间解耦统一通过 O3DE EBus 契约管理：

```text
GameplayProgrammerAgent / EditorToolsAgent / ScriptingAgent
  -> 提交 EBus 契约草案
  -> EngineIntegrationAgent 统一审核、登记、发布
  -> 重大跨模块接口提交 TechnicalDirectorAgent 审批
```

代码模型位于 `xxproject_maf/ebus_registry.py`。

运行环境注意：

- 外部 MAF 工作流运行在开发侧 Python 3.13。
- O3DE Editor 内 MCP Server 运行在 Editor Python 3.10。
- `maf/code` 可以使用外部 Python；Editor 内脚本必须保持 Python 3.10 兼容。