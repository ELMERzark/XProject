# ADR-007: 每 task 失败修复链都进 git 自动 commit

- **状态**: Accepted
- **日期**: 2026-04-30
- **决策者**: 用户

## 上下文

V2 闭环里单个 task 可能跑 5 次 attempt（见 ADR-005），每次 fixer 改代码、
重新 verify。如果不留 commit 痕迹：
- 用户看不到 AI 怎么改的
- 失败回退只能整体 reset（粗糙）
- audit / 回放不方便

## 决策

**每个 attempt 写盘后都自动 commit 一次**（specialist 真改了 .h/.cpp/.md 时）：

- commit message 格式：`[maf-task: <task_id> attempt <N>/<5>] <一句话摘要>`
- 摘要由 specialist agent 生成，描述本次改了什么 / 修复哪个 verify 失败
- 仅 commit `Gem/`、`Assets/`、`maf/design/` 下的实际改动；
  `build/` / `Cache/` / `user/` / `maf/reports/` 等都不入 git tracked 区
- 顺序：specialist 改盘 → 自动 commit → 跑 verifier → verifier 写 reports/ 与
  memory/agent_traces/ → **如有 git tracked 改动**则 commit 一条
  `[maf-task: <task_id> attempt <N> verify-result] ...`；**没改动就 silent
  skip**（不再产空 commit）
- 5 次 attempt 全失败升级 human_gate 时，**如果当时 working tree 仍有未提交
  改动**才留一条 `[maf-task: <task_id> attempt-failed-summary] ...`；否则
  audit 仍在 ``memory/`` + ``reports/`` 里。

**No empty commits policy**: marker (verify-result / failed-summary) 不再用
``--allow-empty``。`commit_marker` 先调 ``git_status``，没有 modified /
staged / deleted / renamed 改动就直接返回 ``ok=True, commit_sha=None``。
Untracked 文件不算（防止把工作树里的 scratch 文件误带进 audit chain）。

**禁止 push**（ADR-001），所有 commit 只本地。

## 备选方案

- **方案 A** (被否): 一次 task 一个 commit（成功才 commit，失败 reset）。否决：
  失败的中间产物丢失，audit 不到 AI 的"试错过程"。
- **方案 B** (被否): 全部塞进一个 commit 等 task 完成 amend。否决：amend
  容易出错；attempt 之间无回退点。
- **方案 C** (采纳): 每 attempt 一 commit，verifier 产物再追加 commit。

## 后果

### 正向

- `git log --grep "maf-task: <id>"` 能看完整一个 task 的所有尝试
- 任意 attempt 可以 `git revert` / `git reset` 回滚到之前
- pull request review 视角清晰

### 负向

- commit 数量爆炸（一个 13 task 项目 + 平均 2 attempt = ~40 commits）
- log 噪声大，需要靠 `--grep` 过滤
- 工作树必须干净（不能跟用户手改的文件混；如果工作树脏，fixer 应警告 + 让用户先决定）

### 不可逆程度

- 容易调整粒度（合并 / 拆分都是后续优化）

## 验证

- 每个 attempt 跑完 → `git log -1` 看到对应 prefix（如果该 attempt 真有 spec 改动）
- `git log --oneline --grep "<task_id>"` 列出 task 的所有真实写入 commit
- 单测：
  - `tests/test_apply.py::test_git_apply_marker_skips_when_tree_clean`
    验证清空树场景 marker 不产 commit
  - `tests/test_apply.py::test_git_apply_marker_commits_when_real_changes_present`
    验证有 modified tracked file 时 marker 真 commit
  - `tests/test_apply.py::test_git_apply_marker_ignores_untracked_only`
    验证 untracked-only 不会被纳入 audit chain

## 相关 ADR

- ADR-001: 禁 push（commit 仅本地）
- ADR-005: max 5 attempts（决定 commit 上限）
