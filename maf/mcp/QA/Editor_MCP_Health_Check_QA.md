# Editor MCP Health Check QA

版本描述：

- 项目：XXProject
- 位置：`maf/mcp/QA/Editor_MCP_Health_Check_QA.md`
- 更新时间：2026-04-28
- 适用范围：O3DE Editor 内嵌 Python 3.10 启动的 HTTP MCP server
- 当前结论：`/mcp/health` 已通过 Qt `QTimer` 驱动方式验证可用

## Q1：`http://127.0.0.1:8765/mcp/health` 在浏览器没有反应，正常吗？

不正常。

正常情况下，浏览器或 PowerShell 请求该地址后，应立即返回 health JSON：

```json
{
  "status": "ok",
  "service": "XXProject Editor MCP",
  "python": "O3DE Editor Python 3.10",
  "transport": "http"
}
```

如果浏览器一直转圈、PowerShell 命令一直停住，说明 TCP 可能已经连上，但 Editor 侧 HTTP 请求处理没有返回响应。

## Q2：最先应该怎么判断 MCP server 有没有启动？

先看端口：

```powershell
netstat -ano | Select-String ':8765'
```

如果看到类似：

```text
TCP    127.0.0.1:8765    0.0.0.0:0    LISTENING    <EditorPid>
```

说明 `Editor.exe` 已经监听了 `8765`。

也可以看运行日志：

```powershell
Get-Content G:/AXX/O3DE/Projects/XXProject/maf/mcp/editor_mcp_runtime.log -Tail 120
```

启动成功时应看到：

```text
[XXProject:MCP] HTTP MCP server started at http://127.0.0.1:8765/mcp
```

## Q3：关闭 Editor 后再请求 health 报“无法连接到远程服务器”，有问题吗？

没有问题，这是预期现象。

当前 MCP server 是运行在 `Editor.exe` 内部的 Editor Python 中。关闭 Editor 后，`127.0.0.1:8765` 会一起关闭。

关闭 Editor 后执行：

```powershell
Invoke-RestMethod http://127.0.0.1:8765/mcp/health | ConvertTo-Json
```

如果返回：

```text
Invoke-RestMethod : 无法连接到远程服务器
```

说明端口已经随 Editor 关闭而释放，这是正常的。

## Q4：为什么最早 `ThreadingHTTPServer` 方案会卡住？

最早版本的 server 使用 Python 后台线程执行 `serve_forever()`。

排查现象是：

- `Editor.exe` 已经监听 `127.0.0.1:8765`
- `Test-NetConnection 127.0.0.1 -Port 8765` 成功
- `Invoke-RestMethod` 超时
- `editor_mcp_runtime.log` 没有 `GET /mcp/health`

这说明请求已经连到了 Editor 进程，但 Editor 内嵌 Python 的后台线程没有可靠地处理 HTTP 请求。

结论：不要依赖普通 Python 后台线程长期驱动 Editor 内部 MCP HTTP 服务。

## Q5：为什么 TickBus 方案也不够稳定？

中间版本改为 TickBus 驱动非阻塞 HTTP pump。

日志显示：

```text
[XXProject:MCP] HTTP MCP server pump connected to TickBus via azlmbr.components.TickBusHandler
[XXProject:MCP] HTTP MCP server started at http://127.0.0.1:8765/mcp
```

但请求仍然卡住，且日志没有：

```text
[XXProject:MCP] GET /mcp/health
[XXProject:MCP] HTTP MCP tick handled request 1
```

这说明 Python TickBus handler 虽然连接成功，但在当前 Editor 启动环境下没有实际驱动 socket pump。

结论：TickBus 可以作为 fallback，但不应作为 Editor MCP HTTP server 的首选驱动。

## Q6：最终为什么改用 Qt QTimer？

O3DE Editor 本身运行在 Qt 主事件循环中。Editor 侧 Python 需要和 Editor API、Atom Material API 交互时，更适合通过 Editor 主循环定时处理请求。

最终 server 改为：

1. 优先使用 PySide2 `QtCore.QTimer`
2. 每 20ms 非阻塞检查一次 HTTP socket
3. 每次最多处理少量请求，避免卡住 Editor
4. 如果 Qt 不可用，再 fallback 到 TickBus

成功日志如下：

