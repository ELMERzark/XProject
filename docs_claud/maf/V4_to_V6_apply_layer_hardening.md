# MAF V4 → V6 apply-layer 硬化阶段总结

> 状态：V6 已合入；smoke 验证通过。本文档**只覆盖** V4-V6 的增量；总体架构看 [maf/docs/architecture/V2_overview.md](../../../maf/docs/architecture/V2_overview.md)。

## 0. 这一阶段解决的问题

V3 已经能跑通"feature → 多 task → 真 LLM → 落盘 + commit + verify"的闭环，但暴露了三个**结构性**漏洞：

| 漏洞 | 表现 | 根因 |
|---|---|---|
| BuildVerifier 说谎 | LLM 写了新 .h/.cpp，BuildVerifier 报 PASS，其实根本没编 | 新文件没进 `Gem/xxproject_files.cmake` 的 `set(FILES ...)` block |
| UUID 复用 | 多个 Component 共用同一个 AZ_COMPONENT UUID | LLM 凭直觉填 hex，单次调用没法保证全局唯一 |
| 跨 task 凭直觉调 API | task A 写 EBus，task B 调进去时把方法名拼错（`SpendStamina` vs `ConsumeStamina`、`OnHit` vs `OnHitReceived`） | 每次 LLM 调用孤立运行，看不到上一个 task 写的 header |

V4 / V5 / V6 各打一刀。

## 1. V4 — cmake list 自动维护

`tools/cmake_files.py` + `GitApplyLayer.apply` 钩子：

- LLM 写完 `Gem/Source/...` 或 `Gem/Include/...` 的 .h/.cpp，apply 层把相对路径插进 cmake `set(FILES)` block
- 设计文档 / Lua / PythonTests 静默跳过
- 字母排序、自动 dedupe
- cmake 改动**与本 task 源码同 commit**：一个 task_id = 一个 compile-ready state

**直接价值**：BuildVerifier 下次跑 `cmake --build` 能真编新文件 → PASS / FAIL 是真信号。smoke #5（V4 落地后第一次 `--with build`）立刻抓出 7 类 LLM bug，证明 V3 的 PASS 全是假的。

代码：
- [tools/cmake_files.py](../../../maf/code/xxproject_maf/tools/cmake_files.py)
- [supervisors/apply.py](../../../maf/code/xxproject_maf/supervisors/apply.py) step 1b

测试：23 unit + 4 integration（test_cmake_files.py / test_apply.py）

## 2. V5 — UUID 冲突结构性兜底

`tools/uuid_dedupe.py` + `GitApplyLayer.apply` 写盘前钩子：

- 扫 `Gem/Source` + `Gem/Include` 收集已存在的 `AZ_COMPONENT(...)` / `AZ_RTTI(...)` UUID
- LLM 写入文件中匹配同样形态；与已知集合或本批前一个文件冲突 → `uuid.uuid4()` 替掉
- **不冲突就不动**——保留 LLM 原意，diff 干净
- 替换记录写入 `ApplyResult.uuid_remap: tuple[(rel_path, old, new), ...]` 留 audit

**Tradeoff**：apply 层动了 LLM 输出。代价是审计需要看 uuid_remap 才能还原 LLM 原意；收益是再也不会发生 UUID 复用。

代码：
- [tools/uuid_dedupe.py](../../../maf/code/xxproject_maf/tools/uuid_dedupe.py)
- [supervisors/apply.py](../../../maf/code/xxproject_maf/supervisors/apply.py) step 0
- [supervisors/apply.py](../../../maf/code/xxproject_maf/supervisors/apply.py) `ApplyResult.uuid_remap`

测试：21 unit + 3 integration（test_uuid_dedupe.py / test_apply.py）

## 3. V6 — 跨 task 公共 API snapshot

`tools/context_collector.py` + `AttemptContext.public_api_snapshot` + `LLMSpecialist._build_user_prompt`：

- 每次 specialist 启动前，`TaskController` 把 `Gem/Include/XXProject/*.h` 的当前内容打包成 markdown-ish 文本
- LLM 在 user prompt 里看到一段 `### Existing public API headers` 含完整 bus header
- 加一行 closer：「call into existing public API headers (above) by their *exact* names + signatures — do not invent methods」
- soft 24 KB cap；超出的文件留名 + `[trimmed]`占位

**直接价值**（v6 smoke 实测 — task `T9Y5SPE`）：

| 指标 | V5 之前 | V6 之后 |
|---|---|---|
| `prompt_tokens` | ~1000 | **3162**（多了 ~2K snapshot） |
| 一次 attempt verified | 取决于 LLM 是否猜对方法名 | **是**（10 个 handler 全部签名匹配） |
| LLM 凭空造方法名 | 高概率发生 | **未发生**（AttackPerformed/Hit/Death 等全部从 header 抄过来） |

代码：
- [tools/context_collector.py](../../../maf/code/xxproject_maf/tools/context_collector.py)
- [supervisors/specialist.py](../../../maf/code/xxproject_maf/supervisors/specialist.py) `AttemptContext.public_api_snapshot`
- [supervisors/task_controller.py](../../../maf/code/xxproject_maf/supervisors/task_controller.py) `_build_attempt_context`
- [supervisors/llm_specialist.py](../../../maf/code/xxproject_maf/supervisors/llm_specialist.py) `_build_user_prompt`

