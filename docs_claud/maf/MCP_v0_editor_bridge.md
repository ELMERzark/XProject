# MCP v0 — Editor-side bridge for live scene construction

> 状态：v0 服务端骨架已落地（commit `e9b9b9a` → `9f3a74a`），Editor 内
> selftest 全 3 段过；prefab + level 工具补完（本次）。下一步：wire
> 进 MAF specialist。

> 配套读 [V7_workflow_robustness.md](V7_workflow_robustness.md) — V8
> 候选清单原本就把 MCP 启动列在第 3 条。

## 0. 这一阶段解决的问题

V1-V7 的闭环只能写**源代码**：specialist → apply 层 → cmake → BuildVerifier。
但 O3DE 的 Component 装到 entity 上、entity 摆进场景里、prefab 复用 ——
全发生在 **Editor 运行时**，不是源码层。MAF 没法触达。

α 阶段就有 `tools/mcp.py` 客户端骨架（HTTP wrapper），但**没有 server**。
Editor 端那个 server 这次第一次真正写出来。

## 1. 架构

```
┌────────────── Editor process ────────────────────────────────┐
│                                                              │
│  HTTP listener (daemon thread)  ←── POST /mcp/call ──────    │
│       │                                              ↑       │
│       │  enqueue                                     │       │
│       ↓                                              │       │
│  GLOBAL_DISPATCHER (queue)                           │       │
│       │                                              │       │
│       │  drain_once() each tick                      │       │
│       ↓                                              │       │
│  Editor MAIN thread                                  │       │
│       │                                              │       │
│       │  azlmbr.editor.* / azlmbr.prefab.* /         │       │
│       │  azlmbr.legacy.general / azlmbr.components.*  │       │
│       │                                              │       │
│       └────── result / error ── threading.Event ─────┘       │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

设计核心约束：**`azlmbr.*` 不是线程安全的**。任何 entity / component /
prefab 调用都必须在主线程。listener 线程只把请求 marshal 到队列，
Editor 的 `azlmbr.components.TickBusHandler` 每帧 drain 队列。

## 2. 文件清单

```
Editor/Scripts/xxproject_mcp/
├── __init__.py            top-level shortcuts: start / stop / status / probe / selftest / roundtrip
├── README.md              完整使用 + 架构图 + roadmap
├── server.py              http.server-based listener; broken-pipe swallow
├── dispatch.py            MainThreadDispatcher (queue + 主线程 drain)
├── registry.py            @mcp_tool 装饰器 + 查表
├── bootstrap.py           start_server / stop_server / probe_azlmbr / tick_count_value
├── editor_menu.py         best-effort ActionManager 菜单（坏掉时 fallback 打印手动指令）
├── _azlmbr_shim.py        懒加载 azlmbr，给 pytest 用 fake 替换
├── tools/
│   ├── meta.py            ping / list_tools (inline)
│   ├── entity.py          create / destroy / set_parent / set_transform / find_by_name / list
│   ├── component.py       add / remove / set_property / get_properties / list_types
│   ├── batch.py           batch_run (大规模建图核心)
│   ├── prefab.py          instantiate / create_from_entities / delete_entities  ← v0 末段加
│   └── level.py           info / open / save / create_new                        ← v0 末段加
└── tests/                 72 tests, 全用 fake azlmbr，零 Editor 依赖
```

## 3. 验证过的 azlmbr 绑定（来源在源码里）

我前几轮全猜错了——这次照引擎源码改完。每条都标了反射点：

| 操作 | bus / 模块 | 反射点 |
|---|---|---|
| 创建 entity | `azlmbr.editor.ToolsApplicationRequestBus.CreateNewEntity(parent)` | `ToolsApplication.cpp:360` |
| 创建在指定位置 | `.CreateNewEntityAtPosition(pos, parent)` | `:361` |
| 删除 | `.DeleteEntityById(eid)` | `:365` |
| 查 root | `.GetCurrentLevelEntityId()` | `:362` |
| 设置名字 | `azlmbr.editor.EditorEntityAPIBus.SetName(eid, name)` | `EditorEntityModelComponent.cpp:51` |
| 设置父 | `.SetParent(eid, parent)` | `:52` |
| 查孩子 | `azlmbr.editor.EditorEntityInfoRequestBus.GetChildren(eid)` | `:36` |
| 设置位置 | `azlmbr.components.TransformBus.SetWorldTranslation(eid, vec3)` | `TransformComponent.cpp:810` |
| Component add | `azlmbr.editor.EditorComponentAPIBus.AddComponentsOfType(eid, [type_id])` | (同样 reflected) |
| 实例化 prefab | `azlmbr.prefab.PrefabPublicRequestBus.InstantiatePrefab(file, parent, pos)` | `PrefabPublicRequestHandler.cpp:35` |
| 从 entities 建 prefab | `.CreatePrefabInMemory(eids, file)` | `:34` |
| Open level | `azlmbr.legacy.general.open_level_no_prompt(name)` | `CryEditPy.cpp:408` |
| Save level | `azlmbr.legacy.general.save_level()` | `CryEditDoc.cpp:1534` |
| Create level | `azlmbr.legacy.general.create_level_no_prompt(template, name, res, unit, terrain)` | `CryEditPy.cpp:411` |
| 当前 level 名/路径 | `azlmbr.legacy.general.get_current_level_name() / get_current_level_path()` | `CryEditPy.cpp` |
| Tick handler | `azlmbr.components.TickBusHandler` (factory + add_callback("OnTick", fn)) | C++ binding factory pattern |

**关键陷阱（踩过的雷）**：
- `EditorEntityContextRequestBus` 只反射 `GetEditorEntityContextId` 一个方法到 Python。
  我之前调的 `CreateEditorEntity` / `DestroyEditorEntity` 全是 silent no-op 返回 None
- `EditorEntityInfoRequestBus.GetAllEntities` **不存在** —— 调它会让 Editor 直接段错误崩溃
- `EntityId.IsValid()` 在某些 binding 是 PascalCase 在某些是 `is_valid()`；我们做了 fallback 链
- `EntityId.ToString()` 返回 `"[N]"` 带方括号，wire 层要 strip 干净
- `TickBusHandler` 不是可继承 class 而是 factory + add_callback 模式

## 4. 工具表 (v0 末段)

| family | tool | 主线程？ | 说明 |
|---|---|---|---|
| meta | `ping` / `list_tools` | no | inline，验活 |
| entity | `entity_create` | yes | name 是 SetName 跟创建解耦 |
|        | `entity_destroy` | yes | DeleteEntityById |
|        | `entity_set_parent` / `entity_set_transform` | yes | EditorEntityAPIBus + TransformBus |
|        | `entity_find_by_name` / `entity_list` | yes | 递归 GetChildren，不用 GetAllEntities |
| component | `component_add` / `_remove` / `_set_property` / `_get_properties` / `_list_types` | yes | EditorComponentAPIBus |
| batch | `batch_run` | yes | N op 一次过；nested 拒绝 |
| prefab | `prefab_instantiate` / `_create_from_entities` / `_delete_entities` | yes | azlmbr.prefab.PrefabPublicRequestBus |
| level | `level_info` / `_open` / `_save` / `_create_new` | yes | legacy.general，全用 _no_prompt 变体 |

## 5. 在 Editor 里怎么跑

```python
# 一次性
import xxproject_mcp; print(xxproject_mcp.start())