```text
[XXProject:MCP] HTTP MCP server pump connected to Qt QTimer
[XXProject:MCP] GET /mcp/health
[XXProject:MCP] "GET /mcp/health HTTP/1.1" 200 -
[XXProject:MCP] HTTP MCP tick handled request 1
```

## Q7：当前正确的验证流程是什么？

1. 启动 XXProject Editor。
2. 等 Editor 完成初始化。
3. 在 PowerShell 执行：

```powershell
Invoke-RestMethod http://127.0.0.1:8765/mcp/health | ConvertTo-Json
```

4. 正常结果：

```json
{
  "status": "ok",
  "service": "XXProject Editor MCP",
  "python": "O3DE Editor Python 3.10",
  "transport": "http"
}
```

5. 同时检查日志：

```powershell
Get-Content G:/AXX/O3DE/Projects/XXProject/maf/mcp/editor_mcp_runtime.log -Tail 120
```

应看到：

```text
[XXProject:MCP] HTTP MCP server pump connected to Qt QTimer
[XXProject:MCP] GET /mcp/health
[XXProject:MCP] "GET /mcp/health HTTP/1.1" 200 -
```

## Q8：如果 health 再次失败，该怎么排查？

### 情况 A：无法连接到远程服务器

命令：

```powershell
Invoke-RestMethod http://127.0.0.1:8765/mcp/health | ConvertTo-Json
```

报错：

```text
无法连接到远程服务器
```

排查：

```powershell
netstat -ano | Select-String ':8765'
```

如果没有输出：

- Editor 可能没启动
- `bootstrap.py` 可能没执行
- MCP 配置可能禁用了 server

继续看：

```powershell
Get-Content G:/AXX/O3DE/Projects/XXProject/maf/mcp/editor_mcp_runtime.log -Tail 120
```

### 情况 B：PowerShell 一直卡住

说明 TCP 连接可能建立了，但 HTTP 没返回。

排查端口：

```powershell
netstat -ano | Select-String ':8765'
```

如果看到 `ESTABLISHED`，但日志没有 `GET /mcp/health`，说明 pump 没处理请求。

应检查日志里当前使用的是：

```text
HTTP MCP server pump connected to Qt QTimer
```

如果仍然是：

```text
HTTP MCP server pump connected to TickBus
```

说明 Editor 还在运行旧代码，需要完整关闭 Editor 后重新打开。

### 情况 C：日志出现 QTimer 不可用

如果日志出现：

```text
Qt QTimer pump unavailable: ...
```

说明 Editor Python 环境无法导入或使用 PySide2。

需要确认项目是否具备 QtForPython 运行能力，并检查：

```text
G:/AXX/O3DE/Projects/XXProject/build/windows/bin/profile/QtForPython.Editor.dll
```

## Q9：涉及哪些关键文件？

Editor 自动启动入口：

```text
G:/AXX/O3DE/Projects/XXProject/Editor/Scripts/bootstrap.py
```

Editor 内部 MCP HTTP server：

```text
G:/AXX/O3DE/Projects/XXProject/Editor/Scripts/xxproject_mcp/server.py
```

材质工具处理入口：

```text
G:/AXX/O3DE/Projects/XXProject/Editor/Scripts/xxproject_mcp/material_tools.py
```

MCP 配置：

```text
G:/AXX/O3DE/Projects/XXProject/maf/mcp/editor_mcp_config.json
```

MCP 运行日志：

```text
G:/AXX/O3DE/Projects/XXProject/maf/mcp/editor_mcp_runtime.log
```

## Q10：当前架构结论是什么？

当前 Editor MCP 的健康检查链路为：

```text
外部 PowerShell / MAF Python 3.13
    -> HTTP 127.0.0.1:8765/mcp/health
    -> O3DE Editor.exe
    -> Editor Python 3.10
    -> PySide2 Qt QTimer pump
    -> MCP HTTP handler
    -> 返回 JSON
```

关键原则：

- MAF 外部代码运行在项目 `maf_venv`，使用 Python 3.13。
- Editor MCP server 运行在 O3DE Editor Python 3.10。
- 两边通过 HTTP 解耦，不混用 Python 环境。
- Editor 侧长驻 HTTP 服务优先由 Qt `QTimer` 驱动，不使用普通 Python 后台线程作为主方案。
- 需要操作 Editor API、Atom Material API 的 MCP tool，应在 Editor 侧执行。

