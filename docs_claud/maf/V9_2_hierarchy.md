# V9.2 — entity hierarchy in snapshot + LLM prompt

> 状态：M1-M5 全部完成。M4 live 验证：LLM 自主从缩进 tree 读出
> M6_Spawn 的真 entity_id (`11637164011240732996`) 写进 spec
> `parent_id`，entity_create 用 walk-fallback 解析这个高位 id 后调
> SetParent，新建 entity 真挂在 M6_Spawn 下（`M9_FixedTest` 直接
> console verify match=True）。
> 配套读 `V9_1_LLM_scene_context.md`（V9.2 是 V9.1 snapshot 模式的
> hierarchy 扩展）+ `V8_hybrid_file_queue.md`（pump 路径基础）。

## 0. 这个版本解决什么

V9.1 给 LLM 一个 flat list 的 scene snapshot — 每行一 entity，含
`pos / rot / scale / [components]`。LLM 学会算相对位置（"在 M6c_A
旁边 +x 3" → `[13, 10, 0]`），但**看不到 entity 之间的 parent-child
关系**。游戏场景里这个关系无处不在：spawner 下挂多个 trigger volume，
character actor 下挂 mesh + 动画 + UI canvas，关卡分组挂在 marker entity 下。

V9.2 加 hierarchy 信息：snapshot 每个 entity 多 `parent_id` 字段，
MAF prompt 渲染改成**缩进树**（缩进 2 空格 per depth）。LLM 一眼看到
"M6_Spawn 是 Atom Default Environment 之外的另一个顶层 entity"、
"Camera 挂在 Atom Default Environment 下"。

**最大胜利**：LLM 现在能写"在 M6_Spawn 下挂 child M9_SpawnChild"
这种**hierarchy task**，且**真挂上去**（不是挂到 Level container 上
冒充成功）。M4 live 验证 commit `8fd0248` + `96e055e` 落地。

## 1. 总体架构

```
┌──────── Editor (pump 结束时) ────────┐    ┌──── MAF (LLM call) ────┐
│                                       │    │                        │
│ scene_query() (V9.2 新增 parent_id)   │    │ summarize_for_prompt   │
│  for each entity:                     │    │   _render_tree(...):   │
│    name (GetName)                     │    │     by_id = {...}      │
│    parent_id                          │    │     children_of = ...  │
│      _safe_get_parent:                │    │     roots = ...        │
│        EditorEntityInfoRequestBus     │    │     orphans = ...      │
│        .GetParent → EntityId          │    │     DFS roots, indent  │
│        IsValid? → "" else id_str      │    │       per depth        │
│        special-case 0xFFFFFFFF        │    │   render entities[]:   │
│      (V9.2 M3 live-fix)               │    │     "  " * depth +     │
│    transform / components             │    │     name (id=...) ...  │
│                                       │    │   max_entities cap     │
│ snapshot.json now has hierarchy       │    │     across-depths      │
│                                       │    │                        │
│                                       │    │ LLM sees:              │
│                                       │    │ Level (id=12800...)    │
│                                       │    │   M6_Spawn (id=...)    │
│                                       │    │   M6c_A (id=...): pos  │
│                                       │    │   Atom Def Env         │
│                                       │    │     Camera (id=...)    │
│                                       │    │     Ground (id=...)    │
│                                       │    │       [Mesh, ...]      │
│                                       │    │                        │
│                                       │    │ LLM writes:            │
│                                       │    │   spec entity_create   │
│                                       │    │     parent_id="11637..."│
│                                       │    │                        │
│                                       │    │ Pump receives spec...  │
│                                       │    │                        │
│ entity_create (V9.2 new SetParent     │◄───┤                        │
│   fallback + walk-based id resolve):  │    │                        │
│  parent_arg_str="11637..."            │    │                        │
│  parent_id = _eid_from_str(...):      │    │                        │
│    constructor: EntityId(uint64)      │    │                        │
│      → IsValid()=False                │    │                        │
│        ToString()=4294967295          │    │                        │
│        (binding truncates uint64      │    │                        │
│         to uint32!)                   │    │                        │
│    fallback: walk hierarchy,          │    │                        │
│      compare ToString → real          │    │                        │
│      EntityId object                  │    │                        │
│  CreateNewEntityAtPosition(pos, p)    │    │                        │
│    [parent arg silently ignored]      │    │                        │
│  SetName(new, name)                   │    │                        │
│  SetParent(new, parent_id)            │    │                        │
│    [V9.2 explicit fallback,           │    │                        │
│     uses walked EntityId — works]     │    │                        │
└───────────────────────────────────────┘    └────────────────────────┘
```

