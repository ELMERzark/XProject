# ADR-004: HumanGate 最简实现 (CLI + 文件等回填)

- **状态**: Accepted
- **日期**: 2026-04-30
- **决策者**: 用户

## 上下文

V2 闭环工作流中，部分 verify 项（手感、美术 placeholder、里程碑总结）必须
由人介入裁决。需要一种"agent 把问题挂出来 → 用户回复 → agent 继续"的同步
机制。Web UI / Slack / 邮件都太重，目标是先跑通流程。

## 决策

HumanGate 用 **CLI 命令 + 文件等回填** 实现：

1. agent 调 `request_human_gate(task_id, question, evidence_paths=[...])`：
   - memory 写入 `human_gate_pending` 一条记录（含 gate_id）
   - 同时 dump 一份 `maf/reports/human_gate/<gate_id>.md`，含 question +
     evidence 链接 + 留空的 `## 用户答复` 区块
2. 调用方阻塞等待 `state == answered`，poll 间隔 1s，超时由调用方控制
3. 用户两种答复方式（任选）：
   - **CLI**: `maf gate answer <gate_id> "<回答>"`
   - **改文件**: 编辑 `maf/reports/human_gate/<gate_id>.md` 的 `## 用户答复`
     区块填上内容，然后 `maf gate sync <gate_id>` 把文件回写进 memory
4. memory 更新 → 阻塞调用方拿到答复继续

## 备选方案

- **方案 A** (被否): Web UI dashboard。否决：搭建成本高，先跑通基础。
- **方案 B** (被否): Slack bot / IM 推送。否决：依赖外部账号，增加配置面积。
- **方案 C** (采纳): CLI + 文件双通道，最简。

## 后果

### 正向

- 0 外部依赖。
- 用户可以批量编辑多个 gate 文件再一次 `gate sync --all`。
- 文件本身就是 audit 记录。

### 负向

- 需要用户主动跑 CLI，没有推送通知（用户得自己 `maf status` 看）。
- 阻塞 poll 模式 1s 间隔会有 1s 延迟（可接受）。

### 不可逆程度

- 容易扩展 / 后续可加 webhook 触发，不影响 CLI / 文件通道。

## 验证

- `maf gate list` 能列出所有 pending。
- `maf gate answer <id> "..."` 后 `maf status` 能看到 gate state=answered。
- 编辑文件 + `maf gate sync` 等价于 CLI answer。

## 相关 ADR

- 无
