# V9.4 — forward refs in spec (`{{op[N].field}}`)

> 状态：M1-M5 全部完成，零 live bug。
> Live 验证：LLM 自主写带 `{{op[0].entity_id}}` 的 spec → pump 端
> 解析 + SetParent 真挂上 → 一个 task 造出 4-entity 父子组（commit
> `b8abe51`）。
> 配套读 V9.2 (hierarchy 基础) + V9.3 (dev loop) + V8-hybrid (pump 模式)。

## 0. 这个版本解决什么

V9.2 让 LLM 能写"挂在现有 entity 下"的 task —— 引用的是
**snapshot 里已存在的 entity_id**。但**新创建的 entity**之间互相
引用做不到：op[0] entity_create 返回 entity_id，op[1] 想用它当
parent，但 spec JSON 是写时定的，op[0] 还没跑，entity_id 不存在。

之前的 workaround：拆 task，每个 entity 一个 task，用 V7
`depends_on`。代价：N 个 entity 要 N 个 LLM call + N 次 user pump。
"造一个 spawner + 3 个 trigger volume 挂下面"= 4 task / 4 pump。

**V9.4 让一个 task 内 op 之间能互相引用**：spec 里写
`"parent_id": "{{op[0].entity_id}}"`，pump 在执行 op[1] 之前把
模板替换成 op[0] 真返回的 entity_id。1 task / 1 pump 完成 N entity 父子组。

**Schema 不 bump**：refs 就是 string，parser 不变。V1 spec 不带
`{{...}}` 的继续解析。Substitution 在 pump-side 执行时跑。

## 1. 总体架构

```
LLM 看 V9.1+V9.2 snapshot 缩进树:
  Level (id=12800...)
    M6_Spawn (id=11637...)
    M6c_A (id=12633...): pos=(10, 10, 0)

LLM 收到 feature: "造一个 V94_Group + 3 个 child"

LLM 产 spec:
  mcp_batch:
    - {tool: entity_create, args: {name: "V94_Group", position: [30,30,0]}}
    - {tool: entity_create, args: {name: "V94_Sub_A", position: [1,0,0],
        parent_id: "{{op[0].entity_id}}"}}     ← V9.4 forward-ref
    - {tool: entity_create, args: {name: "V94_Sub_B", position: [0,1,0],
        parent_id: "{{op[0].entity_id}}"}}
    - {tool: entity_create, args: {name: "V94_Sub_C", position: [-1,0,0],
        parent_id: "{{op[0].entity_id}}"}}

Pump _run_batch:
  results_by_index = {}
  for i, op in enumerate(mcp_batch):
    args = _resolve_refs(op.args, results_by_index, current_op=i)
      ↑ recursive walk: dict / list / string
        full-string match {{op[N].field}} → preserve native type
        embedded match → stringify and concat
        errors:
          - self-ref (N == i)
          - forward-ref (N > i)
          - failed op N
          - field not in result[N]
    result = run_tool(op.tool, args)
    results_by_index[i] = {ok: True, result: result}

  i=0: V94_Group created → result.entity_id = "3670223197165166622"
  i=1: args.parent_id resolved to "3670223197165166622" → SetParent works
  i=2: same parent
  i=3: same parent

  result.json records resolved_args for audit
```

## 2. 语法规范

```
{{op[N].field}}
```

- `op[N]` —— 整数索引，0-based，必须严格小于当前 op 的 index
- `field` —— Python identifier (`[a-zA-Z_][a-zA-Z0-9_]*`)
- 内部空白可选：`{{ op[0].entity_id }}` 也工作
- **整 string 是一个 ref** → 替换为 raw value 保留原类型（string / int /
  dict / 任意 JSON 值）
- **嵌入 ref**（`"prefix-{{...}}-suffix"`）→ 每个替换 stringify + 串接

## 3. 错误处理

