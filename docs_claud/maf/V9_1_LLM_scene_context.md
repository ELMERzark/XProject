# V9.1 — LLM scene context via pump-side snapshot

> 状态：M1-M5 全部完成 + live B 端到端通过（commit `72e103f` 是
> LLM 自主算出 (13,10,0) = M6c_A_pos + (3,0,0) 的真证据）。
> 配套读 `V8_hybrid_file_queue.md`（snapshot 是 V8-hybrid pump 路径的扩展）。

## 0. 这个版本解决什么

V8-hybrid 之前 LLM 是**完全瞎写**：你给 feature 描述"在现有 spawn
旁边加墙"，LLM 不知道 spawn 在哪——它从来没看过 scene 状态，只能
猜一个绝对坐标硬塞进去。结果：要么坐标完全不靠谱、要么用户得在
feature 里手动写出 spawn 的精确位置（违背 LLM 的初衷）。

V9.1 给 LLM 一对**眼睛**：在每次 pump 结束时把当前 scene state（每
个 entity 的 name + transform + components）写一个 JSON snapshot 到
`user/log/`，MAF 在调 LLM 之前读这个 snapshot 渲染成紧凑文本灌进
prompt。

**最大胜利**：**零 friction 增长**。pump 已经在 main thread 上跑、已经
付了 Editor bus 的延迟，结尾顺手写 snapshot 几乎免费。下次 LLM 调
读到的 snapshot = 上次 pump 之后的 scene state = **当时**真实状
态。1 pump per task 的 V8-hybrid 节奏完全不变。

## 1. 总体架构

```
┌──────── Editor (pump 结束时) ────────┐    ┌──── MAF (下次 LLM call) ────┐
│                                       │    │                              │
│ pump():                               │    │ LLMSpecialist (level_designer)│
│  ├─ 处理 spec / level_save / verify    │    │   if inject_scene_snapshot:  │
│  └─ write_scene_snapshot():            │    │     scene_text = read +      │
│      ├─ scene_query() →                │    │       summarize_for_prompt   │
│      │   walk hierarchy +              │    │     prompt = ...task...      │
│      │   per entity:                   │    │              + scene_text    │
│      │     name (GetName)              │    │     ↓ DeepSeek               │
│      │     transform (TransformBus)    │    │     spec.mcp_batch with      │
│      │     components (HasComponent)   │    │       relative positions     │
│      ├─ payload {ok, scene, ...}       │    │       computed from snapshot │
│      └─ atomic_write_json →            │────┘                              │
│         user/log/                      │                                   │
│         xxproject_scene_snapshot.json  │                                   │
│                                        │                                   │
│ bootstrap.py (Editor 启动时):           │                                   │
│  └─ write_scene_snapshot()             │                                   │
│     第 1 task 不是盲写                  │                                   │
└────────────────────────────────────────┘                                   │
```

**关键设计决策**：

1. **pump 结尾写**——不是 LLM 调时去查 Editor。Editor 主线程每次有
   操作时已经被占用了，多写一个文件免费；LLM 调时去查 Editor 走 V8
   HTTP 老路（GIL/TickBus 死过的坑）

2. **Snapshot file 是单一信号源**——MAF 端只读文件，不调 mcp
   tool。同 V8-hybrid 模式（spec/result）+ EditorBoot（marker）

3. **Per-role 注入**——只 `level_designer` 角色读 snapshot
   （`build_specialist_registry(scene_snapshot_roles=("level_designer",))`）
   。cpp_writer / test_writer / doc_writer 看 scene 状态没意义，
   省 prompt token

4. **Friendly display name + transform 直读**——live diagnostic
   暴露：这个 build 的 EditorComponentAPI 用 `"Mesh"` 不是
   `"MeshComponent"`，而 `TransformComponent` 完全不在
   `BuildComponentTypeNameListByEntityType(Game)` 里。所以 transform
   读直接走 TransformBus 不 gate；component 列表用 friendly name

5. **Scale 健全性兜底**——entity 没 transform 时 `GetWorldUniformScale`
   返垃圾值（live: 3.26e+34）。snapshot 写之前 clamp `[-1e9, 1e9]`
   外即视为 untrusted → `transform: null`

## 2. Snapshot file (`<project>/user/log/xxproject_scene_snapshot.json`)

