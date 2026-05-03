# V9.5 — component property reading

> 状态：M1-M5 全部完成，1 个 live noise-filter 修复（M3）。Live B
> verified：LLM 自主从 snapshot 读 Ground 的 Mesh Asset UUID 前 8 字符
> 写进新 entity 名字 `V95_RefMesh_0CD745C0`，pump 真创建该 entity。
> 配套读 V9.1（snapshot 基础）+ V9.2（hierarchy）+ V9.4（forward refs）。

## 0. 这个版本解决什么

V9.4 之前 LLM 看到 snapshot 里每个 entity 的 component 列表（"Ground
有 Mesh + Material + PhysX Static Rigid Body + PhysX Primitive
Collider"），但**看不到** component 的属性。结果：

- 没法写"用跟 Ground 一样的 Mesh Asset 做新地面"——不知道 Ground 用的
  哪个 mesh
- 没法写"做一个跟 Ground 一样大小的 collider 区域"——不知道 Box 维度
- 没法写"换 Light 的颜色到红"——不知道当前是什么颜色

V9.5 把 component 的关键属性塞进 snapshot：

```
Ground (id=...): pos=(0, 0, 0) rot=(0, 0, 0) scale=1 [Mesh, Material, PhysX Static Rigid Body, PhysX Primitive Collider]
  Mesh.Controller|Configuration|Mesh Asset = "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:10904372"
  Mesh.Controller|Configuration|Use ray tracing = "True"
  PhysX Primitive Collider.Shape Configuration|Box|Dimensions = "(x=512.0, y=512.0, z=1.0)"
  PhysX Primitive Collider.Collider Configuration|Trigger = "False"
  ...
```

LLM 现在能引用 `0CD745C0` UUID / `(512, 512, 1)` Box 维度等真值做 task。

## 1. 总体架构

```
Pump 端 scene_query (include_component_properties=True 默认):

  for each entity:
    for each component name detected (V9.2 HasComponentOfType walk):
      pair = GetComponentsOfType(eid, type_id).GetValue()[0]
        ↑ EntityComponentIdPair handle the binding can pass back to bus
      paths = BuildComponentPropertyList(pair)
        ↑ list of dot-paths like "Controller|Configuration|Mesh Asset"
      for each path:
        IF "Stats|" in path: skip                       (V9.5 M3 noise filter)
        value = GetComponentProperty(pair, path).GetValue()
        s = _stringify_property_value(value)
          ↑ None / "" / sentinel (4294967295 / 18446744073709551615) /
            string containing "PythonProxyObject" / NaN → return None
            (caller skips path)
          ↑ otherwise: native types pass through, lists comma-joined,
            objects try ToString → repr fallback. Cap 200 chars.
        IF s is None: skip
        component_properties[comp_name][path] = s

  entity entry now has:
    components: ["Mesh", "Material", ...]
    component_properties: {"Mesh": {"path": "value"}, ...}

MAF 端 summarize_for_prompt (V9.5 render upgrade):
  _render_entity 现在返回 list[str] 而不是 single str:
    [headline, "  Mesh.path = \"value\"", "  Material.path = ..."]
  _render_tree 把 depth-prefix 加到每行，property line 缩在 entity 下

Result: LLM prompt 含完整 entity tree + 每 component 真 property 数据。
```

## 2. snapshot file 新字段

V9.4 snapshot：
```json
{"name": "Ground", "components": ["Mesh", "Material"]}
```

V9.5 snapshot（增量）：
```json
{
  "name": "Ground",
  "components": ["Mesh", "Material", "PhysX Static Rigid Body", "PhysX Primitive Collider"],
  "component_properties": {
    "Mesh": {
      "Controller|Configuration|Mesh Asset": "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:10904372",
      "Controller|Configuration|Use ray tracing": "True",
      ...
    },
    "Material": {
      "Default Material|Material Asset": "{00000000-0000-0000-0000-000000000000}:0",
      ...
    },
    "PhysX Primitive Collider": {
      "Shape Configuration|Box|Dimensions": "(x=512.0,y=512.0,z=1.0)",
      ...
    }
  }
}
```

V9.4 之前的 snapshot 没 `component_properties` 字段 —— MAF reader
处理"missing field"等同于"empty"，render 不变（backwards compat）。

## 3. LLM Prompt 新格式（property 缩在 component 下）

V9.4 flat-but-tree 形式：
```
Ground (id=18...): pos=(0, 0, 0) ... [Mesh, Material, ...]
```