| 触发 | 错误信息 | 行为 |
|---|---|---|
| 自引用 (op[1] 里写 `{{op[1]....}}`) | `references itself` | 该 op fail，batch stop |
| forward ref (op[1] 里写 `{{op[5]....}}`) | `has not run yet` | 同上 |
| 引用失败的 op | `did not return a successful result` | 同上 |
| 字段不存在 | `not in the result. Available: [...]` | 同上 + 列出可用 fields |
| op[N].result 不是 dict | `is not a dict (got <type>)` | 同上 |

`_run_batch` 现有 `stop_on_error` 语义接管 —— 一个 op 解析失败，
batch 停，剩余 op 不跑。Result file 的 `failed_at` 指向第一个失败 op。

## 4. Audit (resolved_args field)

Result file 里每个 op 的 entry：
```json
{
  "op_index": 1,
  "ok": true,
  "result": {"entity_id": "5202...", "name": "V94_Sub_A", "parent_id": "3670..."},
  "resolved_args": {                              ← V9.4 新增
    "name": "V94_Sub_A",
    "position": [1, 0, 0],
    "parent_id": "3670223197165166622"             ← 替换后的值
  }
}
```

只在**真发生替换**时有 `resolved_args`。op[0] 没引用任何东西 → 没这个字段。
让 audit 一眼看出"哪个 op 用了 forward-ref + 替换成什么"。

## 5. 文件 layout

```
Editor/Scripts/xxproject_mcp/
  maf_pump.py                         ← +_REF_PATTERN regex
                                       +RefResolutionError
                                       +_resolve_one_ref
                                       +_resolve_refs (recursive walker)
                                       _run_batch 集成（解析 + audit）
  tests/test_forward_refs.py          ← 新增 18 tests

maf/code/prompts/
  level_designer.md                   ← 改造：教 forward-ref 语法 +
                                        worked example + 5 hard rules +
                                        when NOT to use
```

## 6. 5 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | pump-side `_resolve_refs` + `_run_batch` 集成 | +18 | `1978b7e` |
| M2 | `level_designer.md` prompt 教 forward-ref 语法 | (text only, 688 仍过) | `3303164` |
| M3 | live preheat：手编 spec → 4/4 ops + parent OK | — | (no code) |
| M4 | live full B：LLM 写 forward-ref spec + auto-commit `b8abe51` | — | (auto commit) |
| M5 | 本文档 + memory | — | (本 commit) |

**零 live bug** —— V9.2 / V9.3 把 binding 坑都填了，V9.4 只是上层
逻辑，没踩新雷。

## 7. M4 端到端证据链

1. **LLM 看 snapshot 缩进树**（V9.1 + V9.2 已部署）—— 看到当前
   42 entities + Level / 各 spawn / 之前 V94_* 等

2. **LLM 写 spec**：
   - `summary: "Create V94_Group entity hierarchy in First level"`
   - 4 ops：op[0]=V94_Group at (30,30,0)，op[1..3]=V94_Sub_A/B/C with
     `"parent_id": "{{op[0].entity_id}}"`
   - 还正确填了 `expected_entity_names: ["V94_Group", "V94_Sub_A",
     "V94_Sub_B", "V94_Sub_C"]`

3. **Pump 解析 + 执行**：
   - op[0] 创 V94_Group → result.entity_id = `3670223197165166622`
   - op[1..3] 解析 `{{op[0].entity_id}}` → `3670223197165166622`
   - V9.2 SetParent fallback 真挂上去
   - 4/4 ops OK + level_save OK + verify 4/4 ✓

4. **Result file `resolved_args`**：op[1..3] 都记录
   `parent_id: "3670223197165166622"` 给 audit

5. **Snapshot 验证**（pump 后写的）：
   ```
   V94_Sub_A: parent_under_Group=YES  world_pos=[31, 30, 0]   = group + (1,0,0)
   V94_Sub_B: parent_under_Group=YES  world_pos=[30, 31, 0]   = group + (0,1,0)
   V94_Sub_C: parent_under_Group=YES  world_pos=[29, 30, 0]   = group + (-1,0,0)
   ```