# 验活（全部 inline）
print(xxproject_mcp.selftest())

# 端到端 round-trip
print(xxproject_mcp.roundtrip())

# 哪天 azlmbr binding 又变了
print(xxproject_mcp.probe())
```

**不会自动启动**——用户要求菜单/手动驱动。`editor_menu.register_menu()`
尝试装菜单，失败时打印 fallback 指令（用户这版 Editor 的 ActionManager
API 没暴露，所以菜单没装上，用 `xxproject_mcp.start()` 即可）。

## 6. 调试中遇到的反常情况 + 修法

| 现象 | 根因 | 修法 |
|---|---|---|
| `'azlmbr' is not a package` | flat extension module，不能 import 子模块 | 改成探属性 `getattr(azlmbr, "tick", None)` |
| `TypeError: cannot create 'builtin_function_or_method' instances` | TickBusHandler 是 factory 不是 class | 先试 subclass，TypeError 时 fallback 用 add_callback |
| `CreateEditorEntity returned None` | bus 上没反射这方法 | 换用 `ToolsApplicationRequestBus.CreateNewEntity` |
| selftest 第三段超时 | Python console 调用阻塞主线程 → OnTick 不触发 → 队列不 drain | selftest 把请求丢 worker 线程，主线程 pump-on-wait 主动 drain |
| `WinError 10053 ConnectionAbortedError` 红色 traceback | 客户端断开时 server 还在 write | server.py 包 try/except 静默吞掉 |
| `entity_id` 带方括号 `"[N]"` round-trip fail | `EntityId.ToString()` 返回带方括号 | `_eid_to_str` strip + `_eid_from_str` 容忍方括号 |
| Editor 直接崩 | 调用了 `GetAllEntities`（不存在的方法） | 删除调用，改递归 GetChildren |

每一条都有 commit + 测试。

## 7. 测试 (72 全过)

| 文件 | 数量 | 覆盖 |
|---|---|---|
| `test_registry.py` | 8 | 装饰器 + 查表 |
| `test_dispatch.py` | 6 | 队列 / drain / 超时 / 异常隔离 |
| `test_server.py` | 11 | 真 HTTP / 错误码 / idempotent start/stop |
| `test_batch.py` | 10 | batch_run 语义 + 嵌套拒绝 |
| `test_entity_tools.py` | 11 | 全部 entity 操作 + hierarchy walk |
| `test_component_tools.py` | 8 | component lifecycle + properties |
| `test_level_tools.py` | 9 | info + open/save/create + entity_create no-level hint |
| `test_prefab_tools.py` | 7 | instantiate / create / delete + Outcome 失败处理 |
| `test_mcp.py` (maf-side client) | 9 | 客户端 HTTP wrapper |

跑法：`PYTHONPATH=Editor/Scripts pytest Editor/Scripts/xxproject_mcp/tests/`

## 8. 接 MAF 的 next step（roadmap）

v0 的 server **完全独立可用**，不依赖 MAF。MAF 接它需要：

1. **新 specialist role**: `level_designer` —— prompt 指导 LLM 用 mcp_call
   建场景、装 component、save level。已有 `level_designer.md` 但内容
   还没 wire 到 MCP。
2. **新 verifier**: `EditorBootVerifier` 增强 —— 跑完一个 task 后用
   `mcp_call("entity_list")` 看场景是否如 spec。
3. **新 tool wrapper**: MAF specialist 通过 `tools/mcp.py` 客户端调 server。
   写一个 `tools/scene.py` 把常用 batch 操作封装成 helper。
4. **liveness check 进 main_loop**: 跑 task 前先 `is_mcp_server_alive`，
   没起就 refuse；起着就允许 level_designer task。

这些是 V8（MCP 接 MAF 闭环）的事，不在本次 commit 范围。

## 9. 关键 commit 时间线

| commit | 说明 |
|---|---|
| `2c2714f` | xxproject_mcp v0: server skeleton |
| `6919b43` | menu 防御性 fallback + top-level shortcuts |
| `4bd4372` | bootstrap 不 fail-fast on tick install + probe() |
| `0a59c33` | TickBusHandler factory pattern + selftest() |
| `5e026e6` | swallow client-disconnect tracebacks |
| `5711ac8` | selftest pump-on-wait 解决 main-thread 死锁 + tick_count() |
| `e9b9b9a` | wire to actual azlmbr surface (TickBusHandler / EditorEntityContextRequestBus 改 ToolsApplicationRequestBus 等) |
| `01be67c` | rewrite entity.py against verified O3DE bindings — 不再瞎猜 |
| `9f3a74a` | strip [N] brackets from EntityId.ToString() round-trip 修复 |
| (本次) | prefab tools + level open/save/create + roundtrip() helper |
