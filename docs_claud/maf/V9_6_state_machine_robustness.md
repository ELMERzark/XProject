# V9.6 — state machine ruggedization

> 状态：M1+M2+M4+M5 全部完成 (M3 跳过设计上)。零 live bug。Live
> verified：手动 reset TIbUsCD → FAILING(attempts=3)，跑 `maf run` →
> MainLoop 入口自动 print `auto-recovery: marked 1 stranded task(s)
> verified (['TIbUsCD']) cascaded 1 feature(s)`。
> 配套读 V9.3 (`clean stuck` CLI 起点) + V8-hybrid (pump/result file)。

## 0. 这个版本解决什么

V9.x 整个开发期间反复出现同一个状态机故障：

```
TaskController.run_one_task:
  apply.apply()            # spec 写、user pump、result 读、git auto-commit
  ↑↑↑ MAF killed here ↑↑↑
  store.update_task_state(IN_PROGRESS, increment_attempts=True)   # ← never runs
  if outcome.ok:
      store.update_task_state(VERIFIED)                            # ← never runs
```

后果：disk state 完美（entity 创了 + git 提交了），但 project_state.json
里 task 留 IN_PROGRESS 永远。下次 `maf run` 看 IN_PROGRESS → re-run
同 task → 第 N 次也许 BuildVerifier 抽风或别的原因 fail → 5 次后
HUMAN_GATE attempts=5。

这种"虚假 escalation"在 V9.1 / V9.2 / V9.4 / V9.5 都遇到过；用户每次
手写 `with store.transaction()` SQL 修，或用 V9.3 的 `maf clean stuck`
CLI 修。但都需要**手动**触发。

V9.6 修两件事：
1. **TaskController OK 路径合 2 transaction 为 1**（M1）—— window 没了
2. **MainLoop 入口自动 run recovery**（M2）—— 即使有残留 stuck task，
   下次 `maf run` 自动 heal 不需手动

## 1. M1: 单 transaction 状态保存

### Before (V9.5 及之前)

```python
# In run_one_task, after attempt finishes:
self.store.update_task_state(
    task_id,
    TaskState.IN_PROGRESS if outcome.ok else TaskState.FAILING,
    last_error=outcome.failure_summary or None,
    increment_attempts=True,
)

if outcome.ok:
    self.store.update_task_state(task_id, TaskState.VERIFIED)
```

**两个独立 transaction**。如果 MAF 在两者之间被 TaskStop / 进程死掉
→ task = IN_PROGRESS, attempts=1 永久卡住。

### After (V9.6 M1)

```python
final_state = TaskState.VERIFIED if outcome.ok else TaskState.FAILING
self.store.update_task_state(
    task_id,
    final_state,
    last_error=outcome.failure_summary or None,
    increment_attempts=True,
)
```

**一个 transaction**。最终状态 + last_error + 计数器一起原子保存。
之前那次 IN_PROGRESS 标记是冗余的——line 90（loop 之前）已经标过 IN_PROGRESS。

### 为什么前期没人踩到这个

V8-hybrid M6 / V9.1 M4 都跑通了，看起来 OK 路径正常。原因：那时
**没人 TaskStop 杀 MAF**。从 V9.2 M4 开始用户开始多 round 杀 MAF
（3 个 binding bug 反复修），window 才暴露。

## 2. M2: MainLoop 入口自动 recovery

### 共享 helper

V9.3 的 `maf clean stuck` CLI handler 里的核心逻辑（找 stuck task →
match result.json ok=true → mark VERIFIED + cascade feature）抽出
到新模块 `xxproject_maf.tools.recovery`：

```python
from xxproject_maf.tools.recovery import clean_stuck

report = clean_stuck(
    store=store,
    queue_dir=queue_dir,        # default: maf/mcp_queue
    target_task_id=None,        # default: all stuck tasks
    dry_run=False,
)
# report = {
#   "candidates_seen": int,
#   "would_clean": [task_id, ...],
#   "skipped": [{task_id, reason}, ...],
#   "cleaned": [task_id, ...],
#   "features_cascaded": [feat_id, ...],
# }
```

### MainLoop 集成