6. **MAF auto-commit `b8abe51`** —— First.prefab +52 行 = 4 entity 真存盘

**链路完整**：snapshot 注入 → LLM 写正确 ref → pump 解析 → 真 SetParent
→ snapshot 反应新结构 → git commit。

## 8. 失败模式 cheat sheet

| 现象 | 在哪修 | 状态 |
|---|---|---|
| `{{op[N].field}}` 没替换 | `_REF_PATTERN` 在 `maf_pump.py`；regex 错就改 | ✓ |
| 自引用 / 后向引用 | `_resolve_one_ref` 检查 + raise | ✓ |
| 引用了失败的 op | 同上 | ✓ |
| 字段不存在 | raise + 列出可用 fields | ✓ |
| LLM 不用 forward-ref（老式拆 task） | `level_designer.md` worked example + 直白教 | ✓ |
| LLM 写 `{{op[N].entity_id}}` 引用 SNAPSHOT 里已存在 entity | prompt 反例：现有 entity 用 snapshot 里的 id 直接抄 | ✓ |
| 嵌入式 ref (`"prefix-{{...}}-suffix"`) | resolver 用 `_REF_PATTERN.sub` 处理 | ✓ |
| 跨 batch / 跨 task 想引用 | 设计如此（拆 task 走 `depends_on`） | ✓ |
| Position 在 parent 下变 LOCAL（V9.2 binding quirk） | LLM 自己算（spec 写 [1,0,0] 在 (30,30,0) 父下 → world (31,30,0)） | doc-only |

## 9. 这个版本能 / 不能做什么

### ✅ 能做
- 一个 task 内造任意"父-子"组合（spawner + N triggers / actor + N
  attachments / 关卡分组结构等等）
- 链式 ref：op[2] ref op[1] 这种"造 A → 造 B 挂 A 下 → 造 C 挂 B 下"
- 全 string ref 保留 native type（int / dict / 任意 JSON）
- 嵌入式 ref 字符串模板 (`"foo-{{...}}-bar"`)
- 解析失败 fall through 现有 stop_on_error 模式 + 给 LLM actionable 错误信息

### ❌ 不能做（V9.5 候选）
- **跨 batch / 跨 task 引用** —— 设计如此。要跨 task 必须用 V7
  `depends_on` 拆任务。无 plan 改
- **引用其他 op 的 result 子字段路径** —— 只支持顶层字段。如果 result 是
  `{"data": {"id": "X"}}`，写 `{{op[0].data}}` 拿到整个 sub-dict（OK），
  但写 `{{op[0].data.id}}` 不工作（regex 不允许 `.` 在 field 内）
- **条件 / 表达式** —— 只是直接替换。`{{op[0].count + 1}}` 不工作
- **list 索引** —— 只能取 dict 字段，不能 `{{op[0].entities[0]}}`
- **Position 在 parent 下变 local 的 binding quirk** —— LLM 自己负责
  数学（用 local 偏移而非 world）。pump 这边没法改

## 10. 测试覆盖

```
M1 forward-ref resolver         18 tests (Editor 端)
M2 prompt update                (text only, 688 MAF tests 仍过)
M3 + M4 live                    (no test code, real Editor evidence)

xxproject_mcp suite             160 → 178 (+18)
maf suite                       688 (unchanged)
```

## 11. 关键 commit

```
1978b7e  v9.4 M1: pump-side forward-ref resolver
3303164  v9.4 M2: level_designer prompt teaches `{{op[N].field}}`
b8abe51  [maf-task: TSQr7E5 attempt 1/5] Create V94_Group entity hierarchy
(本)     v9.4 M5: docs/V9_4_forward_refs.md
```

V9.4 是 V9.x 系列里**第一个零 live bug 的特性版本**——所有 binding
坑 V9.2 / V9.3 修过了，V9.4 只是上层逻辑。说明 V8-hybrid → V9.x 的
"live smoke 强制收口"模式真的能让 binding 坑在 N+1 个特性时不再
重复掉进去。
