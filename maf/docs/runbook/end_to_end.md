# MAF V2 端到端跑通指南 (Phase γ.6)

本文档说明如何从一句话需求 → 自动跑闭环 → 看产物 / 失败诊断。
适用于 V2 alpha (γ.6 + 之前所有 phase 落地的状态)。

## 0. 前置 checklist

```bat
:: 引擎 / 项目 / venv 路径都对
dir g:\AXX\O3DE\o3de
dir g:\AXX\O3DE\Projects\XXProject
dir g:\AXX\O3DE\Projects\XXProject\maf_venv\Scripts\python.exe

:: API key 文件存在
type g:\AXX\O3DE\Projects\XXProject\maf\KEY.txt

:: prompt 库不为空
dir g:\AXX\O3DE\Projects\XXProject\maf\code\prompts\*.md
```

[`docs/adr/ADR-002_engine_paths.md`](../adr/ADR-002_engine_paths.md) 描述了路径
约束；如果上面任一项不在应有位置，先把它修好再跑。

## 1. 三种运行模式（先小后大）

### 1.1 `--dry-run` — 不动盘 / 不跑 build / 不调 LLM
最小烟雾测试。验证：CLI 能起、prompt 库能加载、状态机能跑。

```bat
cd g:\AXX\O3DE\Projects\XXProject\maf
run_maf.bat add "做一个 cube 主角"
run_maf.bat run --dry-run --max-attempts 2
```

期望输出：
- `Queued feature F...` (如果用 `run "..."` 内联文本)
- `DRY-RUN MainLoop done. features=1 tasks=... blocked=...`
- 没有 git commit、没有 cmake、没有 Editor 启动
- 因为 dry-run 内的 LLM specialist 仍会真调（除非你也 mock 了）；想完全离线测试用 pytest 套件

### 1.2 受限实跑 — 只跑 build verifier
适合"我想看产物落盘但不想等 Editor 启动"。

```bat
run_maf.bat run --no-editor-boot
```

会：
- 真调 LLM 出 spec
- 写盘 + git commit (本地，永不 push 见 ADR-001)
- 跑 cmake build（每 task 5 attempt）
- 跳过 Editor headless 启动（省 1-3 min/task）

### 1.3 完整闭环 — 推荐
默认就开 build + Editor boot。

```bat
run_maf.bat run "<新需求文本>"
```

输出：
- 每 feature 拆成 N task（FeatureSupervisor LLM 决定）
- 每 task 进 5-attempt 循环：
  1. DomainLead 按 `specialist_role` 选 prompt → LLMSpecialist 出 spec
  2. ApplyLayer 写盘 + `[maf-task: <id> attempt N/M]` commit
  3. BuildVerifier (cmake) → EditorBootVerifier (--server) 串行跑
  4. 任一失败 → 把 errors 喂回下一 attempt 的 prompt
  5. 5 次都失败 → 自动入 `human_gate_pending`（用 `maf gate ...` 处理）

跑完打印一份 task summary 表格 + 按 ID 列出 verified / blocked。

## 2. 端到端跑一遍 (常用流程)

```bat
:: 1. 看现状
run_maf.bat status

:: 2. 喂需求
run_maf.bat add "做一个第三人称 soulslike 单机原型，cube 主角"

:: 3. 起飞 (默认所有 verifier 全开)
run_maf.bat run --max-features-per-run 1

:: 4. 看结果
run_maf.bat status
run_maf.bat task list

:: 5. 出问题了？看 reports
dir g:\AXX\O3DE\Projects\XXProject\maf\reports\specialist
dir g:\AXX\O3DE\Projects\XXProject\maf\reports\build
dir g:\AXX\O3DE\Projects\XXProject\maf\reports\editor_boot
```

## 3. 标志 quick-ref

| flag | 默认 | 用途 |
|---|---|---|
| `<feature_text>` | (空) | 等价于先 `add` 再 `run` |
| `--max-attempts N` | `5` | per-task 重试上限 (ADR-005) |
| `--max-features-per-run N` | 无 | 本次跑几个 feature 就停 |
| `--dry-run` | off | FakeApplyLayer + 跳所有 verifier |
| `--no-build` | off | 跳 cmake (上层 verifier 不跑) |
| `--no-editor-boot` | off | 跳 Editor `--server` 启动 |
| `--with-test` | off | 加 TestVerifier (pytest)，需要项目里有测试 |
| `--max-tokens N` | 4096 | LLM 单次生成上限 |
| `--model NAME` | `deepseek-chat` | LLM 模型名 |
| `--prompts-dir PATH` | `maf/code/prompts/` | 替换 prompt 库路径 |
| `--mode json` | `human` | 输出 JSON (脚本 / 监控用) |

