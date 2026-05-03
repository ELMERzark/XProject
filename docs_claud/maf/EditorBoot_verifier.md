# EditorBoot verifier — marker-file smoke + cpp-gate

> 状态：M1-M4 全部完成 + live smoke 双向通过（commit `e5955a8`）。
> 取代 V2 ADR-003 设计（`--server` flag 不存在于这个 Editor build）。
> 配套读 `V8_hybrid_file_queue.md`（marker file 模式的姊妹应用）。

## 0. 这个版本解决什么

V2-V7 时代 MAF 缺一个核心 verifier：**改完 cpp、build 通过了，但 Editor 启动时崩 / 卡 / gem 不激活**。BuildVerifier 只验编译链接，覆盖不到 ActivateModule / SerializeContext reflection / 动态依赖加载这些 runtime 路径上的 bug。

V2 ADR-003 写过一版 `EditorBootVerifier`，用的是 `Editor.exe --server --rhi=null --autoexec_ide=0`，poll Editor.log 找 `"Engine initialized"` 字符串。**致命问题**：`--server` 和 `--autoexec_ide` 这俩 flag 在当前 Editor build 里**根本不存在**（grep `Code/Editor/CryEdit.cpp:420-455` 全部 flag 一览，只有 `BatchMode / NullRenderer / runpython / runpythontest / autotest_mode / skipWelcomeScreenDialog`）。所以 V7 status 写 "EditorBoot 验证 还没闭环" —— 不是漏 wire，是从根上跑不通。

V2 设计还有第二层问题：log marker 字符串 (`"Engine initialized"`) 跨 O3DE 版本会漂移；Editor.log 编码 / line buffering 不稳；exit code 不可靠（Editor 正常退也常崩）。

**新设计**：复用 V8-hybrid 的 marker file 模式
- Editor 用 `--runpython editor_boot_smoke.py` （真 flag），脚本写一个 JSON marker 到 `user/log/`，写完 `os._exit(0)` 跳过 Editor 的 clean shutdown
- MAF 端 subprocess + 轮询 marker + 6 种失败分类
- 文件信号绕开 stdout / log / exit-code 三个不稳定维度

## 1. 总体架构

```
┌──────── MAF subprocess (maf_venv) ────────┐    ┌────── Editor (headless) ──────┐
│                                           │    │                                │
│ MainLoop.run_until_idle                   │    │                                │
│   ├─ feature 开始：snapshot HEAD ref      │    │                                │
│   ├─ for task in tasks:                   │    │                                │
│   │   └─ TaskController.run_one_task      │    │                                │
│   │       (per-task: build / test)        │    │                                │
│   ├─ 全 task 都 verified 后:              │    │                                │
│   │   └─ feature_end_verifiers:           │    │                                │
│   │       └─ EditorBootVerifier.verify    │    │                                │
│   │           ├─ cpp-gate:                │    │                                │
│   │           │   git diff base..HEAD     │    │                                │
│   │           │   .cpp/.h/.hpp/.inl/      │    │                                │
│   │           │   .cmake/CMakeLists.txt?  │    │                                │
│   │           │   no → SKIPPED ok=true    │    │                                │
│   │           ├─ delete stale marker      │    │                                │
│   │           ├─ pre_run_ts = now         │    │                                │
│   │           ├─ Popen Editor.exe with:   │    │                                │
│   │           │   -BatchMode -NullRenderer│────►│  Editor.exe boot →             │
│   │           │   -autotest_mode          │    │   Python init (RedirectOutput) │
│   │           │   -skipWelcomeScreenDialog│    │   bootstrap.py runs (menu)     │
│   │           │   -rhi=null               │    │   --runpython:                 │
│   │           │   --runpython smoke.py    │    │     editor_boot_smoke.py       │
│   │           │   --project-path X        │    │       ├─ probe gem_loaded:     │
│   │           ├─ poll marker every 0.5s   │    │       │   import xxproject_mcp │
│   │           │   started_at > pre_run_ts │    │       │   _ensure_tools_reg    │
│   │           │   过 fresh-check才认      │    │       │   tool_count > 0?      │
│   │           ├─ 见 marker → parse → 分类 │◄───┤       ├─ atomic write marker  │
│   │           └─ kill subprocess          │    │       └─ os._exit(0)           │
│   │           分类:                        │    │                                │
│   │           - ok  → STARTED              │    │   (Editor 析构链可能崩 0xC0000005, │
│   │           - !ok → GEM_NOT_LOADED       │    │    但 marker 已经写完, 不影响)    │
│   │           - 文件未出 + 进程退 → EARLY_EXIT  │    │                                │
│   │           - 超时未出 → TIMEOUT         │    │                                │
│   │           - JSON 烂 → MARKER_INVALID   │    │                                │
│   │           - exe 缺 → EXE_MISSING       │    │                                │
│   │           - script 缺 → SMOKE_MISSING  │    │                                │
└───────────────────────────────────────────┘    └────────────────────────────────┘
```