```json
{
  "version": 1,
  "snapshot_format": "scene_snapshot/v1",
  "written_at": "2026-05-03T09:02:17.168520Z",
  "writer_pid": 27980,
  "ok": true,
  "error": null,
  "scene": {
    "snapshot_at": "2026-05-03T09:02:17.264040Z",
    "level": {"name": "First", "path": ".../Levels/First"},
    "entity_count": 21,
    "truncated": false,
    "entities": [
      {
        "entity_id": "12633291239171805710",
        "name": "M6c_A",
        "transform": {
          "position": [10.0, 10.0, 0.0],
          "rotation_euler": [0.0, 0.0, 0.0],
          "scale": 1.0
        },
        "components": []
      },
      {
        "entity_id": "1877149896827820795",
        "name": "Ground",
        "transform": {"position": [0,0,0], "rotation_euler": [0,0,0], "scale": 1.0},
        "components": ["Mesh", "Material", "PhysX Static Rigid Body", "PhysX Primitive Collider"]
      }
    ]
  }
}
```

`ok = false` 写在文件里时（scene_query 自身炸了），MAF reader 直接
return None → LLM 看不到 scene → 退化为 V8-hybrid 时代的盲写行为。
没数据比错数据好。

## 3. LLM Prompt 注入格式

`summarize_for_prompt` 渲染成一行一 entity，紧凑可读：

```
# Scene snapshot (level=First, as of 2026-05-03T09:02:17.168520Z, 21 entities)
M6_Wall_N (id=17365103904614351816): pos=(0, 5, 0) rot=(0, 0, 0) scale=1
M6c_A (id=12633291239171805710): pos=(10, 10, 0) rot=(0, 0, 0) scale=1
M6_Spawn (id=11637164011240732996): pos=(0, 0, 0) rot=(0, 0, 0) scale=1
Camera (id=...): pos=(-2.3, -3.937, 1) rot=(-0.036, 0.034, -0.761) scale=1 [Camera]
Ground (id=1877149896827820795): pos=(0, 0, 0) rot=(0, 0, 0) scale=1 [Mesh, Material, PhysX Static Rigid Body, PhysX Primitive Collider]
```

`max_entities=50` 默认 cap，超了带 `+ N more entities not shown` 尾。
`is_snapshot_stale()` 1 小时阈值，过期自动加注释 `(NOTE: snapshot is
older than 1 hour — scene may have changed; treat positions as
approximate)` —— LLM 知道 freshness 状态自行决定信任程度。

## 4. 文件 layout

```
Editor/Scripts/xxproject_mcp/
  tools/scene.py                              ← 新增 (M1) scene_query 工具
  tools/__init__.py                           ← +scene 注册
  maf_pump.py                                 ← +write_scene_snapshot (M2)
                                                +pump 结尾 _safe_write_snapshot
                                                +SCENE_SNAPSHOT_RELATIVE_PATH 常量
  __init__.py                                 ← +refresh_snapshot() shortcut (M2)
Editor/Scripts/bootstrap.py                   ← +启动时 write_scene_snapshot (M2)

maf/code/xxproject_maf/
  tools/scene_snapshot.py                     ← 新增 (M3) MAF 端 reader
                                                read_snapshot / summarize_for_prompt /
                                                is_snapshot_stale
  supervisors/llm_specialist.py               ← +inject_scene_snapshot field (M3)
                                                +_scene_context_text 方法
                                                +prompt 注入位
  supervisors/prompt_library.py               ← +DEFAULT_SCENE_SNAPSHOT_ROLES (M3)
                                                +scene_snapshot_roles 参数
                                                +per-role inject_scene_snapshot
```

## 5. 5 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | `tools/scene.py` scene_query 工具（friendly 名 + transform） | +18 | `94ebfca` |
| M2 | pump-end snapshot + bootstrap snapshot + refresh shortcut | +14 | `670dc09` |
| M3 | MAF 端 reader + summarize + LLMSpecialist 注入 | +30 | `f9295b8` |
| M4 fix #1 | 加 transform gate（基于 HasComponentOfType） | +2 | `7ff1182` |
| M4 fix #2 | 撤 gate + 改用 friendly type names（live 暴露的 bug） | tests refactored | `7a42afb` |
| M4 live | end-to-end PASS：M9_NextToA 在 (13,10,0) | — | `72e103f`（MAF 自动 commit） |
| M5 | 本文档 + memory | — | (本 commit) |

### M4 暴露的 2 个 live bug

诚实记录：M4 不是一次跑通，每次 live verify 带回一个 bug：

1. **Headless boot snapshot 上 root entity 的 scale=3.26e+34**
   —— root 没 TransformComponent，`GetWorldUniformScale` 返垃圾。
   第一版 fix：加 HasComponentOfType("TransformComponent") gate
   + scale 健全性 clamp（commit `7ff1182`）