```python
# In MainLoop.run_until_idle, BEFORE the feature processing loop:
try:
    from ..tools.recovery import clean_stuck as _clean_stuck
    recovered = _clean_stuck(store=self.store)
    if recovered["cleaned"]:
        print(f"[main_loop] auto-recovery: marked {len(recovered['cleaned'])} "
              f"stranded task(s) verified ({recovered['cleaned']})")
        if recovered["features_cascaded"]:
            print(f"[main_loop] auto-recovery: cascaded "
                  f"{len(recovered['features_cascaded'])} feature(s) to verified ...")
except Exception as exc:
    print(f"[main_loop] auto-recovery skipped ({type(exc).__name__}: {exc})")
```

特点：
- **silent when nothing to recover** — 没噪音，只在真 heal 了才 log
- **swallow exceptions** — recovery bug 不能 block 主 loop
- **HUMAN_GATE 不动** — 设计如此，escalation 留人决定（详 §3）

### CLI 仍存在

`maf clean stuck` 命令保留作为 thin wrapper，让用户能：
- dry-run 预览不 mutate
- 限定单个 task
- json 输出给脚本/CI

## 3. 设计决策：为什么 HUMAN_GATE 不 auto-recover

V9.6 candidates 里 M3 是"extend recovery 到 HUMAN_GATE 也 auto-mark"。
**跳过这个**的原因：

- HUMAN_GATE = TaskController 5-attempt loop 全 fail 后 escalate
- "result.json ok=true 但 task FAILING" 是状态机 bug（M1+M2 fix）
- "result.json ok=true 但 task HUMAN_GATE" 是状态机 bug **+** 5 个
  verifier verdict 都 fail —— 第二点表明 verifier 真见到问题了
- 自动扫掉 HUMAN_GATE 等于 silently 忽略 verifier 的判断
- 风险：BuildVerifier 真挂了，但 pump result 是 "scene 改了" ok=true
  仍 auto-mark VERIFIED → 编译错的代码混进 main → 下个 task 撞同
  错误 → ...

留 HUMAN_GATE 给 `maf clean stuck --task <id>` 手动一次性（V9.3 的
CLI 仍工作）。用户**真的**确认是状态机 bug 不是 verifier bug 才动。

## 4. 文件 layout

```
maf/code/xxproject_maf/
  supervisors/task_controller.py    ← M1: 合两个 update_task_state 为一个
  supervisors/main_loop.py          ← M2: run_until_idle 入口跑 recovery
  tools/recovery.py                 ← M2 新增：shared clean_stuck helper
  cli/commands/state_cmds.py        ← M2: CLI 改 thin wrapper around helper

maf/code/tests/
  test_task_controller.py           ← M1 +2 tests (atomicity 验证)
  test_recovery.py                  ← M2 新增 +12 tests
  test_main_loop.py                 ← M2 +4 tests (auto-recovery wiring)
  test_cli.py                       ← M2: 9 既有 clean stuck CLI tests 不变
```

## 5. 4 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | TaskController OK 路径单 transaction | +2 | `d952267` |
| M2 | shared recovery helper + MainLoop auto-run | +16 | `c08f1d3` |
| M3 | (跳过) HUMAN_GATE auto-recovery — 设计风险 | — | — |
| M4 | live verify: TIbUsCD FAILING(3) → auto-VERIFIED + 级联 Fanph1F | — | (no code) |
| M5 | 本文档 + memory | — | (本 commit) |

**零 live bug** —— 都是 MAF 内部状态机修，没碰 binding 形态、没踩
"fake 跟实际不同"的雷。

## 6. M4 端到端证据

```
$ python -c "ProjectStateStore reset TIbUsCD → FAILING attempts=3, Fanph1F → IN_PROGRESS"

$ maf/run_maf.bat run --no-build --no-editor-boot
[main_loop] auto-recovery: marked 1 stranded task(s) verified (['TIbUsCD'])
[main_loop] auto-recovery: cascaded 1 feature(s) to verified (['Fanph1F'])

MainLoop done. features=0 tasks=0 verified=0 blocked=0 elapsed=0.0s
```