**关键设计决策**：

1. **marker 文件 = 唯一信号源**。stdout / Editor.log / exit code 都不算。哪怕 Editor 退出时崩了 (`0xC0000005` 实测中常见)，只要 marker 写完了 ok=True，verifier 就报 PASS
2. **per-feature 触发**（不是 per-task）。一个 9-task feature 只跑一次 boot smoke，省 4-7 分钟
3. **cpp-gate 在 verifier 内**。MainLoop 进 feature 前 snapshot `git rev-parse HEAD`，verifier diff 判定 boot-affecting 文件是否变化。无变化 → SKIPPED + ok=true（节省 30-60s/feature）。git 失败 → fail open（宁可白跑也不漏 regression）
4. **fresh-check on `started_at`**。pre-launch 删 marker 是第一道防线，fresh-check 是第二道。double-defense 防 stale marker 当成本次成功
5. **verifier crash isolation in MainLoop**。verifier 抛异常被吞掉，不挂主循环

## 2. 命令行 flag 完整清单

CryEdit.cpp:420-455 实际识别（不要再编 flag）：

| flag | 类型 | 用途 |
|---|---|---|
| `-BatchMode` | bool | console mode, 抑制 UI 提示 |
| `-NullRenderer` | bool | 不渲染 |
| `-autotest_mode` | bool | 自动化测试模式 |
| `-skipWelcomeScreenDialog` | bool | 抑制欢迎对话框 |
| `--rhi=null` | string | 强制 RHI = null |
| `--runpython <path>` | string | 启动时跑 Python 脚本 |
| `--runpythonargs <args>` | string | 传给 Python 脚本的参数 (M1 没用) |
| `--project-path <path>` | string | 项目根 |
| `--logfile <path>` | string | 自定义 log 文件 (M2 没用，用默认) |

**已知不存在**（曾被 V2 错误使用）：`--server`、`--autoexec_ide`、`--exec`（exec 存在但是 cfg file 不是脚本）。

## 3. Marker file (`<project>/user/log/xxproject_editor_boot_smoke.marker.json`)

```json
{
  "version": 1,
  "marker_format": "editor_boot_smoke/v1",
  "started_at": "2026-05-03T07:50:12.385032Z",
  "completed_at": "2026-05-03T07:50:12.407041Z",
  "ok": true,
  "gem_loaded": true,
  "tool_count": 21,
  "errors": [],
  "editor_pid": 23868,
  "python_executable": "G:\\AXX\\O3DE\\Projects\\XXProject\\build\\windows\\bin\\profile\\Editor.exe"
}
```

`ok` 当前定义 = `gem_loaded` = `len(xxproject_mcp.registry.list_tool_names()) > 0`。意思：bootstrap.py 跑了 + 所有 tool 模块 import 干净。这是"Editor activate 路径走到了 project Python init"的代理证据，**不直接验** C++ Gem 的 component 是否激活——后者要查 SerializeContext，自己一坑（V9 候选）。

## 4. 文件 layout

```
Editor/Scripts/xxproject_mcp/
  editor_boot_smoke.py                    ← 新增 (M1)
  tests/test_editor_boot_smoke.py         ← 新增 (M1) 16 tests

maf/code/xxproject_maf/
  tools/editor.py                         ← 重写 (M2)
                                            run_editor_smoke + classify
  verifiers/editor_boot_verifier.py       ← 重写 (M2 + M3)
                                            +cpp-gate (M3)
  verifiers/base.py                       ← +feature_id/_baseline_ref (M3)
  supervisors/main_loop.py                ← +feature_end_verifiers (M3)
                                            +git baseline snapshot
                                            +crash isolation
  cli/commands/run.py                     ← split per-task / feature-end (M3)

maf/code/tests/
  test_editor.py                          ← 重写 (M2) +6 cpp-gate (M3) 22 tests
  test_editor_boot_verifier.py            ← 重写 (M2) +6 cpp-gate (M3) 21 tests
  test_main_loop.py                       ← +5 feature_end (M3)
```