V9.5 加 property 子行：
```
Ground (id=18...): pos=(0, 0, 0) rot=(0, 0, 0) scale=1 [Mesh, Material, PhysX Static Rigid Body, PhysX Primitive Collider]
  Mesh.Controller|Configuration|Mesh Asset = "{0CD745C0-...}:10904372"
  Mesh.Controller|Configuration|Use ray tracing = "True"
  Mesh.Controller|Configuration|Sort Key = "0"
  ...
  PhysX Primitive Collider.Shape Configuration|Box|Dimensions = "(x=512.0,y=512.0,z=1.0)"
  PhysX Primitive Collider.Collider Configuration|Trigger = "False"
  ...
```

子行渲染规则：
- 缩 entity 一层（默认 2 空格）
- 格式 `<comp_name>.<path> = <value>`
- 字符串 quote，int/float/bool 原生
- **空值 / None 跳过**（V9.4 时已加；V9.5 这条仍工作）

## 4. 文件 layout

```
Editor/Scripts/xxproject_mcp/
  tools/scene.py                    ← +include_component_properties arg
                                     +_read_component_properties helper
                                     +_stringify_property_value 改返
                                       Optional[str]，None=skip path
                                     +"Stats|" 路径过滤 (M3 noise fix)
                                     +noise pattern (PythonProxyObject /
                                       sentinel / NaN) 过滤
  tests/test_scene_query.py         ← +8 V9.5 tests (component
                                       properties + noise filter)
  tests/conftest.py                 ← +GetComponentsOfType in fake

maf/code/xxproject_maf/
  tools/scene_snapshot.py           ← _render_entity 返 list[str]
                                       (was str)
                                     _render_tree 适配 list 输出
                                     +_fmt_prop_value (quote string,
                                       passthrough number/bool)
  tests/test_scene_snapshot.py      ← +7 V9.5 property render tests
```

## 5. 5 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | `scene_query.include_component_properties` + helpers | +7 | `2244a95` |
| M2 | snapshot writer 默认开 + MAF render 改 list[str] | +7 | `fa1e6c1` |
| M3 live-fix | noise filter (PythonProxyObject / sentinel / Stats) | +1 | `c8aa971` |
| M4 live B | LLM 真读 Ground.Mesh Asset UUID 写进 entity 名 (`V95_RefMesh_0CD745C0`) | — | (TIbUsCD spec + V95 entity 真在场景) |
| M5 | 本文档 + memory | — | (本 commit) |

### M3 live-fix 暴露的 noise

第一次 live snapshot 后看 Ground.Mesh：30+ 个 path，半数是噪音。
列出实际看到的 4 类噪音 + filter 处理：

1. **PythonProxyObject 占位符** —— `"<AZStd::any via PythonProxyObject at 0x...>"`，AZStd::any sub-dict 不能 unwrap，对 LLM 0 价值
2. **Sentinel 值** —— `4294967295` (uint32 max), `18446744073709551615`
   (uint64 max) 表"未设置"
3. **`Stats|` 前缀路径** —— Tri Count / Vert Count / Mesh Count，
   只读诊断
4. **NaN 浮点** —— 偶尔出现

修复后 Ground 仍然 ~48 行 useful properties（Mesh 18 / Material 11 /
Collider 19 / RigidBody 0），全是真值（asset UUID / 维度 / 配置 bool）。

### M4 端到端证据

Feature: "查 Ground 的 Mesh Asset UUID（snapshot 里 component_properties
能看到），创建一个新 entity 叫 V95_RefMesh_<UUID 前 8 字符> 在 (50, 50, 0)。"

LLM spec：
- summary: "Read Ground Mesh UUID and create V95_RefMesh entity at (50,50,0)"
- entity name: `V95_RefMesh_0CD745C0` ← Ground.Mesh.Mesh Asset UUID
  `{0CD745C0-6AA8-569A-A68A-73A3270986C4}` 的前 8 字符

Pump：1/1 ops + verify 1/1 + 真 entity 在 (50, 50, 0)。

LLM 真做了 cross-reference：snapshot 里读一个 component property →
用进 batch 里另一个 op 的参数。这是 V9.5 全功能闭环的硬证据。

## 6. 失败模式 cheat sheet

| 现象 | 在哪修 | 状态 |
|---|---|---|
| snapshot 无 component_properties 字段 | scene_query include_component_properties 默认 False，需开；write_scene_snapshot 显式 pass True | ✓ |
| properties 全是 PythonProxyObject 噪音 | M3 _stringify 过滤 + skip path | ✓ |
| properties 含 sentinel 值 | M3 同上 | ✓ |
| 读不到 Stats / 诊断 paths | 设计如此（M3 explicit filter） | ✓ |
| MAF render 不显示 properties | _render_entity 返 list[str] + _render_tree 走 list 适配 | ✓ |
| V9.4 老 snapshot 没 properties field | render silent skip （field 缺 → 不渲染） | ✓ |
| Per-pump 加 1-3s 成本 | 接受 (V9.5 motivating value 需要数据在那) | ✓ |
| LLM 引用 entity_id 而 entity 还没创建 | V9.4 forward-refs (`{{op[N].field}}`) | ✓ (上版) |
| MAF state 反复 stuck IN_PROGRESS / FAILING | V9.3 `clean stuck` CLI 一行清理 | partial ✓ |

