# V6 压测 smoke 复盘 — 5-task 跨 specialist 复杂 feature

> 状态：V6 在更大场景下验证完成；新暴露的 gap 列出，留给 V7。
> 配套 [V4_to_V6_apply_layer_hardening.md](V4_to_V6_apply_layer_hardening.md) 读。

## 1. Setup

- Feature `FXSVhwS`：敌人 AI 系统 = 2 EBus header + 2 Component (.h+.cpp) + 1 设计文档 + 1 测试任务
- 命令：`maf run --no-editor-boot --max-attempts 3`，build enabled，max_tokens=4096（默认）
- LLM：deepseek-chat
- 总耗时 **683.6s ≈ 11 分钟**

## 2. 结果

| task | role | attempts | state |
|---|---|---|---|
| `Tf6vDHF` | engine_integration | 1 | ✅ verified |
| `Tp2Xsjy` | gameplay_programmer | 3 | ✅ verified |
| `Txwx9lJ` | gameplay_programmer | 2 | ✅ verified |
| `TuFQ7gf` | system_designer | 1 | ✅ verified |
| `Ti5Lpy5` | test_writer | 3 | ❌ human_gate（`too_many_attempts`） |

5 tasks / 4 verified / 1 escalated。失败的不是 V6 协调问题。

## 3. V6 价值的硬证据

### Token 增长曲线（snapshot 加进 prompt 的证据）

| 任务 | prompt_tokens | snapshot 含的 bus headers |
|---|---|---|
| Tf6vDHF（task 1） | 3452 | CombatBus.h, StaminaBus.h（已有 2 个） |
| Tp2Xsjy（task 2 attempt 1） | **4593** ↑1141 | + **EnemyBus.h**, **AIPerceptionBus.h**（task 1 刚写的） |
| Txwx9lJ（task 3 attempt 1） | 4606 | 同上 4 个 |

任务 1 写的 bus，任务 2 立刻在 prompt 里看见——这正是 V6 设计目标。

### LLM 输出对照

任务 2（AIPerceptionComponent）实际 #include 了任务 1 写的 `EnemyBus.h` 和 `AIPerceptionBus.h`，调用方法与 header 完全一致。任务 3（EnemyController）也 #include 了 `CombatBus.h` 监听 `OnHitReceived` 等已有事件名，**全部用对**。Pre-V6 时代的"凭空造 `OnHit` / `OnAttack`" 没有发生。

### 自愈 retry

任务 2/3 的 build fail 是真 C++ 语义错误（`EventResult` 输出类型给了 `AZ::Quaternion` 但接收方是 `AZ::Transform`），不是协调错。LLM 在 attempt 2/3 看 `prior_errors` 中的 `error C2679` 自己改对了。这是闭环正确工作的证据。

## 4. 新暴露的失败模式

### 主因：completion token cap 截断（test_writer task）

`Ti5Lpy5` 三次 attempt **完全相同**：
- `finish_reason: length`
- `completion_tokens: 4096`（撞 max_tokens 上限）
- `parse_error: lenient json parse failed`

LLM 试图一次写 2 个 component 的完整测试，输出超 4096 token 被切断，JSON 残缺，`parse_json_lenient` 救不了，apply 层收不到 spec，没文件可落、没 build 可跑，循环 retry 同样的 prompt 同样的截断。

这是 **token cap 问题**，与 V4/V5/V6 都无关。

### 次要：retry 时 prompt 没自我修正

第 5 个 task 三次 attempt 间，prompt 唯一变化是 `prior_errors` 加了一行 "lenient json parse failed"。LLM 不知道**输出被截断了**，只看到"上次 JSON 错"，于是又写一遍同样大小的内容。

## 5. 这次没踩到的雷

- ✅ V6 snapshot：跨 task header 共享，LLM 全部用真实 API 名
- ✅ V5 uuid_dedupe：5 个新 AZ_COMPONENT/AZ_RTTI UUID 全部独立，`uuid_remap` 全空
- ✅ V4 cmake 自动维护：4 个新 .h/.cpp 全进 `xxproject_files.cmake`，build 真编
- ✅ build verifier 抓到的都是真错（不再说谎）

## 6. V7 候选 gap（按价值降序）

### 1. completion-token cap 自适应（高价值）
- 现状：默认 `max_tokens=4096`，test_writer / doc_writer 不够
- 修法：role-aware `max_tokens`：
  - `gameplay_programmer` / `engine_integration`：保留 4096
  - `test_writer`：8192
  - `doc_writer`：6144
- 或：prompt 里加"1 task 1 文件"约束，强迫 LLM 不要一次写 2 个测试文件

### 2. 截断检测（中价值）
- `LLMSpecialist._parse_to_spec` 检测 `finish_reason=length`
- 直接返回 refusal（不再走 leniency 浪费时间）
- 在 next attempt 的 `prior_errors` 显式说"上次输出超长被截断，请精简"

### 3. FeatureSupervisor 拓扑保证（中价值）
- 现状：本次 LLM 自觉把 EBus task 排第一，但不保证一定如此
- 修法：sizing rule 加一条 "Bus / interface task always emitted before any task that consumes that interface"
- 或：task schema 加 `depends_on: list[task_id]`，控制器拓扑排序

### 4. BuildVerifier target 选择（中价值）
- 现状：每 task build `Editor` 完整 link，~60s/task
- 修法：BuildVerifier 默认 target 改成 `XXProject.Private.Object`（gem-only compile，~15s/task）；只在 EditorBootVerifier 上线时 build Editor
- 5-task feature 能从 11 分钟压到 ~4 分钟

### 5. uuid_dedupe 副作用观察（低价值）
- 这次 LLM 给的 UUID 全部独立，可能是 v6 snapshot 让 LLM 看到已有 UUID 主动避开
- 需要更多数据点确认；如果模式稳定，可以减弱 prompt 中"挑独立 UUID"的强调

## 7. 阶段判断

V6 在 5-task 跨 specialist 复杂场景下**表现稳定**。剩余失败模式都不是协调问题，是分别独立的工程缺陷（token cap、target 选择）。

V4-V6 三件套（cmake 维护 + UUID 兜底 + 公共 API snapshot）作为"apply 层硬约束"的设计已经稳定，下一阶段重心可以从"修协调漏洞"转向"提升单 task 成功率 + 加速循环"。
