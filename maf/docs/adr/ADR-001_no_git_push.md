# ADR-001: 全流程禁止 git push

- **状态**: Accepted (硬约束)
- **日期**: 2026-04-30
- **决策者**: 用户

## 上下文

V2 闭环工作流中，AI agent 会在闭环里频繁自动 commit（按 ADR-007 每 task 一次）。
如果允许 push，意味着 AI 可以把任意中间产物（甚至失败修复链）推送到 remote，
无法人工兜底。即使设白名单 remote，仍存在分支策略 / CI 触发 / 团队协作的连锁
风险。

## 决策

工作流的所有 git 工具**只能本地 commit，禁止任何 push 操作**。
工具签名层不暴露 push API；shell 调用层也不允许 agent 通过 `git_*` 工具
间接执行 push。

## 备选方案

- **方案 A** (被否): 允许 push 到指定白名单 remote 分支。否决理由：仍可能触发 CI，且
  AI 跑飞时无人兜底；用户偏好"AI 写本地，人决定推送"。
- **方案 B** (被否): 加 `--allow-push` flag 由用户启用。否决理由：增加复杂度且容易
  误开。一刀切禁止更安全。
- **方案 C** (采纳): 工具层完全不暴露 push，agent 无可能调用。

## 后果

### 正向

- AI 跑飞最坏情况是本地 commit 链脏，`git reset` 或 `git checkout` 立即恢复。
- 用户对何时 push、push 什么完全可控。

### 负向 / 代价

- AI 不能自动同步多机协作（非当前需求）。

### 不可逆程度

- 极低（去掉禁令只需在 `tools/git.py` 加一个函数）。

## 验证

- `code/xxproject_maf/tools/git.py` 不存在 `def git_push` 或 `def push`。
- 单测扫描：禁止任何 `subprocess` / `Popen` 调用包含 `["git", "push"]` 字面量。
- ADR 在 `V2_overview.md` 顶部约束章节中被引用。

## 相关 ADR

- ADR-007: 每 task 自动 commit（决定了 commit 频率，但不影响 push 禁令）