注意 `features=0 tasks=0 verified=0 blocked=0` —— recovery 不算
"verified by this run"（它没跑 specialist / pump / verifier，只更新
了 state）。但 task 真 VERIFIED 了 + feature 级联：磁盘上看就是
recovery 起作用了。

## 7. 失败模式 cheat sheet

| 现象 | V9.5 之前 | V9.6 之后 |
|---|---|---|
| TaskStop 杀 MAF 在 git_commit 之后 mark VERIFIED 之前 | 卡 IN_PROGRESS attempts=1，下次 re-run | M1 单 transaction = window 没了 |
| 残留 IN_PROGRESS task with ok=true result.json | 必须手动 `maf clean stuck` | M2: MainLoop 入口自动 |
| 残留 FAILING task with ok=true result.json (V9.x M4 多次踩) | 同上 | 同上 |
| HUMAN_GATE task with ok=true result.json | 手动 `maf clean stuck --task <id>` | 不变（设计如此） |
| Recovery helper 自己崩 | crashed → MAF dies | M2: swallow exception，主 loop 继续 |

## 8. 这个版本能 / 不能做什么

### ✅ 能做
- TaskStop / 进程死掉杀 MAF 不再留 stuck task（M1 + M2 联手）
- "1 task 做 5 步：specialist → spec → pump → git_commit → mark VERIFIED"
  这条链上任何一步死掉，下次 maf run 自动恢复
- 真 escalation (HUMAN_GATE) 仍要人决定 — auto-recovery 不动它

### ❌ 不能做（V9.7+ 候选）
- **HUMAN_GATE auto-recovery** — 设计性跳过 (§3)。如果用户 V9.x dev
  里发现"假 escalation"频率仍高，可以加 `--include-human-gate` flag
- **Backwards-recovery 跨多次 attempt** —— recovery 只看最新 attempt
  的 result.json。如果 attempt 3 有 ok=true 但 attempt 4 的 spec 文件
  存在（spec 写了但没 pump），状态怎么解读？V9.6 用最新 attempt
  result，可能不对
- **Recovery 跟 run 同时进行** —— recovery 在 entry 跑一次。如果 maf
  run 期间又有 task stuck（不该发生但理论可能），下次 entry 才会 heal
- **不修 verifier flapping** —— 如果 BuildVerifier 因为环境问题一会
  pass 一会 fail，task 最终还是会真 escalate。recovery 只补 state-
  machine bug，不补 verifier bug

## 9. 测试覆盖

```
M1 atomic state transition       +2 tests (test_task_controller.py)
M2 recovery helper                +12 tests (test_recovery.py 新增)
M2 MainLoop auto-recovery wiring +4 tests (test_main_loop.py)

MAF suite                         695 → 713 (+18)
```

V9.6 测试不靠 fake 模拟 binding，纯逻辑测试，所以信任度高。

## 10. V9.7 候选

按价值降序：

1. **`component_add` LLM 教学 + live verify** —— V9.5 末尾候选，仍未做。
   让 LLM 写新 entity 的 component 配置（之前都是 `entity_create` only）
2. **Top-N property 智能筛** —— V9.5 Ground 仍 48 行 properties。按
   component type 各挑 5-10 关键 path，让 prompt 紧凑
3. **Recovery 看 spec/result 比 attempt 更智能** —— 现在简单 ok=true 判
   定。可以加 task heuristic："这个 task 的 expected_entity_names 都在
   场景里"也算 recovery 信号
4. **Asset registry query tool** —— `asset_lookup(uuid)` → asset path /
   type / size。让 LLM 拿 UUID 后能验证它是 mesh / texture / 哪种
5. **Snapshot diff 渲染** —— 长 level 完整发太贵。cache 上次发版本 +
   send delta

## 11. 关键 commit

```
d952267  v9.6 M1: TaskController OK path single-transaction state save
c08f1d3  v9.6 M2: shared recovery helper + MainLoop auto-runs on entry
(本)     v9.6 M5: docs/V9_6_state_machine_robustness.md
```

V9.6 是 V9.x 系列**第 6 个** feature pass，**第 2 个零 live bug 的版本**
（V9.3 也是 0）。说明随着代码积累，binding 坑都填了之后，纯 MAF
内部逻辑改动是稳定的。
