# ADR-006: L3 Specialist 用固定 prompt 库 lookup + Supervisor 拼接上下文

- **状态**: Accepted
- **日期**: 2026-04-30
- **决策者**: 用户

## 上下文

V2 5 层架构里 L3 是干活的 specialist agent（写代码、写测试、写文档）。
两种实现路线：
- **动态生成**: 上层 supervisor 用 LLM 现造一个 specialist prompt
  → 灵活但漂移大、每个任务从零开始没经验沉淀
- **固定 lookup**: 维护 prompt 库（沿用 V1 的 31-agent catalog 思路）
  按角色名查 → 稳定但容易回到"颗粒度太粗"老问题

## 决策

**采用 lookup + supervisor 拼接**：

1. `code/prompts/` 下维护 31+ 个 `.md` 文件，每个对应一种 specialist 角色
   （`gameplay_programmer.md` / `system_designer.md` / `test_writer.md` ...）。
   每个 prompt 描述这个角色的"基础人格 + 能力范围 + 输出风格"。
2. L2 DomainLead **不直接** 把 prompt 模板原样喂给 LLM；它要：
   - 选 role
   - 注入"本 task 的具体上下文"（task 描述 + 相关 design 文档摘要 +
     已落地的相邻文件 + 已发现的 issue）
   - 给一份"本次只关注 X / 别碰 Y / 用工具 Z 验证"的 narrow scope
3. 同一个 specialist role 可被多个 task 复用，每次拼出来的 final prompt 都是
   **"基础人格 + 本 task scope + 工具白名单 + verify 期望"** 四件套。

## 备选方案

- **方案 A** (被否): 动态生成。否决：漂移、缺经验、prompt 质量随机。
- **方案 B** (被否): lookup 但不拼 supervisor 上下文。否决：等于 V1 老路，颗粒度
  仍然粗。
- **方案 C** (采纳): lookup 库 + supervisor 注入精确 scope。

## 后果

### 正向

- 角色 prompt 像团队成员人设，可独立优化、可 PR review。
- supervisor 控制范围 scope，避免 specialist 自由发挥乱写。
- 经验积累：用得不顺的角色 prompt 直接改 .md 文件即可。

### 负向

- 需要维护 prompt 库（初次一次性写 31 份基础人格）。
- supervisor 拼接逻辑要写得严，不然容易塞过多上下文撑爆 token。

### 不可逆程度

- 中等（可以渐进式删 / 加 specialist；动态生成模式可以以后作为额外路径并存）

## 验证

- 每个 prompt 单独可以渲染测试（占位符正确、scope 块在）。
- supervisor 拼接后的 final prompt 长度有 token 上限断言（默认 ≤ 8K input）。

## 相关 ADR

- 无（L3 行为定义）
