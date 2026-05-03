# V9.3 — developer ergonomics: reload_tools + clean stuck

> 状态：M1-M4 全部完成。Live verified：
> - `xxproject_mcp.reload_tools()` returns `{reloaded: 8, tool_count: 22}`
> - `maf clean stuck` mark TiKDsRL FAILING → VERIFIED + 级联 FJUzXfo 到 VERIFIED
>
> 比 V9.1 / V9.2 小一个量级 (3 文件改、12 测试) ，纯 dev-loop 体验
> 优化。Pain points 全 V9.2 期间真实经历过。

## 0. 这个版本解决什么

V9.x 系列做下来发现两个**反复出现**的开发痛点：

1. **改 Editor 端 mcp tool 代码后 5 行 reload 仪式** —— V8-hybrid /
   V9.1 / V9.2 期间用户至少**4 次**手输：
   ```python
   import importlib
   from xxproject_mcp.tools import entity, scene
   importlib.reload(entity); importlib.reload(scene)
   from xxproject_mcp.registry import _reset_for_tests
   _reset_for_tests()
   ```
   忘 reload 哪个 module / 漏 _reset_for_tests → pump 用旧代码 / 静默 bug

2. **task state 卡 IN_PROGRESS or FAILING** —— `TaskStop` 杀 MAF 太早
   （在 git auto-commit 之后但 mark VERIFIED 之前），entity 真创建了但
   project_state.json 显示 task 还 mid-flight。下次 `maf run` re-run
   同 task → 复制 entity / 增 attempt counter / state 越来越乱。
   V9.2 期间用户**3+ 次**手写 `with store.transaction()` SQL 修

V9.3 落两个一行 helper 把这俩永久解决：

| 痛 | 解 |
|---|---|
| 5 行 reload 仪式 | `xxproject_mcp.reload_tools()` (Editor 端 + 菜单按钮) |
| 手写 SQL 修 stuck task | `maf clean stuck [--dry-run] [--task <id>]` (CLI) |

## 1. `reload_tools()` (M1)

```python
import xxproject_mcp; xxproject_mcp.reload_tools()
# → {'reloaded': 8, 'tool_count': 22}
```

**做什么**（in `Editor/Scripts/xxproject_mcp/__init__.py`）：

1. `importlib.reload` 每个 tool 子模块（meta / entity / component / batch /
   level / prefab / scene）+ `maf_pump` 本身 = 8 个 module
2. `registry._reset_for_tests()` 清掉旧 function refs
3. `maf_pump._ensure_tools_registered()` 重 decorate 拿新 tool

返回 `{reloaded, tool_count}` 让用户一眼看到 registry 真的填回了
（catch "8 个都 reload 但 registry 空" 故障模式）。

**Editor 菜单条目** (M1 顺手加):
```
XXProject → Reload Tool Modules
```
（sort_index 800，跟 MAF group 之间隔一条 separator）

**鸡生蛋**：第一次用要先用 manual 命令 reload package 自己（因为
旧 `__init__.py` 没这个函数）：
```python
import importlib, xxproject_mcp
importlib.reload(xxproject_mcp)
print(xxproject_mcp.reload_tools())
```
之后改 `tools/*.py` 就一行。

## 2. `maf clean stuck` (M2)

```
$ maf clean stuck --dry-run
  [TiKDsRL] WOULD-VERIFY: result TiKDsRL.attempt1.result.json ok=true

dry-run: would verify 1 task(s). Re-run without --dry-run.

$ maf clean stuck
  [TiKDsRL] VERIFIED: result TiKDsRL.attempt1.result.json ok=true

cleaned 1 task(s).
```

**做什么**（in `cli/commands/state_cmds.py::_cmd_clean_stuck`）：

1. 扫所有 task state ∈ {IN_PROGRESS, FAILING}
2. 对每个，找 `mcp_queue/{task_id}.attempt{N}.result.json`（最高 N）
3. 解析 result JSON。如果 `ok=true` → mark task VERIFIED
4. 级联：feature 所有 sibling task 都 VERIFIED 了 → mark feature VERIFIED 也
5. 全部一个 transaction 内做（半路失败不留半状态）

**CLI 参数**：
- `--dry-run` 列出 would-clean 不 mutate
- `--task <id>` 限定一个 task（不在 stuck states 直接 exit 1）
- `--mode json` 机器可读输出 (`{cleaned: [], skipped: [], dry_run: bool}`)

**为什么 HUMAN_GATE 不算 stuck**：HUMAN_GATE 是 escalation 状态——
TaskController 在 max_attempts 后挂的 gate，等人决定。auto-clean
要 human 看过 reasoning 才解。

