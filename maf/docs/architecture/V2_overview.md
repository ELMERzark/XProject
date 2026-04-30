# MAF V2 架构总览

> 状态：α 实施期；本文档随 Phase α/β/γ/δ 推进迭代。

## 顶部硬约束（任何实施都必须遵守）

1. [ADR-001] **全流程禁止 `git push`**。所有 commit 仅本地。
2. [ADR-008] **所有落地文件统一 UTF-8 无 BOM + CRLF**。所有写盘走 `tools/files.py::write_file`。
3. [ADR-002] 引擎 / 项目 / venv 路径由 `run_maf.env` 三个 env 变量集中控制。

## 1. 为什么要 V2

V1 是 31 agent 平铺接力 + 一次性 spec apply：
- 抽象层级扁平：所有 agent 同级，没有"上层定方向 / 下层填细节"递归
- 没有反馈闭环：编译错误 / 测试失败 / 运行时崩溃不会喂回任何 agent
- prompt-driven：agent 不能自己读盘 / 跑编译 / 调 Editor
- 一次性 spec apply：写盘后没有"读已有代码 → 增量改 → 跑 → 看结果"循环

结果：颗粒度粗、stub 多、build 跑不了、Module 注册不上 Editor 看不到组件。

V2 用闭环 + 工具用 + 分层 supervisor 解决以上四个根因。

## 2. 五层 agent 架构

```
L0  ProjectDirector       (1 agent + 人)
    └─ feature 队列；用户提需求；接受里程碑
L1  PhaseSupervisor       (3: Feature / Fix / Verify)
    └─ feature → task tree；调度下层
L2  DomainLead            (4: Gameplay / Systems / Content / Tech)
    └─ 按子系统 owner；把 task 派给 specialist
L3  Specialist            (按需实例化，prompt 库 + supervisor 注入 scope)
    └─ ComponentImplementor / EBusDesigner / TestWriter / Refactorer / DocWriter / ...
L4  Verifier              (5: Build / Test / EditorBoot / DesignConsistency / HumanGate)
    └─ 与控制流解耦；任意 agent 都可调
```

L0..L4 都是 microsoft agent-framework 的 agent 实例；上层调下层 = agent 调 agent。
L3 的 prompt 由 `code/prompts/<role>.md` 静态库 + L2 supervisor 注入 task scope 拼接而来（[ADR-006]）。

## 3. 工具栈

按 agent-framework 的 function-call 形态注册，agent 在 prompt 内调。
分组：

### Group A — 文件 / git
`read_file` · `write_file` · `apply_anchored_patch` · `grep` · `glob_files` · `list_dir` · `git_status` · `git_diff` · `git_commit(msg, paths, task_id?)` · `git_log_for_task` · ~~git_push~~（永不实现，[ADR-001]）

### Group B — 构建 / lint
`build_project(target?, profile?)` · `run_python_tests(filter?)` · `static_lint(file?)` · `clang_format_check(file?)`

### Group C — Editor / 运行时
`start_editor(level?, headless_server=True)` · `parse_editor_log(path, since)` · `screenshot_editor` · `mcp_call(tool, args)`

### Group D — 项目状态 / 人交互
`get_feature_queue` · `get_open_issues` · `record_issue` · `update_task_state` · `request_human_gate(task_id, question, evidence_paths)`

## 4. Verify 分层清单（21 项）

| # | 验证场景 | 谁 verify | 工具 / 方式 | 反馈消费方 |
|---|---|---|---|---|
| 1 | C++ 编译能否通过 | 确定性 (BuildVerifier) | `build_project` exit code + stderr | L3 ComponentImplementor |
| 2 | C++ 编译警告分级 | 确定性 + LLM | parse warnings → LLM 判断 | L3 |
| 3 | Python test 能跑通 | 确定性 (TestVerifier) | `run_python_tests` exit code | L3 TestWriter |
| 4 | Python test 断言通过 | 确定性 | exit code | L3 |
| 5 | Editor headless 启动不崩 | 确定性 (EditorBootVerifier) | `start_editor` + log scan | L3 |
| 6 | Editor 启动日志无 ERROR/ASSERT | 确定性扫 + LLM 判 | grep + LLM | L3 |
| 7 | 自定义 Component 能 add 到 entity | 确定性 (MCP) | `mcp_call entity_create` + `component_add` | L3 |
| 8 | EditContext 字段 UI 显示正确 | LLM 截图判 | `screenshot_editor` → LLM judge | L3 / 人 |
| 9 | EBus 签名跨模块一致 | 确定性 (编译 + grep) | 编译期已覆盖 | L3 |
| 10 | clang-format / 命名规范 | 确定性 | `static_lint` / `clang_format_check` | L3 |
| 11 | unused include / 死代码 | 确定性 + LLM | lint + LLM | L3 |
| 12 | design 文档之间逻辑自洽 | LLM (DesignConsistencyVerifier) | LLM 读 design 文档树 | L2 DomainLead |
| 13 | 实现是否覆盖 design 要求 | LLM | LLM 对比 design.md vs .cpp | L2 |
| 14 | 数值平衡是否合理（数字层）| LLM | LLM 模拟 DPS / 战斗时长 | 人（最终拍板）|
| 15 | 玩家手感（命中 / 硬直）| 人 | `request_human_gate` 实玩 | L0 / 人 |
| 16 | 美术 placeholder 是否正确占位 | LLM 截图 + 人 | screenshot + 人 | 人 |
| 17 | 关卡布局合不合 design | LLM (读 prefab JSON 对比) | LLM | 人（疑难时升级）|
| 18 | 性能（帧率 / 内存预算）| 确定性 (profiler) + LLM 解读 | profile tool + LLM 比对 budget | L2 TechLead |
| 19 | 错误处理 / 异常路径完备 | LLM | LLM 静态扫 try/catch | L3 |
| 20 | 安全 / 内存泄漏 | 确定性 (ASan / 静态扫) | 工具 | L3 |
| 21 | 整体里程碑达成 | 人 + LLM 摘要 | LLM 报告 → 人签字 | L0 / 人 |

