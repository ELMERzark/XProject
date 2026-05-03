# MAF V7 — workflow 健壮性补完

> 状态：V7 已合入 + 9-task stress smoke 验证；V8 候选清单见末尾。
> 配套 [V4_to_V6_apply_layer_hardening.md](V4_to_V6_apply_layer_hardening.md)
> 和 [V6_stress_smoke_findings.md](V6_stress_smoke_findings.md) 读。

## 0. V7 解决的问题

V6 stress smoke (5 task) 暴露了 3 个**与跨 task 协调无关**的瓶颈：

| 问题 | V6 表现 | V7 修法 |
|---|---|---|
| test_writer 撞 4096 max_tokens cap | 3 attempts 全部 truncated → human_gate | role-aware budget + 截断早返回 |
| LLM 重复发同样的过长输出 | 没有 "你被截断了" 信号 | refusal_reason 含 "Reduce scope..." 透传到 next prompt |
| FeatureSupervisor 不保证 Bus task 早于 Component task | 本次刚好 LLM 自觉，但运气问题 | `depends_on` 字段 + Kahn's 拓扑排序 |
| script_writer 角色从未被选中 | 9 个 feature 0 次出 Lua task | prompt 加触发条件 + 反触发 + dep pattern |

## 1. V7.1 — 截断早返回

`LLMSpecialist._parse_to_spec` 在 `result.finish_reason == "length"` 时直接返回 refusal，跳过 lenient JSON parse。

为什么必要：lenient parse 解决的是 unescaped `"`，对结构性截断（dict 没闭、string 半句）救不了。让循环 retry 浪费 LLM 调用。

Refusal 文案：
```
LLM output truncated at max_tokens={N} (finish_reason=length).
Reduce scope: write fewer files per task, shorten comments,
drop verbose examples.
```

`max_tokens={N}` 实时反映该 specialist 的真实 budget，便于 LLM 知道还有多少空间可缩。

代码：[supervisors/llm_specialist.py](../../../maf/code/xxproject_maf/supervisors/llm_specialist.py) `_parse_to_spec`
测试：4 个（refusal、budget 透传、stop 路径不受影响）

## 2. V7.2 — role-aware max_tokens

`prompt_library.DEFAULT_ROLE_MAX_TOKENS`：

| role | budget | 理由 |
|---|---|---|
| `test_writer` | 8192 | V6 实测 4096 不够 2 个 component 的测试 |
| `doc_writer` | 6144 | 完整设计文档 + 图表通常 5K+ tokens |
| `system_designer` | 6144 | 同 doc_writer |
| 其他 | 4096 (默认) | 一个 .h+.cpp 对足够 |

查询优先级：caller 显式 `max_tokens_by_role` 覆盖 → `DEFAULT_ROLE_MAX_TOKENS` → global `max_tokens` 兜底。Caller 想全关默认行为可传 `max_tokens_by_role={}`。

代码：[supervisors/prompt_library.py](../../../maf/code/xxproject_maf/supervisors/prompt_library.py) `build_specialist_registry` / `build_domain_lead`
测试：4 个（默认覆盖、caller 覆盖、空 dict opt-out、build_domain_lead 透传）

## 3. V7.3 — retry hint 自然流通（无新代码）

V7.1 的 refusal_reason → `failure_summary`（task_controller 已有逻辑）→ `prior_errors`（_collect_prior_errors 已有）→ next attempt 的 user prompt "previous attempt FAILED" 段落。

零额外 wiring 必要 —— 现有失败信道天然把 V7.1 的 hint 喂回去。stress smoke 实测 LLM 在 attempt 2 看到 hint 后输出从 8192 → 4086 tokens，问题自愈。

## 4. V7.4 — depends_on + 拓扑排序

`TaskBlueprint.depends_on: tuple[int, ...]` —— 同一 decompose 内 1-based 位置引用。

FeatureSupervisor prompt schema 文档化：
- 给出 3 个常见 dep pattern（Bus → Component / Component → test）
- 明令 cycle / self-dep 禁止

`_topo_sort_blueprints`：Kahn's 算法 + 稳定排序。无 dep 时保留 LLM emission 顺序。cycle / out-of-range / self-dep → fallback 到 1-task plan（fail loud）。

为什么这个补 V6：V6 snapshot 只看磁盘上已存在的 API。如果 LLM 把 Component task 排在 Bus 前，Component 跑时 snapshot 是空的 → LLM 仍要凭空写 API。V7.4 让 LLM 通过 `depends_on` 显式声明依赖 → 控制器后排 → V6 invariant "我能看到我需要的" 真正成立。