## 4. 看 reports / 排错

每次 verify / specialist 调用都落 `maf/reports/` 一份审计：

```
maf/reports/
├── specialist/<task_id>/<ts>/llm.md        # LLMSpecialist 的 prompt + 响应
├── build/<task_id>/<ts>/full.log           # cmake stdout/stderr
├── editor_boot/<task_id>/<ts>/full.log     # Editor headless 启动 + Editor.log tail
├── verify/<task_id>/<ts>/design.md         # DesignConsistencyVerifier (γ.7 起接)
├── feature_supervisor/<feature_id>/<ts>/decompose.md   # γ.3 的拆分 audit
└── human_gate/<gate_id>.md                 # 待人审 / 已答的 gate
```

时间戳排序，最新一份在最后。每份都是 UTF-8 + CRLF (ADR-008)。

## 5. 5 次 attempt 都失败了怎么办？

按 ADR-005 + ADR-007，task 自动：
1. 进 `TaskState.HUMAN_GATE`
2. 入 `human_gate_pending` 队列，question 含上次失败原因
3. 写一条 `[maf-task: <id> attempt-failed-summary]` git commit
4. `Issue` 表里开一条 ERROR 严重度的条

操作：

```bat
:: 看待人审
run_maf.bat gate list

:: 看具体问题
run_maf.bat gate show <gate_id>

:: 选项 1: 答复 retry，下次 maf run 会重新拆 task 试一次（手动改 task.attempts=0 仍是 TODO）
run_maf.bat gate answer <gate_id> retry

:: 选项 2: 编辑 maf/reports/human_gate/<gate_id>.md，改 ## 用户答复 段
::         然后回写：
run_maf.bat gate sync <gate_id>

:: 选项 3: 跳过这个 task (人手 git revert + 把 task state 改 verified)
git log --grep "[maf-task: <id>"
git revert <sha>
```

## 6. 已知 gap (γ.7+ 处理)

- **DesignConsistencyVerifier 不挂自动**：它需要每 task 知道相关 design 文档 + 代码文件路径，γ.6 没接。手动调用走 β.3 测试套路，看 [`docs/architecture/V2_overview.md`](../architecture/V2_overview.md) §4 #12/#13。
- **HumanGate 不在闭环里强制**：task.requires_human_gate=true 的 task 现在不会自动触发 verifier；只有 5 次失败才走 escalation 入 gate 队列。要手动审就用 `maf gate ...`。
- **`maf gate answer retry` 不会真重置 attempts**：γ.6 实现就是把答复写进 memory；想真重跑需要外部清 task.attempts (待 γ.7 加 `maf task retry <id>` 命令)。
- **Editor 自动化稳定性**：headless `--server` 启动在 Windows 偶尔卡。timeout 默认 300s；如果你的机器跑得慢，加大 `EditorBootVerifier.timeout_sec` (后续可加 CLI flag)。

## 7. 验收：一次成功跑应该看到什么

```text
$ run_maf.bat run "做一个 cube 主角的 WASD 移动" --max-attempts 3 --max-features-per-run 1
Queued feature Fa1b2c3: 做一个 cube 主角的 WASD 移动

MainLoop done. features=1 tasks=2 verified=2 blocked=0 elapsed=68.4s
task_id   state     attempts  blocked_by
--------  --------  --------  ----------
T7xyzAB   verified  1         -
T9pqrCD   verified  2         -
```

跑通时会有：
- `Gem/Source/CoreLoop/PlayerControllerComponent.{h,cpp}` 落盘
- 2 个 `[maf-task: ...] ...` commit
- `maf/reports/specialist/<id>/...` 留 LLM 调用全文
- `maf/reports/build/<id>/...` cmake 输出 OK
- `maf/reports/editor_boot/<id>/...` Editor `Engine initialized` 日志

如果 `blocked > 0`，回到 §5 处理。
