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

**每个 attempt 完成后都自动 commit 一次**（不管 verify 是否通过）：

- commit message 格式：`[maf-task: <task_id> attempt <N>/<5>] <一句话摘要>`
- 摘要由 specialist agent 生成，描述本次改了什么 / 修复哪个 verify 失败
- 仅 commit `Gem/`、`Assets/`、`maf/design/`、`maf/memory/`、`maf/reports/`
  下的实际改动；`build/` / `Cache/` / `user/` 等忽略
- 顺序：specialist 改盘 → 自动 commit → 跑 verifier → verifier 也写盘
  （reports/、memory/ ）→ 再 commit verifier 产物（跟前一个 commit 不同
  message：`[maf-task: <task_id> attempt <N> verify-result]`）
- 5 次 attempt 全失败升级 human_gate 时，留一条 summary commit：
  `[maf-task: <task_id> attempt-failed-summary] ...`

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

- 每个 attempt 跑完 → `git log -1` 看到对应 prefix
- `git log --oneline --grep "<task_id>"` 列出全部 attempt
- 单测：mock 一个失败 task，跑到第 5 次升级 → 应该有 5 + 5 + 1 = 11 commits

## 相关 ADR

- ADR-001: 禁 push（commit 仅本地）
- ADR-005: max 5 attempts（决定 commit 上限）
