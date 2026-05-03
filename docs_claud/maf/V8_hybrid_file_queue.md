# V8-hybrid — file-queue MCP integration (V8 redo)

> 状态：M1-M6 全部完成；M6 stress smoke 端到端 PASS（commit `92563a9`）。
> 配套读 [`MCP_v0_editor_bridge.md`](MCP_v0_editor_bridge.md)（v0 server 骨架）+
> 本文最后的 V8 第一版 postmortem。

## 0. 这个版本解决什么

V1-V7 的闭环只能写**源代码**：specialist → apply 层 → cmake → BuildVerifier。
但要在 O3DE Editor **运行时场景**里建 entity / 装 component / 实例化 prefab —
那是 Editor 主线程才能做的事。MCP v0 提供了 server / 工具集，但**没接进 MAF**。

V8 第一次尝试用 HTTP 让 MAF subprocess 跨进程调 Editor 内的 server。
两个结构性问题导致行不通（详见末节 postmortem），整个 V8 被 revert。

V8-hybrid 改换思路：**文件队列 + 用户手动触发 pump**。MAF 写 spec
JSON、poll、读 result JSON；Editor 内一个简单 Python 函数（用户主动从
console / 菜单触发）读 spec、跑 mcp_batch、写 result。绕开了 V8 撞过的
所有 HTTP / threading 问题。

## 1. 总体架构

```
┌──────── MAF subprocess (maf_venv) ────────┐    ┌────── Editor (主线程) ──────┐
│                                           │    │                              │
│ FeatureSupervisor 分解                    │    │                              │
│   ↓                                       │    │                              │
│ LLMSpecialist (subprocess 内调 DeepSeek)  │    │                              │
│   ↓ SpecialistResult.mcp_batch            │    │                              │
│ GitApplyLayer:                            │    │                              │
│  1. build spec_dict + atomic_write_json   │    │                              │
│     → maf/mcp_queue/{tid}.attemptN.spec.json ──►│  用户从 console / 菜单跑:  │
│  2. announce: "⏸ pending Editor pump"     │    │   xxproject_mcp.pump()       │
│  3. poll result.json (5s × max 600s)      │    │   ├─ _ensure_tools_registered│
│                              ◄────────────┼────┤   ├─ 读所有 *.spec.json     │
│  4. parse_result_dict → ApplyResult       │    │   ├─ 每个: 直接 in-proc     │
│  5. git_commit Levels/**/*.prefab         │    │   │   调 entity_create 等   │
│                                           │    │   ├─ level_save             │
│                                           │    │   ├─ self_verify (entity   │
│                                           │    │   │   list 比对预期名字)   │
│                                           │    │   └─ atomic write          │
│                                           │    │      {tid}.attemptN.result  │
│                                           │    │                              │
└───────────────────────────────────────────┘    └──────────────────────────────┘
```

**关键设计决策**：
1. **LLM call 在 MAF subprocess** —— spec 文件直接含最终 mcp_batch（不是任务描述），Editor 端是机械执行
2. **Editor pump 全 in-process** —— 直接 Python 函数调用，零 HTTP，零 daemon thread，零 dispatcher 队列。绕开 V8 撞过的 GIL / TickBus 问题
3. **Self-verify 在 Editor pump 内做** —— 结果写进 result。MAF 端不再 query Editor，只读 result 文件
4. **Atomic write** —— `.tmp` + rename，poller 永不读半写文件
5. **SchemaVersion + 跨进程 sync test** —— MAF 改 schema 必须同步改 Editor pump（cross-test 在 maf_venv 跑两边 import）

## 2. Spec 文件 (`maf/mcp_queue/{task_id}.attempt{N}.spec.json`)

```json
{
  "version": 1,
  "task_id": "T60dZXc",
  "feature_id": "",
  "attempt": 1,
  "max_attempts": 1,
  "specialist_role": "level_designer",
  "summary": "Create 3 M6c test entities in First level",
  "created_at": "2026-05-03T04:43:11.123Z",
  "mcp_batch": [
    {"tool": "entity_create", "args": {"name": "M6c_A", "position": [10, 10, 0]}},
    {"tool": "entity_create", "args": {"name": "M6c_B", "position": [10, 12, 0]}},
    {"tool": "entity_create", "args": {"name": "M6c_C", "position": [12, 10, 0]}}
  ],
  "post_apply": {
    "level_save": true,
    "self_verify": {
      "kind": "entity_names_present",
      "expected_entity_names": ["M6c_A", "M6c_B", "M6c_C"]
    }
  }
}
```

`expected_entity_names` 由 MAF 写 spec 时从 `mcp_batch` 自动抽（list 含重复，重复名次数 = 期望几个）。其他 verify kind 留 V9。

## 3. Result 文件 (`...result.json`)