## 7. 这个版本能 / 不能做什么

### ✅ 能做
- LLM 引用现有 entity 的真 component 配置（asset UUID / 维度 / 颜色 / 等）
- "用跟 Ground 一样 Mesh Asset" 类 task — 至少 LLM 能读到那个 UUID
  写进 spec
- 跨 component 推理（"Ground 的 collider 是 Box 512x512x1，给新地面也
  做这么大"）
- 全链路证据：snapshot 真有 → prompt 真灌 → LLM 真读 → spec 真用 →
  pump 真落地

### ❌ 不能做（V9.6+ 候选）
- **`component_add` + property setting 的 LLM 教学** —— 当前 LLM
  spec 只用 entity_create。要 LLM 写 `component_add` op + properties
  dict，prompt 里需要更多教学，且要 live verify component_add 真 work
  (V9.x 都没 live test 过 component_add)
- **Asset UUID 反向查 path** —— LLM 拿到 UUID
  `{0CD745C0-...}` 但不知道对应的 .azmodel 文件在哪。需要 asset
  registry query tool
- **Properties cap 智能化** —— 现 Ground 有 48 行 properties。10 entity
  有 components → 480 行 prompt token。当 level 大 → 需要按 component
  类型选 top-N 关键 property（Mesh: just Mesh Asset, Light: Color +
  Intensity, etc.）
- **State machine 还会卡** —— V9.5 M4 期间又两次 manual `clean stuck`。
  V9.3 helper 必备但根因（TaskController 的 mark VERIFIED 没在 git
  commit 之后立即原子保存）没修。V9.6 候选

## 8. 测试覆盖

```
M1 scene_query                  +7 tests (Editor)
M2 snapshot writer + render     +7 tests (MAF)
M3 noise filter                 +1 test (Editor)

xxproject_mcp suite             178 → 186 (+8)
maf suite                       688 → 695 (+7)
```

## 9. 关键 commit

```
2244a95  v9.5 M1: scene_query include_component_properties
fa1e6c1  v9.5 M2: snapshot writer + MAF render include properties
c8aa971  v9.5 M3 live-fix: noise pattern filter
472f975  [maf-task: TSQr7E5 attempt 4/5] V94_Group hierarchy (V9.4 retry, accidental)
(本)     v9.5 M5: docs/V9_5_component_properties.md
```

V9.5 是 V9.x 系列第 5 个 feature pass。全 6 个 V9.x V9.0 候选剩
**1 个**（state machine 鲁棒化 — V9.6 候选）。

## 10. V9.6 候选

按价值降序：

1. **`component_add` LLM 教学 + live verify** —— V9.5 让 LLM 看到
   component property，下一步是让它**写**新 entity 的 component 配置。
   prompt 加 `component_add` 例子 + first live test of that path
2. **Top-N property 选择** —— 现 Ground 48 行。按 component type 各
   挑 5-10 关键 path（Mesh: Mesh Asset; Light: Color, Intensity;
   Box Shape: Dimensions; etc.）。需要 curated whitelist per type
3. **TaskController state-save 原子化** —— git commit + mark VERIFIED
   两步合一个 transaction，避免 V9.x 反复 stuck。需要看
   `task_controller.py::run_one_task` 的 sequence
4. **Asset registry query tool** —— `asset_lookup(uuid)` → asset path
   /  type / size。让 LLM 拿 UUID 后能验证它是 mesh / texture / 哪种
5. **Snapshot diff 渲染** —— 长 level snapshot 完整发太贵。可以 cache
   "上次发的版本"，本次只 send delta（new entity / changed transform /
   ...）

## 11. 关键 commit 时间线

```
2244a95  M1: scene_query include_component_properties
fa1e6c1  M2: snapshot writer + MAF render include properties
c8aa971  M3 live-fix: noise pattern filter
(M4 是 LLM run 本身，没新 commit；TIbUsCD result 在 mcp_queue)
(本)     M5: docs/V9_5_component_properties.md
```

3 个 commit + 1 live-fix + 1 doc = V9.5 完整。**Live bug**: 1 个
（noise patterns），比 V9.2 的 3 个少，跟 V9.4 持平。binding 形态坑
V9.2/V9.3 都填了；V9.5 唯一的"现实坑"是数据形态而非 API 形态。