## 3. 文件 layout

```
Editor/Scripts/xxproject_mcp/
  __init__.py                      ← +reload_tools() shortcut (M1)
  editor_menu.py                   ← +Reload Tool Modules menu entry (M1)
  tests/test_init_shortcuts.py     ← +3 reload_tools tests

maf/code/xxproject_maf/cli/commands/
  state_cmds.py                    ← +clean stuck subcommand (M2)
                                     +_find_latest_result_for_task helper
                                     +_result_says_ok helper
                                     +_cmd_clean_stuck handler

maf/code/tests/
  test_cli.py                      ← +9 clean-stuck CLI tests
```

## 4. 4 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | `reload_tools()` shortcut + Editor menu | +3 | `531507e` |
| M2 | `maf clean stuck` CLI + helpers | +9 | `39b1103` |
| M3 | live verify both | — | (no code change) |
| M4 | 本文档 + memory | — | (本 commit) |

### M3 live verify

`reload_tools` 第一次跑栽 chicken-and-egg（Editor 缓的 `__init__.py`
没新函数），用户先 manual reload package 一次后好。之后：
```
{'reloaded': 8, 'tool_count': 22}
```
完美。22 个 tool = V9.1 加的 scene_query + 原 21。

`maf clean stuck` 跑：
```
[TiKDsRL] VERIFIED: result TiKDsRL.attempt1.result.json ok=true
cleaned 1 task(s).
```
TiKDsRL FAILING(attempts=4) → VERIFIED + 级联 FJUzXfo VERIFIED。
TrG3Rxh 在 HUMAN_GATE(attempts=6) 不动（escalation 不是 stuck，需人
决定）。

## 5. 失败模式 cheat sheet

| 现象 | 在哪修 | 状态 |
|---|---|---|
| Editor cache 旧 `__init__.py` 看不到 reload_tools | manual reload package once `importlib.reload(xxproject_mcp)` | ✓ 文档化 |
| `clean stuck` 漏掉 HUMAN_GATE | 设计如此（escalation 不算 stuck） | ✓ |
| `clean stuck --task <id>` 找不到 | exit 1 + 写 stderr | ✓ |
| 多 attempt result 文件存在 | 用最高 N 那个 | ✓ |
| transaction 半路失败 | 整个 in `with store.transaction()` block | ✓ |

## 6. 这个版本能 / 不能做什么

### ✅ 能做
- 改 Editor mcp tool 代码后 1 行 reload，**永远不要**再手输 5 行
- 任何"task 卡 IN_PROGRESS / FAILING 但磁盘是好的"自动 1 命令清理
- dry-run 模式预览 + JSON 输出给脚本/CI 用

### ❌ 不能做（V9.4+ 候选）
- **`reload_tools` 不重 register 菜单** —— 改 `editor_menu.py` 还是要重启
  Editor 才能看新菜单条目（菜单 register 是 hook 阶段一次性的）
- **`clean stuck` 不查 git** —— 看 result.json 的 `ok` 但不 verify entity
  真在 prefab 里。理论上 result 说 ok 但 git_commit 失败仍可能 stuck
- **HUMAN_GATE 不能 auto-clean** —— 设计如此但有时 escalation 是
  误判（V9.2 TrG3Rxh 6 attempts 全 fail 但其实最后一次磁盘 entity 真
  创建了，只是因为 entity_create 旧 bug 没挂对 parent）。需要 `maf
  clean human-gate --task <id>` 单独路径

## 7. 测试覆盖

```
M1 reload_tools                  +3 tests (Editor 端)
M2 clean stuck CLI               +9 tests (MAF 端 CLI)
全套 pytest:
  Editor                         157 → 160 (+3)
  MAF                            679 → 688 (+9)
```

## 8. 关键 commit

```
531507e  v9.3 M1: reload_tools() shortcut + Editor menu entry
39b1103  v9.3 M2: maf clean stuck CLI — recovery for tasks orphaned by TaskStop
(本)     v9.3 M4: docs/V9_3_dev_ergonomics.md
```

## 9. V9.4 next: `#1 跨 op entity_id 引用` (forward refs in spec)

V9.3 是 dev-loop 体验小补丁。V9.4 回主线 = V9.3 候选 #1：spec
schema v2 加 forward-ref 语法。一个 task 内 op[0] 创父 entity，op[1]
创子且 `parent_id="{{op[0].entity_id}}"`。LLM 一个 task 造完整结构
（spawner + 3 trigger volume）。

预计是中等 work（schema 升级 + pump 端 ref 解析 + 跨进程 sync test +
LLM prompt 教写 forward-ref + live smoke），3-4 小时。