```json
{
  "version": 1,
  "task_id": "T60dZXc",
  "attempt": 1,
  "spec_file": "T60dZXc.attempt1.spec.json",
  "started_at": "...",
  "completed_at": "...",
  "ok": true,
  "error": null,
  "batch": {"count": 3, "failed_at": null, "results": [...]},
  "level_save": {"attempted": true, "ok": true, "level_name": "First", "error": null},
  "self_verify": {
    "kind": "entity_names_present",
    "ok": true,
    "expected_count": 3, "found_count": 3, "missing": [],
    "scene_snapshot": [...]
  },
  "editor_pid": 25488,
  "xxproject_mcp_version": "0.1.0"
}
```

顶层 `ok = batch.failed_at is None && level_save.ok && self_verify.ok`。失败时 `error` 一句话指向最早失败的子节。

## 4. 文件 layout

```
maf/
  mcp_queue/                                      ← 新增
    .gitignore                                    ← .json 规则注释中（M6 跑通后再打开）
    {task_id}.attempt{N}.spec.json
    {task_id}.attempt{N}.result.json
  code/xxproject_maf/
    tools/scene_spec.py                           ← 新增 (M1)
    supervisors/specialist.py                     ← +mcp_batch field (M3)
    supervisors/llm_specialist.py                 ← +mcp_batch parser (M3)
    supervisors/apply.py                          ← +_apply_mcp_batch_via_file_queue (M3)
    memory/store.py                               ← +PermissionError swallow + stale-lock takeover (M6)
  code/prompts/level_designer.md                  ← 重写为 mcp_batch 输出 (M6)

Editor/Scripts/xxproject_mcp/
  maf_pump.py                                     ← 新增 (M2)
  __init__.py                                     ← +pump() / pump_list() shortcut (M4)
  editor_menu.py                                  ← +菜单项 (M4)

.gitattributes                                    ← *.prefab text eol=lf 防 LF→CRLF (M6)
```

## 5. 7 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | `tools/scene_spec.py` schema 层 | +39 | `7b88b34` |
| M2 | `Editor/Scripts/xxproject_mcp/maf_pump.py` Editor 端 | +25 | `1d8a25d` |
| M3 | `apply.py._apply_mcp_batch_via_file_queue` + LLMSpecialist mcp_batch parser | +13 | `8b1355a` |
| M4 | `__init__.py` `pump() / pump_list()` shortcut + 菜单 hook | +3 | `cd2b853` |
| M5 | `maf/mcp_queue/.gitignore`（注释状态） | — | `e8bc86c` |
| M6 | live Editor smoke | — | (4 修复 + 1 verify commit) |
| M7 | 本文档 | — | (本 commit) |

### M6 的实际 4 个 fix-up

诚实记录：M6 不是一次跑通，每次失败带回一个 bug：

1. **第 1 次跑** — LLM 输出 `files`（C++）而不是 `mcp_batch`，因为 V8 revert 把 prompt 也带回去了 → fix `prompts/level_designer.md` 重新教 mcp_batch 输出（`225026d`）
2. **第 2 次跑** — Editor pump 报"no such tool: entity_create"，registry 是空的，因为用户没 `start()` 过 → fix `maf_pump._ensure_tools_registered()` 自动 reload tool 模块（`d9b3ea1`）
3. **第 3 次跑** — Editor 端 5/5 verified，但 MAF 撞 `PermissionError` on lock-file unlink → fix `store.py` swallow PermissionError（`98db9b9`）
4. **第 4 次跑** — Editor 端 5/5 verified，MAF 撞 stale-lock + reap unlink 又被 AV 锁住 → fix `store.py` PID-overwrite fallback（`c5fedad`）+ `.gitattributes` 处理 .prefab LF→CRLF 错（`816e0a0`）
5. **第 5 次跑** — `verified=1, blocked=0, 62s`，commit `92563a9` 是 MAF 自动 commit 3 个 entity 到 `Levels/First/First.prefab`

## 6. 失败模式 cheat sheet