2. **First level snapshot 21/21 entities transform=null**
   —— 上面 fix 太严：原来 EditorComponentAPI 的
   `BuildComponentTypeNameListByEntityType` 返**friendly display name**
   ("Mesh" 不是 "MeshComponent"), 而 `TransformComponent` 实际**根本不在**
   这个 enum 里（Editor 隐式添加，绕过了 component-descriptor 系统）。
   gate 一直 False → 所有 entity 的 transform 都被 drop。
   第二版 fix：撤 gate，全部撤换 INTERESTING_COMPONENT_TYPES 为 friendly
   name，光靠 scale clamp 兜底（commit `7a42afb`）

3. **Live B 端到端**：feature 描述 "在 M6c_A 旁边 +x 3 单位创建 M9_NextToA"
   → LLM summary `"Create M9_NextToA entity at M6c_A position + (3,0,0)"`
   → mcp_batch position `[13, 10, 0]` = M6c_A (10,10,0) + (3,0,0)
   → user pump → entity 真在 (13,10,0) 创建 + level_save + self_verify
   1/1 → MAF auto-commit `72e103f`

## 6. 失败模式 cheat sheet

| 现象 | 在哪修 | 状态 |
|---|---|---|
| snapshot 文件不存在 | bootstrap 启动时写 + pump 末尾写；refresh_snapshot() 手动 | ✓ |
| snapshot ok=false（scene_query 内部炸） | MAF reader return None → LLM 退化盲写 | ✓ |
| snapshot 过期（>1h） | summarize 加 stale warning 注释 | ✓ |
| snapshot schema version mismatch | reader return None → LLM 退化 | ✓ |
| snapshot JSON 烂 | reader return None → LLM 退化 | ✓ |
| Editor reload 不刷新 cache | `_ensure_tools_registered` 短路 ; 手动 reload+_reset | 部分 ✓ |
| transform=null on 全部 entities | 用 friendly name 而非 C++ class name | ✓ (M4 fix#2) |
| transform 出垃圾 scale | scale clamp [-1e9, 1e9] | ✓ |
| 第 1 task 没 snapshot | bootstrap.py 启动时写一次 | ✓ |
| LLM 不读 scene | `inject_scene_snapshot=True` per-role | ✓ |

## 7. 这个版本能 / 不能做什么

### ✅ 能做
- "在 X entity 旁边" / "对齐 Y 的 z 轴" / "复制 spawn 的位置 +5x"
  这种**相对位置** task 真能算出对的坐标
- 21 entities 渲染成 ~22 行紧凑 prompt 文本，token 成本可控
- 有 components 的 entity 列出 friendly name (`[Mesh, Material, PhysX Static Rigid Body]`)
  ——LLM 可以根据 "对没 collider 的 mesh 加 collider" 类语义做事
- 退化优雅：snapshot 缺/坏/过期/scene_query 炸，LLM 退化为盲写
- 跨 role 隔离：cpp_writer 不读 snapshot，prompt 干净

### ❌ 不能做（V9.2 候选）
- **不知道 component property**——只列 component 类名，不列具体属性
  （如 Mesh 用的是哪个 model）。"用跟 M6_Wall_N 一样的 mesh" 类
  task 仍写不出
- **TransformComponent 在 BuildComponentTypeNameListByEntityType 里看不到**——
  所以 components 列表里永远不会出现 transform。这跟 transform 字段
  是分开的两个独立信号，user 看到 `components: [Mesh]` 不能误解为
  没 transform
- **scene 数 > 50 entity 后只截前 50**——大 level 看不全。可调
  `max_entities` 但 prompt token 会爆
- **components_filter 用 friendly name 列表手动维护**——新出现的
  component 类型如果不在 INTERESTING_COMPONENT_TYPES，得人工加。
  传 `component_types_filter=null` 可以"全部"但慢
- **没有 entity-graph 关系**——子 / 父 / instance reference 之类
  关系没渲染。LLM 看不到 "M6_Spawn 和 M6_Wall_N 是兄弟节点"

## 8. 测试覆盖

```
M1 scene_query                  18 unit tests (Editor 端)
M2 write_scene_snapshot         14 unit tests
M3 scene_snapshot reader        18 unit tests (MAF 端)
   LLMSpecialist 注入           +5
   prompt_library wiring        +3
M4 live + bug fixes             refactored existing tests
                                 +2 (friendly names + scale clamp)
全套 pytest                     ~696 passed (M3 时 672 → +18 M2 → +18 M3)
```

**关键 cross-sync 测试**（在 `maf/code/tests/test_scene_snapshot.py`）：
- `test_relative_path_matches_editor_side` —— 读 Editor 源码确认 `xxproject_scene_snapshot.json` literal 在
- `test_format_string_matches_editor_side` —— 读 Editor 源码确认 `scene_snapshot/v1` 在

cross-process import 不可能（Editor 嵌入 Python vs MAF venv），所以
schema 同步靠这两个 source-text 检查兜底。

## 9. M4 live smoke 完整逻辑链（端到端 evidence）

为了证明 LLM **真的**用了 snapshot 不是巧合，记录证据链：

1. **M6c_A 在 (10,10,0)**——snapshot 文件第 22 行：
   `"name": "M6c_A", "transform": {"position": [10.0, 10.0, 0.0], ...}`

2. **MAF prompt 含这一行**——`summarize_for_prompt(snapshot)` 输出：
   `M6c_A (id=12633291239171805710): pos=(10, 10, 0) rot=(0, 0, 0) scale=1`

3. **Feature 描述**：`在 First level 中现有的 M6c_A entity 旁边
   （+x 方向 3 个单位）创建一个新 entity 叫 M9_NextToA`

4. **LLM 产 spec**：
   - `summary: "Create M9_NextToA entity at M6c_A position + (3,0,0)"`
   - `mcp_batch[0].args.position: [13, 10, 0]`
   - **= 10+3, 10, 0 = M6c_A_pos + (3,0,0)** —— LLM 算对了

5. **Pump 落地**：entity create 1/1 OK + level_save OK + self_verify
   1/1 → result ok=True

6. **MAF 自动 commit `72e103f`**：commit message 完整保留 LLM summary
   "Create M9_NextToA entity at M6c_A position + (3,0,0)"，
   First.prefab +52 行 = M9_NextToA 真在 (13,10,0)

如果 snapshot 没注入，LLM 不会知道 M6c_A 的位置，只能猜一个绝对坐标
或 refuse。新位置 = M6c_A + 偏移这种**算术** 是 snapshot 注入的硬证据。

## 10. V9.2 候选

按价值降序：

1. **Component property 注入**——读出每个 component 的关键属性
   （Mesh 的 model asset、Light 的 color、PhysX Collider 的 shape 类型）
   。让 LLM 能 "用相同 mesh"、"换成红光"

2. **Hierarchy / parent 关系**——snapshot 里加 `parent_id` + 缩进
   渲染。LLM 能 "在 M6_Spawn 下挂一个 child"

3. **Entity 互引用**——LLM 输出可以引用 snapshot 里的 entity_id
   （目前只能写位置）。需要 spec schema 升级 v2 支持
   `args.parent_id: "{{snapshot.entities[0].entity_id}}"` 这种引用

4. **Snapshot 自动 prune**——大 level 50 entity cap 太硬。可以按
   "距离 task 描述里提到的 entity 最近 N 个" 智能筛选

5. **Component types 全列**——把 INTERESTING_COMPONENT_TYPES 替换
   为 dump-once 的 build-completed 列表（Editor 启动时一次性 dump
   `BuildComponentTypeNameListByEntityType` 全集到一个常量文件）

6. **Inject 给 cpp_writer / system_designer**——某些 cpp 任务可能
   需要知道 "scene 里有哪种 entity"（如 spawner 编程要知道 spawn 类型）。
   可选打开

## 11. 关键 commit 时间线

```
94ebfca  v9.1 M1: scene_query mcp tool + 18 tests
670dc09  v9.1 M2: pump-side snapshot + bootstrap snapshot + refresh
f9295b8  v9.1 M3: LLMSpecialist injects snapshot into level_designer prompt
7ff1182  v9.1 M4 live-fix #1: transform gate + scale clamp
7a42afb  v9.1 M4 live-fix #2: drop gate, friendly type names
72e103f  [maf-task: TUip9m5] Create M9_NextToA entity at M6c_A position + (3,0,0)  ← 端到端 PASS
```

6 个 commit 落地 V9.1，其中 2 个是 M4 live smoke 暴露的 bug fix——
不是预想到的，是真跑 + 真坏 + 真修出来的。**V8-hybrid 教训第三次重申**：
单测过 ≠ live 通；fake_azlmbr 看不到真 build 的 type-name 形态、
看不到没 TransformComponent 的 entity 行为。每个新通路都需要一次 live
smoke 收口。