代码：[supervisors/feature_supervisor.py](../../../maf/code/xxproject_maf/supervisors/feature_supervisor.py) `TaskBlueprint` / `_topo_sort_blueprints`
测试：9 个（parse、稳定排序、chain、cycle、self-dep、out-of-range、垃圾输入容错、diamond、prompt 文档化）

## 5. V7.5 — script_writer 触发条件入 prompt（bonus）

V6 之前观察到 `script_writer` 角色 9 个 feature 一次没被选中。修法：在 `_DEFAULT_ROLE` 加段：

**触发**：runtime 值要让设计师在 Lua 里调 / public event vocabulary 要给脚本订阅
**反触发**：纯 C++ infra / 用户没提脚本面 → 不要凭空发明
**dep**：script_writer task ``depends_on`` 那个 publish BehaviorContext 的 C++ task

测试：3 个 prompt-content 断言

**未闭环**：还没 LuaSyntaxVerifier，即便 LLM 出了 .lua 也无法自动验证。V8 候选 #1。

## 6. Stress smoke 验证（9-task 物品/装备/拾取系统）

| 指标 | V6 stress (5 task) | V7 stress (9 task) |
|---|---|---|
| tasks | 5 | 9（多 80%） |
| verified | 4 | **9** |
| escalated | **1**（test_writer 撞 cap） | 0 |
| total elapsed | 683s | 879s |
| 人均时间 | 137s/task | **97s/task** |

实战触发的 V7 信号：

- **V7.4**：LLM 自发产出教科书级 dep 图 — 3 buses 都 `depends_on: []`，4 components 各依赖对应 bus，pickup 依赖 inventory component，tests 依赖 inventory + equipment 两个 component。
- **V7.1 + V7.2**：test_writer attempt 1 在 8192（新 budget）撞 cap，V7.1 立即 refusal，attempt 2 输出 4086 tokens 顺利通过。
- **V7.3**：实际 prompt 中读到完整 hint 流转。

总结：V7 让 9-task feature 比 V6 的 5-task **每 task 更快** + 0 escalation。

## 7. 累积状态 V1 → V7

| Version | 一句话 |
|---|---|
| V1 | 31 agent 平铺接力，无闭环 |
| V2 | 5-layer + verifier 闭环骨架 |
| V3 | hygiene + JSON leniency + sizing rule prompt |
| V4 | cmake list apply 层自动维护 → BuildVerifier 不再说谎 |
| V5 | UUID 冲突 apply 层结构性兜底 |
| V6 | 跨 task 公共 API snapshot → LLM 不再凭空造 method 名 |
| **V7** | truncation 早返回 + role-aware budget + depends_on 拓扑 + script_writer prompt 补 |

V4-V7 全部走 apply 层 / specialist 层硬约束（不依赖 prompt 软约束），V6 把跨 task 协调从"软"提到"硬"，V7 把 LLM 输出大小 / 任务依赖排序也提到"硬"。

## 8. V8 候选（按价值降序）

1. **`LuaSyntaxVerifier`**（高价值）：subprocess `luac -p`，让 V7.5 加的 script_writer prompt 出的 .lua 真能被验证。否则 LLM 出 Lua 也是凭直觉，没闭环。
2. **BuildVerifier target 改 gem-only**（中价值）：当前默认 `Editor` target 完整 link，每 task ~60s；改 `XXProject.Private.Object` 大概 ~15s/task。9-task 能从 15min → ~6min。EditorBoot 上线后再切回 Editor。
3. **EditorBootVerifier 落地**（高价值但工作量大）：headless server 配置 + AZ::ComponentDescriptor reflection 校验 + Editor log 解析。能抓 V4-V7 还抓不到的 reflection 注册失败、Component menu 缺失等。
4. **uuid_dedupe 副作用观察**（低价值）：累积更多 smoke 数据点确认 LLM 是否在 V6 snapshot 之后主动避开已有 UUID；如果模式稳定可以减弱 prompt 中"挑独立 UUID"提醒。

## 9. 测试 + commit 时间线

```
test_llm_specialist.py     +4 tests (V7.1 + finish_reason fixture)
test_prompt_library.py     +4 tests (V7.2 role-aware max_tokens)
test_feature_supervisor.py +9 tests (V7.4 depends_on/topo) +3 tests (V7.5 script prompt)
全套 pytest                571 passed (V6 时 551，V7 + V7.5 共 +20)
```

| commit | 内容 |
|---|---|
| `5c9b446` | v7: truncation 早返回 + role-aware max_tokens + depends_on topo sort |
| `d8c305b` | feature_supervisor: prompt LLM 考虑 script_writer for designer-tunable features |