**升级规则**：任何 LLM verifier 输出"不确定 / 矛盾 / 多解"时自动升级 HumanGate（[ADR-004]）。

## 5. 闭环主循环

```text
while project.has_open_features() or user.has_new_input():
    if user.has_new_input(): project.append_feature(user.new_input())

    feature = project.pick_next_feature()
    task_tree = FeatureSupervisor.decompose(feature)

    for task in task_tree.iter_leaves():
        attempts = 0
        while attempts < 5:                                    # ADR-005
            spec = DomainLead.delegate(task)                   # L2 -> L3
            ApplyLayer.write_to_disk(spec)
            git_commit(f"[maf-task: {task.id} attempt {attempts+1}/5] ...")  # ADR-007

            build = BuildVerifier.run()
            test  = TestVerifier.run()
            boot  = EditorBootVerifier.run()
            git_commit(f"[maf-task: {task.id} attempt {attempts+1} verify-result] ...")
            if not (build.ok and test.ok and boot.ok):
                FixSupervisor.repair(spec, errors=[...])
                attempts += 1
                continue

            design_judge = DesignConsistencyVerifier.run(task, spec)
            if not design_judge.passes:
                DomainLead.refine(spec, design_judge.feedback)
                attempts += 1
                continue

            if task.requires_human_gate:
                HumanGate.request(task, evidence=...)
                wait_for_user_or_timeout()

            project.mark_task_verified(task)
            break

        if attempts >= 5:
            git_commit(f"[maf-task: {task.id} attempt-failed-summary] ...")
            project.escalate_to_human(task, reason="too many failures")
```

`maf run "需求"` 启动循环；`maf add "补充需求"` 中途加 feature 不打断当前。

## 6. Memory v2 schema 摘要

`maf/memory/project_state.json` 是项目状态机；
`maf/memory/agent_traces/` 留每次 agent run 原始 prompt/output 做 audit。

```jsonc
{
  "version": 2,
  "features": [{ "id": "F1", "text": "...", "state": "in_progress", "task_ids": [...] }],
  "tasks": [{ "id": "T1.1", "feature_id": "F1", "state": "verified|...", "attempts": 2, ... }],
  "verify_runs": [{ "id": "V1", "task_id": "T1.1", "kind": "build", "ok": false, ... }],
  "issues": [{ "id": "I1", "source": "...", "severity": "error", "open": true, ... }],
  "human_gate_pending": [{ "id": "G1", "task_id": "T2.3", "question": "...", ... }],
  "component_state": { "PlayerControllerComponent": { ... } },
  "covered_modules": [...]
}
```

写盘走事务 + 文件锁，每个 transaction load → mutate → save。

## 7. 实施分期

- **Phase α** — 工具基础设施 + memory v2 + CLI 骨架（**当前**）
- **Phase β** — Verifier 5 个 agent；不接管控制流，先观察记录
- **Phase γ** — Supervisor 5 层 + 闭环主循环替换控制流
- **Phase δ** — HumanGate 完整交互 + `maf add` 增量需求流

每个 phase 都能独立验证，γ 跑通前 α/β 不会破坏 maf 工具调用基础。

## 8. 目录布局

```
maf/
├── KEY.txt                  # API key（保留，不入 git）
├── README.md                # CLI 入口说明
├── run_maf.bat / .sh        # 启动器
├── run_maf.env.example      # env 模板
├── code/                    # 工作流源码
│   ├── xxproject_maf/       # 主包
│   ├── prompts/             # L3 specialist 人格库（ADR-006）
│   └── tests/               # 单测
├── docs/                    # 给人看的工作流文档
│   ├── architecture/        # 本文档所在地
│   ├── adr/                 # 决策记录
│   └── runbook/             # 用户手册
├── memory/                  # 项目状态机
│   ├── project_state.json
│   └── agent_traces/        # raw prompt/output
├── design/                  # AI 产出的"游戏设计"文档
├── reports/                 # verify run / build / human gate 快照
│   ├── build/<task_id>/<ts>/
│   ├── editor_boot/<task_id>/<ts>/
│   ├── verify/<task_id>/<ts>/
│   └── human_gate/<gate_id>.md
└── mcp/                     # MCP server bridge（按需启用）
```
