# Editor MCP Server 自动启动说明

## Editor 里运行的 Python 文件

O3DE Editor 启动后会运行项目侧这个文件：

```text
G:/AXX/O3DE/Projects/XXProject/Editor/Scripts/bootstrap.py
```

原因：`EditorPythonBindings` 的 `PythonSystemComponent` 会发现并执行所有 Python 搜索路径下的 `bootstrap.py`。项目路径会被加入搜索，规则是：

```text
<project>/Editor/Scripts/bootstrap.py
```

当前项目 `project.json` 已启用 `EditorPythonBindings`，所以打开 XXProject 的 Editor 时会自动触发这个脚本。

## 放置位置

Editor 侧 MCP Server 代码放在：

```text
XXProject/Editor/Scripts/bootstrap.py
XXProject/Editor/Scripts/xxproject_mcp/server.py
XXProject/Editor/Scripts/xxproject_mcp/material_tools.py
```

这些脚本运行在 O3DE Editor 内置 Python 3.10。不要引用：

```text
XXProject/maf_venv
```

`maf_venv` 是外部 MAF Agent Python 3.13 环境，只负责模型和工作流。

## 配置文件

Editor MCP Server 读取：

```text
XXProject/maf/mcp/editor_mcp_config.json
```

默认配置：

```json
{
  "enabled": true,
  "host": "127.0.0.1",
  "port": 8765,
  "base_path": "/mcp",
  "api_key": "",
  "allow_execute_without_approval": false
}
```

外部 MAF 侧 `.env` 对应：

```dotenv
O3DE_MCP_HTTP_URL=http://127.0.0.1:8765/mcp
O3DE_MCP_HTTP_API_KEY=
```

## 启动流程

```text
打开 O3DE Editor + XXProject
  -> EditorPythonBindings StartPython
  -> 扫描 XXProject/Editor/Scripts
  -> 执行 bootstrap.py
  -> bootstrap.py 启动后台 HTTP server
  -> http://127.0.0.1:8765/mcp/health 可检查状态
```

## 当前 HTTP 端点

```text
GET  /mcp/health
POST /mcp/tools/call
```

当前已接入工具：

```text
o3de_material_set_properties
```

## 材质修改策略

- 路径必须是 `Assets/...`。
- 默认 `target_scope=agent_decides`，对应 Agent 必须基于记忆判断老材质是否合理。
- 先 dry-run。
- `save_asset=True` 必须人工确认。
- 非 dry-run 目前会被阻断或返回 `not_implemented`，直到真正 Atom Material API 写入逻辑确认后再打开。

## 验证

打开 Editor 后，在外部 PowerShell 执行：

```powershell
Invoke-RestMethod http://127.0.0.1:8765/mcp/health
```

或者从 MAF 侧调用 `MCPHttpClientAdapter`。