**关键设计决策**：

1. **`parent_id` 用字符串** — 跟 spec/snapshot JSON 内的其他 entity_id
   字段同形式（uint64 序列化为 decimal string，避免 JSON number 64bit
   精度问题）。空字符串 = top-level

2. **缩进 tree 渲染**（A 方案，token 多 5-10%）—— LLM 一眼看出
   parent-child；不用 join `entity_id` ↔ `parent_id`。M2 时商定的方案

3. **`_safe_get_parent` 用 `IsValid()` 不是 string equal** —— 0 和
   0xFFFFFFFF 都是 invalid sentinel，第一版只 catch "0" 漏了
   0xFFFFFFFF（live M3 暴露）

4. **`_eid_from_str` constructor + walk-fallback** —— 这个 build 的
   `EntityId(uint64)` constructor 静默截 uint32。constructor 失败
   （`IsValid() AND ToString() == input`）就走 hierarchy walk，比对
   每个 entity 的 ToString 找到真 EntityId 对象（M4 live-fix #2）

5. **entity_create 显式 SetParent fallback** —— 这个 build 的
   `CreateNewEntityAtPosition(pos, parent_id)` 静默忽略 parent。
   带 parent 时额外调一次 SetParent (M4 live-fix #1)。新 entity_create
   返回值含 `parent_id` 给 audit trail

## 2. Snapshot file 新字段

```json
{
  ...
  "scene": {
    "entities": [
      {
        "entity_id": "12800037720837042312",
        "parent_id": "",                                    ← V9.2 新增
        "name": "Level",
        "transform": {"position": [0, 0, 0], ...},
        "components": []
      },
      {
        "entity_id": "11637164011240732996",
        "parent_id": "12800037720837042312",                ← V9.2 新增
        "name": "M6_Spawn",
        ...
      },
      {
        "entity_id": "10615031309990283129",
        "parent_id": "4019427947501155014",                 ← Camera under Atom Default Env
        "name": "Camera",
        ...
      }
    ]
  }
}
```

`""` = top-level（不在任何 parent 下）。

## 3. LLM Prompt 新格式（缩进 tree）

V9.1 flat 形式：
```
M6_Spawn (id=11637...): pos=(0, 0, 0) ...
Camera (id=10615...): pos=(-2.3, -3.937, 1) ...
```

V9.2 indented tree 形式：
```
Level (id=12800037720837042312): pos=(0, 0, 0) rot=(0, 0, 0) scale=1
  M6_Spawn (id=11637164011240732996): pos=(0, 0, 0) rot=(0, 0, 0) scale=1
  M6_Wall_N (id=17365103904614351816): pos=(0, 5, 0) rot=(0, 0, 0) scale=1
  Atom Default Environment (id=4019427947501155014): pos=(0, 0, 0) rot=(0, 0, 0) scale=1
    Global Sky (id=16423547994537255117): pos=(0, 0, 0) rot=(0, 0, 0) scale=1
    Camera (id=10615031309990283129): pos=(-2.3, -3.937, 1) rot=(-0.036, 0.034, -0.761) scale=1 [Camera]
    Sun (id=9073227213201820586): pos=(0, 0, 13.487) rot=(-1.329, -0.015, -0.276) scale=1
    Grid (id=7351965218374020292): pos=(0, 0, 0) rot=(0, 0, 0) scale=1
    Ground (id=1877149896827820795): pos=(0, 0, 0) rot=(0, 0, 0) scale=1 [Mesh, Material, PhysX Static Rigid Body, PhysX Primitive Collider]
    Shader Ball (id=895588592220714208): pos=(0, 0, 0) rot=(0, 0.002, 3.142) scale=1 [Mesh]
```

`indent_per_depth="    "`（4 空格）等可配置。orphan（parent 不在
snapshot 内的 entity，例如 truncation 切掉 parent 的情况）renders
top-level 加 `[orphan]` 标记。

## 4. 文件 layout

```
Editor/Scripts/xxproject_mcp/
  tools/scene.py                    ← +parent_id field + _safe_get_parent (M1)
                                    ← +0xFFFFFFFF sentinel handling (M3 live-fix)
  tools/entity.py                   ← +SetParent fallback in entity_create (M4 fix #1)
                                    ← +_find_eid_by_id_string + _eid_from_str walk
                                       fallback (M4 fix #2)
  tests/test_scene_query.py         ← +5 parent_id tests
  tests/test_entity_tools.py        ← +3 SetParent + 3 EntityId resolution tests
  tests/conftest.py                 ← fake stub adds GetParent default

maf/code/xxproject_maf/
  tools/scene_snapshot.py           ← summarize_for_prompt 改用 _render_tree (M2)
                                    ← +indent_per_depth param + orphan handling
  tests/test_scene_snapshot.py      ← +7 tree-render tests
                                    ← _write_valid_snapshot 加 parent_id field
```

## 5. 5 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | `scene_query` 加 `parent_id` field + `_safe_get_parent` | +4 | `be652bc` |
| M2 | `summarize_for_prompt` 缩进 tree 渲染 (DFS + orphan) | +7 | `da52aca` |
| M3 live-fix | 0xFFFFFFFF (uint32 max) 也是 EntityId invalid sentinel | +1 | `f6c65f5` |
| M4 live-fix #1 | `entity_create` 加显式 SetParent fallback | +3 | `8fd0248` |
| M4 live-fix #2 | `_eid_from_str` 加 hierarchy walk fallback for truncating constructor | +3 | `96e055e` |
| M5 | 本文档 + memory | — | (本 commit) |

### M3 + M4 暴露的 3 个 live bug

诚实记录：每次 live 测都带回一个 binding 形态 bug：

1. **M3：0xFFFFFFFF sentinel** —— Level 实体的 parent 不是 `0`（我以为
   的 invalid），而是 `0xFFFFFFFF` (= 4294967295)。第一版 string-equal
   check 漏了，用 `_eid_is_valid` + 扩字符串 fallback 覆盖

2. **M4 #1：CreateNewEntityAtPosition 静默忽略 parent 参数** —— LLM
   写对了 `parent_id`，entity_create 把它传给 bus，但 bus 忽略。
   live 验证：M9_SpawnChild 落到 Level 而非 M6_Spawn。Fix：显式 SetParent
   bus 调用作为 fallback

3. **M4 #2：EntityId(uint64) constructor 截 uint32** —— diagnostic
   揭示：`EntityId(11637164011240732996).IsValid() = False, ToString() =
   "4294967295"`。Constructor 把高位 entity id 直接截成 invalid sentinel。
   即使 SetParent fallback 用了，传进去的还是无效 EntityId → 无效化
   parent → entity 又回 Level container。Fix：`_eid_from_str` 加
   hierarchy walk fallback：constructor 失败（roundtrip mismatch）就
   walk scene 比对每个 entity 的 ToString 找真 EntityId 对象

**最终验证**（commit `96e055e` 之后 console direct test）：
```
returned: {entity_id: '9772848735632359647', name: 'M9_FixedTest',
           parent_id: '11637164011240732996'}
parent: 11637164011240732996  expected: 11637164011240732996  match? True
```

## 6. 失败模式 cheat sheet（V9.2 新增）

| 现象 | 在哪修 | 状态 |
|---|---|---|
| snapshot 全部 parent_id != "" 找不到 top-level | `_safe_get_parent` 处理 0xFFFFFFFF sentinel | ✓ |
| LLM 写对 parent_id 但 entity 落 Level | `entity_create` 加显式 SetParent fallback | ✓ |
| entity 用 walked EntityId SetParent OK，用 constructed 不 OK | `_eid_from_str` 加 walk-fallback | ✓ |
| MAF `summarize_for_prompt` 输出 flat | `_render_tree` 替代旧 flat-list 路径 | ✓ |
| Orphan entity（parent 被截掉） | `[orphan]` 标记 + 当 top-level 渲染 | ✓ |
| Editor 不重启加载新 entity_create | force reload `entity` module + `_reset_for_tests` | 部分 ✓ |

## 7. 这个版本能 / 不能做什么

### ✅ 能做
- "在 M6_Spawn 下挂一个 child entity" type task — LLM 真能写出
  `parent_id="<M6_Spawn 的 id>"`，entity_create 真把 child 挂上去
- LLM 一眼看出场景树结构（缩进格式 + (id=...) 标签）
- 失败链路诚实：snapshot 缺 / 坏 / parent_id mismatch → MAF reader
  优雅退化（V9.1 失败模式继承）
- 单 task 做 hierarchy + position + rotation 任意组合

### ❌ 不能做（V9.3 候选）
- **跨 task entity_id 引用** —— 一个 task 内 op[2] 创的 entity 不能
  被 op[5] 当 parent 引用（spec 写时 entity_id 还不存在）。需要
  spec schema v2 加 `args.parent_id: "{{op[2].entity_id}}"` 之类
  forward-ref 语法
- **Entity 移动 / 改父** —— `entity_set_parent` 现在因为
  `_eid_from_str` 修了所以也能用，但 LLM 没专门 prompt 教写
  `entity_set_parent` op，目前不会主动产
- **Component property 读取** —— V9.1 末尾候选 #1 还没做。LLM 看到
  `[Mesh]` 知道有 mesh component，但不知道 mesh 用的什么 model asset
- **大 hierarchy 截断** —— `max_entities=50` 默认硬限。深 50 层
  linear chain 第 51 个不渲染。可调但不智能选

## 8. 测试覆盖

```
M1 scene_query parent_id        +4 tests (Editor 端)
M2 summarize tree render        +7 tests (MAF 端)
M3 sentinel handling            +1 test (Editor 端)
M4 SetParent + EntityId resolve +6 tests (Editor 端)
全套 pytest                     M2 时 679 → M5 完成时 ~696 (+17)
```

## 9. M4 live smoke 完整逻辑链（端到端 evidence）

为了证明 V9.2 hierarchy 真闭环，记录证据链：

1. **M6_Spawn 的真 entity_id 是 `11637164011240732996`** ——
   live snapshot 第 6 行 + diagnostic SetParent test 用同一 id 改 parent
   成功

2. **MAF prompt 含完整缩进 tree** —— 第 1 次 live preheat 后 MAF render：
   ```
   Level (id=12800...): ...
     M6_Spawn (id=11637164011240732996): pos=(0, 0, 0) ...
     M6_Wall_N (id=...): ...
     Atom Default Environment (id=4019...):
       Camera (id=...): ... [Camera]
       Ground (id=...): ... [Mesh, Material, PhysX Static Rigid Body, ...]
   ```

3. **LLM 写对 spec** ——
   - `summary: "Create M9_SpawnChild under M6_Spawn at (0,0,1) offset"`
   - `parent_id: "11637164011240732996"` ← M6_Spawn 真 id（snapshot 直读）
   - `position: [0, 0, 1]`

4. **entity_create + SetParent fallback + walk-resolve** ——
   `_eid_from_str("11637164011240732996")` 走 walk fallback（constructor
   返 IsValid=False / ToString=4294967295）找到真 EntityId →
   SetParent 用真 EntityId 工作

5. **直接验证（commit `96e055e` 之后）** ——
   ```
   M9_FixedTest 真挂在 M6_Spawn 下
   parent: 11637164011240732996  match? True
   ```

如果任何一步漏 — snapshot 没 parent_id / MAF 不缩进 / LLM 写绝对
position / EntityId truncate 没修 —— 链就断。每一步都有 commit
+ test + live evidence 收口。

## 10. V9.3 候选

按价值降序：

1. **跨 op entity_id 引用** —— spec schema v2 加 forward-ref 语法。
   一个 task 内 op[0] 创父，op[1] 创子且 `parent_id="{{op[0].entity_id}}"`
2. **Component property 读取** —— V9.1 末尾候选。snapshot 加每个
   component 的关键 property（Mesh asset、Light color、Box Shape size）
3. **`entity_set_parent` 单元 task** —— LLM 能写"把 X 挂到 Y 下"
   类 task。需要 prompt 教会写 `entity_set_parent` op
4. **Snapshot 智能截断** —— 大 level 50-cap 太硬。按 task 描述里
   提到的 entity 名做"最近距离 N 个"过滤
5. **registry hot-reload helper** —— 当前用户改 Editor 端代码后必须
   手动 importlib.reload + _reset_for_tests + xxproject_mcp.start。
   一行 `xxproject_mcp.reload_tools()` 简化
6. **Spec spec_id 防重跑** —— V9.2 M4 多次 state 卡住，用户经历两次
   "task stuck IN_PROGRESS" 必须手动改 state。需要更鲁棒的 task
   完成 ack 机制

## 11. 关键 commit 时间线

```
be652bc  v9.2 M1: scene_query gains parent_id field
da52aca  v9.2 M2: summarize_for_prompt renders snapshot as indented tree
f6c65f5  v9.2 M3 live-fix: handle EntityId 0xFFFFFFFF sentinel
8fd0248  v9.2 M4 live-fix #1: entity_create explicit SetParent fallback
96e055e  v9.2 M4 live-fix #2: walk hierarchy when EntityId(uint64) constructor truncates
```

5 个 commit 落地 V9.2，3 个是 live 暴露的 binding bug fix（V9.2 之
前从未有人对 hierarchy / 大 entity_id 做过 live 操作）。**V8-hybrid
教训第四次重申**：fake_azlmbr 单测看不到 binding 形态限制
（PythonProxyObject vs constructed EntityId、uint64 截 uint32、
0xFFFFFFFF sentinel）。每次新通路必须 live 收口。