测试：11 unit + 2 LLMSpecialist（test_context_collector.py / test_llm_specialist.py）

## 4. 三层防御（按确定性递增）

| 层 | 形式 | 成功率 | 失败模式 |
|---|---|---|---|
| **prompt 加固** | gameplay_programmer.md / engine_integration.md 显式列规则 | 软约束，~80%? | LLM 可忽视；但加上 v6 后能看见反例 |
| **v6 snapshot** | 把已有 EBus header 真实内容塞 LLM context | 高（实测 100% 抄 method 名） | LLM 仍可能写错 EBus traits 形状 — 由 prompt + snapshot 范例双重约束 |
| **v5 uuid_dedupe** | apply 层强制重写碰撞 UUID | 100% 结构性 | 不会失败 |
| **v4 cmake auto-update** | apply 层强制把新文件加进 cmake | 100% 结构性 | 不会失败 |

V5 / V4 是**硬约束**：apply 层做不了"我相信 LLM 这次不会犯错"——它就直接保证。
V6 / prompt 是**软约束**：把判断负担从"LLM 凭直觉"挪到"LLM 看真相"，但仍依赖 LLM 配合。

## 5. 当前能做到的

从一句中文 feature 描述，端到端跑完：

```
maf add "实现 X 系统..." 
  ↓ FeatureSupervisor 分解（sizing rule 1-10 task）
  ↓ 每 task: TaskController._build_attempt_context (含 v6 snapshot)
  ↓ LLMSpecialist (按 role 分发 prompt) → DeepSeek API → JSON 输出
  ↓ GitApplyLayer.apply: v5 uuid_dedupe → write_file → v4 cmake 维护
  ↓ task commit (源文件 + cmake 同 commit)
  ↓ BuildVerifier (真 cmake --build, 无谎报)
  ↓ 通过 → 下一 task；失败 → retry / human_gate
```

实测一个 1-task feature ~110s（含 build），5-task feature ~170s（不带 build）。

## 6. 已知 gap / 下一步候选

按价值降序：

1. **跨 task 同 feature 顺序**：FeatureSupervisor 不保证 Bus task 先于 Component task。如果先做 Component，v6 snapshot 是空的，LLM 仍要凭空写 API。修法：FeatureSupervisor 给 task 加 `depends_on: list[task_id]`，控制器拓扑排序后再跑。
2. **Editor 启动验证**：`--no-editor-boot` 是当前默认，因为本机 Editor headless 配置还没落地。落地后：reflection 注册失败、Component 不显示在 Add Component 菜单等问题能在自动循环里抓出来。
3. **Component .h snapshot**：v6 只 snapshot `Gem/Include/`。如果某 task 直接 `#include` 另一个 Component 的 .h（虽是反模式但合法），snapshot miss 它。优先级低。
4. **JSON leniency 更复杂场景**：V3 的 `parse_json_lenient` 只处理 unescaped `"`；嵌套字符串里的 `\n`、控制字符等还可能爆。等真出现再加。
5. **prompt token 成本**：v6 snapshot 把 prompt_tokens 从 ~1000 推到 ~3K-5K。多 task feature 累积下来一次 run 可能花 ~30K token。短期 OK，长期可考虑只 inject "这个 task 可能用到的"（按 task description 关键词裁剪）。

## 7. 测试覆盖

```
tools/cmake_files     23 unit + 4 integration  (V4)
tools/uuid_dedupe     21 unit + 3 integration  (V5)
tools/context_collector  11 unit + 2 LLMSpecialist (V6)
全套 pytest           551 passed (V6 状态)
```

## 8. 关键 commit / 时间线

| ts | commit | 说明 |
|---|---|---|
| 38e9ea6 | v3 baseline | hygiene + commit_marker + json leniency + supervisor prompt |
| 3155ec7 | v4 | cmake auto-update during apply |
| b4981f4 | v4 hand-fix | smoke #5 暴露的 LLM bug 手修 + prompt 加固 |
| 6a755d7 | v5 | UUID 冲突 apply 层重写 |
| 9a25ce8 | v6 | cross-task public-API snapshot |
| 5363930 | v6 smoke | T9Y5SPE CombatLogComponent 一次过，build PASS |

## 9. 沉淀的 prompt-side 教训

写在 [code/prompts/engine_integration.md](../../../maf/code/prompts/engine_integration.md) 和 [code/prompts/gameplay_programmer.md](../../../maf/code/prompts/gameplay_programmer.md)：

- EBus traits 必须挂在 interface 类（而非派生 Bus alias）
- interface 必须 `: public AZ::EBusTraits`
- bus 类型用 `using Foo Bus = AZ::EBus<Foo>` 别名形式
- `EventResult(out, ...)` 取返回值；`Event(...)` 只 fire-and-forget
- `[[maybe_unused]]` 处理未引用参数（/W4 /WX 下 C4100）
- 跨 Component 直接 #include 是反模式，一律走 EBus
- 写实现前先扫 EBus header，**不要凭直觉补 API**——v6 之后这条 prompt 反例真实可见