| 现象 | 在哪修 | 状态 |
|---|---|---|
| LLM 输出 `files` 而不是 `mcp_batch` | `prompts/level_designer.md` 显式教 + 反例 | ✓ |
| pump 报 `no such tool: entity_create` | `_ensure_tools_registered` 检查 registry 空就 reload | ✓ |
| spec 文件版本不匹配 | `parse_spec_dict` raises `SpecParseError` → pump 写 ok=False result | ✓ |
| pump 中某个 op 抛异常 | `_run_batch` 捕获，stop_on_error，写 ok=False result with `failed_at` | ✓ |
| `level_save` 失败 | result 写 `level_save.ok=false` + 错误 | ✓ |
| self_verify 少 entity | result 写 `self_verify.missing=[...]` + ok=false | ✓ |
| MAF poll 超时（用户没点 pump） | 10 min 后 ApplyResult ok=False with "Editor pump timeout" | ✓ |
| Result 文件不可读 / 解析失败 | ApplyResult ok=False with "result file schema invalid" | ✓ |
| Pump crash 中途 | Top-level `BaseException` catch，写 minimal crash result | ✓ |
| Windows AV 锁 lock 文件 | `store.py` swallow PermissionError；stale-lock 走 PID-overwrite fallback | ✓ |
| `.prefab` LF→CRLF 被 git 拒绝 | `.gitattributes` `*.prefab text eol=lf` | ✓ |
| Editor 菜单不出且无报错 | `editor_menu.py` 用 `*PythonRequestBus` + 三阶段 hook（详见 §6.5）；handler 模块级保活 | ✓ |

## 6.5 Editor 顶栏菜单自动安装（M6 后补）

M6 跑通后发现：用户每次重启 Editor 都得手动在 Python Console 跑 `xxproject_mcp.editor_menu.register_menu()` 才能装菜单 —— 不可接受。落地了 O3DE 官方 bootstrap discovery 机制 + 重写菜单注册路径。

**两个要点踩了坑**（commit `4bde81a`）：

1. **API 形态选错**：第一版 `editor_menu.py` 探测 `azlmbr.action.ActionManagerInterface` —— 这个 build 的 `dir(azlmbr.action)` 实际暴露的是 `ActionManagerPythonRequestBus` / `MenuManagerPythonRequestBus`（bus form），没有 Interface form。explore agent 报告里把两者混了，我没核就抄上去 → 静默 bail，菜单不出，console 也没报错（bootstrap 时机早于 console panel 打开，print 看不到）。诊断方式：在 bootstrap 写一个 trace 文件 `user/log/xxproject_bootstrap.trace.log`，dump `dir(azlmbr.action)` 看真实 attrs

2. **必须走三阶段 hook**：菜单注册不能直接调，要 `ActionManagerRegistrationNotificationBusHandler` connect + add_callback 三个阶段
   - `OnMenuRegistrationHook` → `MenuManagerPythonRequestBus.RegisterMenu`
   - `OnActionRegistrationHook` → `ActionManagerPythonRequestBus.RegisterAction`
   - `OnMenuBindingHook` → `AddActionToMenu` / `AddSeparatorToMenu` / `AddMenuToMenuBar`
   - 顺序由 `Code/Framework/AzToolsFramework/.../ActionManagerRegistrationNotificationBus.h` 强制
   - **handler 必须存模块级变量保活**，被 GC 掉 = bus 断连 = hook 不触发 = 看起来"成功"但菜单不出

**入口**：`Editor/Scripts/bootstrap.py`（commit `465da19`）—— O3DE `PythonSystemComponent::ExecuteBootstrapScripts` 在 Editor 启动时自动跑，文件在 python-path stack（`<project>/Editor/Scripts/`）里。`__main__` 守门 + try/except 兜底，照 stock `DccScriptingInterface` gem bootstrap 模式。

## 7. 这个版本能 / 不能做什么

### ✅ 能做
- 一句中文 feature 描述 → LLM 产 mcp_batch → 用户在 Editor 点一下 pump → 真在场景里建出 entity → MAF git_commit 改的 prefab → task verified
- 任意数量 entity（受 LLM token cap 限制；M6 跑过 3 / 5 / 10 量级）
- 失败链路诚实报错（哪个 op fail、哪个 entity 缺、为什么）
- 各 task 自己的 `.spec.json` / `.result.json` 留在 queue，可以审计回溯

### ❌ 不能做（V9 候选）
- **LLM 不知道当前场景** —— spec 写时 LLM 没有"现在场景里有什么"的 context。所以 batch 必须自包含（不能引用现有 entity_id）
- **不自动 pump** —— 用户要 Editor 端主动触发。MAF poll 默认 10 分钟超时。如果用户走开 = 任务超时
- **跨 task entity_id 引用** —— 一个 task 内 op[2] 的 entity_id 不能被 op[5] 引用（请求还没发出去，id 不存在）。父子结构得拆多 task（V7 depends_on）
- **只验 entity 名字存在** —— 不查位置、component、层级。错的 transform / 错的 component 不会被 self_verify 抓到
- **Editor 主动行为时机** —— spec 写到 result 写之间纯靠用户手动。如果 MAF 跑到一半（多 task feature），中间需要 Editor pump，用户要切多次
- **多 attempt 文件命名 OK 但 cleanup 不自动** —— attempt 1 失败、attempt 2 重试，会有 4 个文件留 queue 里。手动清

## 8. 测试覆盖