## 5. 5 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | `editor_boot_smoke.py` Editor 端探针 + marker 写出 + os._exit | +16 | `a0c4f62` |
| M2 | `tools/editor.py::run_editor_smoke` 重写 + `EditorBootVerifier` 重写 | +31 | `b660165` |
| M3 | feature-end wiring + cpp-gate + crash isolation | +11 | `29b6bee` |
| M4 | live smoke：Editor 真启动 + marker 真写出 + verifier 真判 ok | — | `e5955a8` |
| M5 | 本文档 + memory | — | (本 commit) |

### M4 暴露的 bug

第 1 次 live smoke：Editor boot OK，marker 写出 OK，但 `ok=False`：
```
ImportError: attempted relative import with no known parent package
```

`editor_boot_smoke.py` 用了 `from . import registry` 这种相对导入。Editor 用 `--runpython` 是把脚本当**顶层 script** 跑（`__name__ == "__main__"`），**不**当模块——相对导入炸。Unit tests 用 `from xxproject_mcp.editor_boot_smoke import ...` 当模块跑，所以测不到。

修复（commit `e5955a8`）：改成绝对导入 `from xxproject_mcp import registry`。Editor 把 `Editor/Scripts/` 加进 sys.path（`PythonSystemComponent.cpp::DiscoverPythonPaths`），所以绝对形式两边都跑。

第 2 次 live smoke：`ok=True, gem_loaded=True, tool_count=21`，~38s 首次 / ~11s 第二次（AP cache 暖）。

## 6. 失败模式 cheat sheet

| 现象 | 在哪修 | 状态 |
|---|---|---|
| `EXE_MISSING` Editor.exe 不在 build 路径 | 先跑 build verifier / `maf tool build` | ✓ |
| `SMOKE_MISSING` editor_boot_smoke.py 不在 | 项目 setup 错，不是 Editor bug | ✓ |
| `TIMEOUT` Editor 不写 marker | 看 Editor.log tail；可能 init hang / asset 系统挂 | ✓ |
| `MARKER_INVALID` marker JSON 烂 | smoke script bug，看 traceback | ✓ |
| `GEM_NOT_LOADED` marker ok=False | tool 模块 import 失败；marker 里 errors 列表 | ✓ |
| `EARLY_EXIT` 进程退但无 marker | Editor 在 project Python init 之前崩 | ✓ |
| Editor 退出时崩 0xC0000005 但 marker ok | 不修；marker 是 source of truth | ✓ |
| stale marker 被认成功 | pre-launch 删 + `started_at` fresh-check 双保险 | ✓ |
| relative import 在 --runpython 不工作 | smoke script 全用绝对导入 (M4 fix) | ✓ |
| cpp-gate 漏判 boot regression | gate 失败开（fail open），git 错就跑 | ✓ |
| verifier crash 挂 main loop | MainLoop 在 feature_end 调用外吞异常 | ✓ |

## 7. 这个版本能 / 不能做什么

### ✅ 能做
- MAF run 完一个 feature → 自动 git snapshot baseline → cpp-gate → headless Editor boot ~30s → marker 判 ok → 报 PASS / FAIL
- cpp-gate 跳过纯 level / doc / lua-only feature，节省 30-60s/feature
- 6 种失败分类，每种带 actionable hint（"先跑 BuildVerifier" / "看 Editor.log tail" / "smoke script bug"）
- Marker 文件留在 `user/log/` 可以审计回溯
- 失败时 capture Editor.log 末 200 行 + 完整 stdout + 命令行进 `maf/reports/editor_boot/<task>/<ts>/full.log`

### ❌ 不能做（V9 候选）
- **不验 C++ Gem 真激活**——只验 project Python init 跑了。SerializeContext 查我们 reflected component 类是更硬的证据但需要研究 azlmbr API
- **不验 MaterialCanvas / Atom 等子系统活着**——boot smoke 只问 "Editor 起来没崩"
- **没有渐进 boot 检查**——一次跑到底，要么过要么不过。中间慢 / 卡哪步看不到
- **不抓 warning / non-fatal log error**——marker ok=True 就 ok，log 里 [Error] 行只在 fail 时当 artifact，不当信号
- **依赖手动 `--no-editor-boot` 关闭**——没有 per-feature 级别的"我知道这个 feature 不需要 boot"标记

