# ADR-005: 单 task 最大重试次数 = 5

- **状态**: Accepted
- **日期**: 2026-04-30
- **决策者**: 用户

## 上下文

V2 闭环里，单个 task 失败时 FixSupervisor 会自动改代码重试。如果不设上限，
LLM 在错的方向上反复修改，会无限烧 token、且越改越偏。

## 决策

`MAX_ATTEMPTS_PER_TASK = 5`。
- 5 次以内 verify 通过 → task 标记 verified。
- 5 次仍失败 → task 自动升级 `human_gate`，把所有 attempts 的 trace + 最终
  error 摘要打包给用户，等用户决定（修方向、跳过、回退、降级）。

每次 attempt 算一次失败 verify run；attempts 字段在 memory 持久化。

## 备选方案

- **3**: 可能误杀（前 3 次都是同一个 include 缺失，第 4 次能 fix 但被截断）
- **5**: **采纳**（折中：足够给 LLM 自我修正空间，又不至于跑飞）
- **10**: 跑飞风险大，token 成本翻倍

## 后果

### 正向

- 死循环明确截断，user 不需要监工。
- 升级到 human_gate 让用户主导，避免"AI 越改越错"。

### 负向

- 偶尔 5 次内修不好但人 review 后说"再来一次就能过" → 只需 `maf task retry <id>`
  把 attempts 清零即可（CLI 工具兜底）。

### 不可逆程度

- 极低（改常量）

## 验证

- 单测：mock 一个总失败的 verifier，跑到第 5 次后看 task.state==human_gate。
- task.attempts 字段在 5 次内单调递增，第 5 次失败后不再增加。

## 相关 ADR

- ADR-004: HumanGate 接收升级
- ADR-007: 每 attempt 都有 commit，便于 revert