```
tools/scene_spec      39 unit tests (M1)
maf_pump              26 tests + cross-sync (M2)
apply.py file-queue   +13 tests + LLMSpecialist mcp_batch +6 (M3)
__init__ shortcuts    +3 tests (M4)
全套 pytest           ~746 passed (V7 时 580; V8-hybrid 增 ~166)
```

**关键 cross-sync 测试**（在 `tests/test_pump.py`）：
- `test_schema_version_matches_maf_side` — 两边 SCHEMA_VERSION 必须相等
- `test_maf_built_spec_parseable_by_pump` — MAF 写 spec → pump 能消费
- `test_pump_built_result_parseable_by_maf` — pump 写 result → MAF parse_result_dict 能读

## 9. V8 第一版 postmortem (HTTP 路线为何失败)

V8 commit `725ce00`（已 revert in `6888b7e`）尝试让 MAF subprocess 通过 HTTP 调 Editor 内的 MCP server。结构性问题：

1. **嵌入式 Python daemon 线程被严重饿死** —— 实测：5 秒里 daemon 线程只跑了 2 次循环（正常应 ~50 次）。Editor 嵌的 Python 解释器对主线程偏向严重，daemon 线程只能在零星机会被调度。HTTP listener 是 daemon 线程；外部连接 ESTABLISHED 但 handler 永远不响应。

2. **TickBus 在 Edit Mode 不 fire** —— V8 注册的 `azlmbr.components.TickBusHandler` 在 selftest 里报 `OnTick callbacks: 0`。selftest 之所以"成功"，是因为它**在主线程手动 pump** 队列绕过了 tick。从外部进程的 HTTP 请求没有这个手动 pump，必然超时。

3. **诊断成本高昂** —— 反复让用户跑 console 实验定位根因，其中一次让 Editor 直接崩了（`time.sleep(30)` 在 Console = 主线程冻死）。

V8-hybrid 用文件队列绕开了上面三个问题：
- 不依赖 daemon 线程
- 不依赖 TickBus
- 不依赖跨进程 HTTP

代价：失去全自动化，每个 level_designer task 用户需要主动点一下 pump。

## 10. V9 候选

按价值降序：

1. **LLM 看 scene context** —— spec 写之前先 mcp 查询当前 entity_list / level_info，把结果灌进 LLM prompt。让 LLM 能写"在现有 spawn 旁边加墙"这种相对位置 task
2. **更强 self_verify kind** —— `transform_within_tolerance` / `component_attached` / `parent_match`。让 verify 不只查名字
3. **Editor 自动 pump trigger** —— 如果未来找到稳定的 Edit Mode tick 源（`EditorEvents.OnIdle`?），可以让 Editor 自己周期 pump，去掉用户手动步骤
4. **多 task feature 的 pump 协调** —— 当前 task 1 完成后立即写 task 2 的 spec，需要用户多次点 pump。如果允许 batch 的话用户可以 1 次点处理掉所有 spec
5. **Cleanup automation** —— 处理完的 spec/result 自动移到 `done/` 子目录，避免 queue 堆积
6. **Schema versioning 升级流程** —— SCHEMA_VERSION 从 1 升到 2 时怎么处理 in-flight tasks（用户已经 pump 了 v1 spec，MAF 升级到 v2 reader）

## 11. 关键 commit 时间线

```
6888b7e  Revert "v8: HTTP MCP" (V8 第一版被撤)
7b88b34  v8-hybrid M1: scene_spec schema layer
1d8a25d  v8-hybrid M2: maf_pump.py
8b1355a  v8-hybrid M3: GitApplyLayer routes mcp_batch through file queue
cd2b853  v8-hybrid M4: pump() / pump_list() shortcut + menu hook
e8bc86c  v8-hybrid M5: maf/mcp_queue/ + commented .gitignore
225026d  v8-hybrid: rewrite level_designer prompt to teach mcp_batch
d9b3ea1  v8-hybrid: pump auto-loads tool registry when empty
98db9b9  store: swallow PermissionError on lock-file unlink (Windows AV race)
c5fedad  store: PID-overwrite when stale-lock unlink blocked
816e0a0  .gitattributes: stop git mangling .prefab line endings
92563a9  [maf-task: T60dZXc attempt 1/1] Create 3 M6c test entities  ← 第一次端到端 PASS
76bfdf3  v8-hybrid M7: docs/V8_hybrid_file_queue.md
465da19  v8-hybrid: auto-install XXProject menu via Editor/Scripts/bootstrap.py
4bde81a  v8-hybrid: rewrite menu install on bus + hook API actually exposed (§6.5)
```

13 个 commit 落地 V8-hybrid，其中 4 个是 M6 smoke 暴露的 bug 修复 + 1 个是菜单 install 形态选错（§6.5）—— 不是预先想到的，是真跑 + 真坏 + 真修出来的。