## 8. 测试覆盖

```
M1 editor_boot_smoke.py        16 unit tests (schema / probe / atomic write)
M2 tools/editor.py             16 unit tests (parse_log / 6 failure classifications via fake editor batch)
M2 EditorBootVerifier          15 unit tests (failure mapping / issue creation)
M3 cpp-gate                     6 unit tests (skip / run / fail-open / disable / records)
M3 MainLoop feature_end         5 unit tests (run / skip-on-block / baseline / crash isolation)
全套 pytest                     642 passed (M2 起 631 → M3 642)
```

## 9. V2 ADR-003 第一版 postmortem

V2 写的 `tools/editor.py::start_editor` (412 行) + `EditorBootVerifier` (234 行) 路径：

1. **`--server` flag 不存在** —— grep `Code/Editor/CryEdit.cpp:420-455` 全部 bool/string flag 一览，没有 `--server` 也没有 `--autoexec_ide`。Editor 收到 `--server` 要么 ignore 要么 error，永远不 headless

2. **log marker 选对了但脆弱** —— `"Engine initialized"` 在当前 Editor.log 里能找到（line 83 `Engine initialized, took 10.38s.`）。但跨 O3DE 版本没保证；编码错误 / line buffering 也会让字符串 match 漂移

3. **没 live smoke 关账** —— V7 status 写 "还没闭环"，准确说是"流程在 BuildVerifier ok 后就让 EditorBootVerifier 跑，但跑就 fail timeout"，永远不 verify

V8-hybrid（marker file 模式）解决了 1+2+3：
- 不依赖 flag 探测 / log scraping
- 依赖一个真存在的 flag (`--runpython`) + 一个真存在的 binding (Python writes JSON file)
- 验证靠 file presence + JSON parse，不靠字符串 match

代价：需要一个 Editor 端的 Python smoke script（多一个 artifact）+ Editor 端 / MAF 端 schema sync（cross-process import 不行，硬编码 + sync 测试）

## 10. V9 候选

按价值降序：

1. **C++ Gem activate 真验证** —— marker 里加 `cpp_gem_activated: bool`，通过 `azlmbr.editor.EditorComponentAPIBus / SerializeContext` 查我们某个 component class 是否注册。可以抓 reflection 注册失败 / Activate 抛异常等当前 GEM_NOT_LOADED 漏判的 case

2. **`--logfile` override 给独立 log 文件** —— 现在 Editor.log 是项目共用，多个 boot 来回写同一文件，artifact 隔离差。换成 `--logfile maf/reports/editor_boot/<task>/<ts>/Editor.log` 可以一份一份独立保存

3. **runpythonargs 传 baseline_ref / task_id** —— smoke script 当前从 `default_marker_path()` 计算路径。如果 MAF 想 per-run 独立 marker 文件名（避免理论上的 race），可以通过 `--runpythonargs` 传一个 run_id

4. **per-task 模式作为可选** —— 当前是 per-feature。如果用户想精确定位是哪个 task 引入崩溃，加 `--editor-boot-per-task` flag 切回老 per-task 行为

5. **关心 Editor 退出时的 0xC0000005** —— 现在每次都崩，marker 是对的所以 verify 没事，但 Windows event log 会一直累积 crash dump。可以让 smoke 在 `os._exit` 前显式 dispose 几个已知的 azlmbr 资源，看能不能让 Editor 干净退

6. **Cleanup automation for marker file** —— 当前每次 run 留一份 marker，跨多次 run 的对比要靠时间戳。可以让 verifier 把每次的 marker 也存到 `maf/reports/editor_boot/<task>/<ts>/marker.json` 留 audit

## 11. 关键 commit 时间线

```
a0c4f62  editor-boot M1: editor_boot_smoke.py + 16 tests
b660165  editor-boot M2: replace --server design with --runpython + marker file
29b6bee  editor-boot M3: wire EditorBootVerifier as feature-end + cpp-gate
e5955a8  editor-boot: switch smoke probe to absolute imports (M4 live-run fix)
```

5 个 commit 落地 EditorBoot verifier，1 个 fix-up（绝对导入）由 M4 live smoke 暴露——单测因为 import 上下文不同没抓到。再次验证 V8-hybrid 教训：**unit test 通过 ≠ 真环境通过，每个新通路必须有一次 live smoke 收口**。
