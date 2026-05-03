# V9.7 — component_add LLM 教学（capstone）

> 状态：M1-M5 全完成。**V9.x 首次"queue feature → 等 auto-commit"
> 零干预端到端流程**：commit `bd02de9` (V97_Spotlight + Light + Intensity=200)
> 一次 attempt 通过，state 不卡，72s elapsed。
> 配套读 V9.5 (component property 读) + V9.4 (forward-refs) + V9.6
> (state machine 鲁棒化)。

## 0. 这个版本解决什么

V8-hybrid → V9.6 整个开发期，LLM 写的 spec **99% 是 `entity_create`**。
所有创建的 entity 都是**纯空壳**——transform 有但没 mesh / 没
collider / 没 light，**viewport 里看不见**。`component_add` 工具
代码早写好了（v0 阶段，`tools/component.py`），但**从来没 live 测
过**，prompt 也没教 LLM 用。

V9.7 把 component_add 真打通：
1. **prompt 改造**：教 LLM 写 component_add op + 列具体可用 friendly
   type names + key property paths
2. **live verify** + **defensive 修两个 binding bug**（M3）
3. **scope 缩小**：只 ship primitive 类型（int/float/bool/string-typed），
   complex 类型（Vector3 / Asset / Color / Quaternion）发现是 V9.8 候选
4. **首次零干预 demo**：LLM 一次 attempt 写对 + pump OK + auto-commit
   + state 干净

## 1. 总体架构

```
V9.5 snapshot (component_properties) → LLM prompt:
  Ground (id=18...): pos=(0,0,0) [Mesh, Material, PhysX Mesh Collider]
    Mesh.Controller|Configuration|Mesh Asset = "{0CD745C0-...}:10904372"
    Mesh.Controller|Configuration|Sort Key = "0"
    Light.Controller|Configuration|Intensity = "100.0"

LLM (V9.7 prompt 改造) writes spec:
  mcp_batch:
    - {tool: entity_create, args: {name: "MySpot", position: [10,10,5]}}
    - {tool: component_add, args: {
        entity_id: "{{op[0].entity_id}}",      ← V9.4 forward-ref
        component_type: "Light",                ← V9.5 friendly name
        properties: {
          "Controller|Configuration|Intensity": 200.0    ← V9.7 primitive
        }
      }}

Pump (V9.4 + V9.7 binding fixes):
  op[0]: entity_create → entity_id "abc123"
  op[1]: component_add:
    1. _eid_from_str("abc123") via V9.2 walk fallback → real EntityId
    2. _resolve_component_type_id("Light") via V9.7 defensive
       (try IsValid / fall back bool) → real Uuid
    3. AddComponentsOfType(eid, [tid]) → AZ::Outcome<vector<pair>>
    4. _comp_id_to_str(pair) via V9.7 defensive
       (int → ToString-if-callable → repr) → string
    5. SetComponentProperty(pair, "Controller|...Intensity", 200.0) ✓
  level_save + verify ✓
```

## 2. M2 + M3 live preheat 揭的 binding bugs

### Bug 1: `_comp_id_to_str` 的 `'NoneType' object is not callable`

```python
# pre-V9.7
def _comp_id_to_str(comp_id):
    try:
        return str(int(comp_id))
    except (TypeError, ValueError):
        return comp_id.ToString()
```

`comp_id` is `EntityComponentIdPair` 在这个 build。`int(pair)` raise
TypeError → fallback `pair.ToString()`. Either:
- `pair.ToString` attribute 不存在 → AttributeError (也会 propagate)
- `pair.ToString` 存在但是 None → 调用 None() 抛 `TypeError: 'NoneType' object is not callable`

### Bug 2: `_resolve_component_type_id` 的 `tid.IsValid()`

```python
# pre-V9.7
if not type_ids or not type_ids[0] or not type_ids[0].IsValid():
    raise ValueError(...)
```

`tid` is `AZ::Uuid`. C++ side用 `IsNull()` 不是 `IsValid()`，binding
未必 expose `IsValid` 给 Python。V9.5 的 `_resolve_type_id_map`
已经修了同样问题（try/except + bool 回落），但 `_resolve_component_type_id`
是 v0 时期写的没 follow-up 改。

### Fix（M3 commit `eeed1a5`）

两个函数都按 V9.5 模板加 defensive 级联：

```python
# _comp_id_to_str: int → ToString (callable check) → repr
def _comp_id_to_str(comp_id):
    if comp_id is None: return ""
    try: return str(int(comp_id))
    except (TypeError, ValueError): pass
    fn = getattr(comp_id, "ToString", None)
    if callable(fn):
        try: return str(fn()).strip("[]")
        except Exception: pass
    return repr(comp_id)

# _resolve_component_type_id: try IsValid, fall back to bool
try:
    valid = tid.IsValid()
except (AttributeError, TypeError):
    valid = bool(tid)
```

Result: `_comp_id_to_str` 渲染 EntityComponentIdPair 为
`"<EntityComponentIdPair via PythonProxyObject at 0x...>"` (repr fallback,
不漂亮但够用 + 不崩)；`_resolve_component_type_id` 接收 Uuid 不抛。

## 3. Property 类型支持范围（V9.7 ship vs V9.8 候选）

Live preheat 测了 4 种 property 类型：

| 类型 | 例子 | V9.7 状态 |
|---|---|---|
| 无 properties (默认值) | Light, Mesh | ✅ ship |
| float primitive | `Intensity: 50.0` | ✅ ship |
| int primitive | `Sort Key: 5` | ✅ ship (推测，未实测) |
| bool primitive | `Use Shadows: true` | ✅ ship (推测) |
| string-typed primitive | path / name string | ✅ ship (推测) |
| **Vector3 string** `"(x=2,y=2,z=2)"` | `Box Dimensions` | ❌ V9.8: 需 `azlmbr.math.Vector3(x,y,z)` |
| **Asset reference** `"{UUID}:N"` | `Mesh Asset` / `Material Asset` | ❌ V9.8: 需 `azlmbr.asset.AssetId(uuid, subId)` |
| **Color RGBA** `"(r,g,b,a)"` | `Light Color` | ❌ V9.8: 需 `azlmbr.math.Color` |
| **Quaternion** | `Collider Rotation` | ❌ V9.8: 需 `azlmbr.math.Quaternion` |

错误信息一致：`SetComponentProperty failed: SetProperty - value type cannot be converted to the property's type.`

C++ side `SetComponentProperty` 接 `AZStd::any`，**只接受**与 property
真实 C++ 类型匹配的 marshalled object。Python string 永远不会被
auto-unmarshal 成 Vector3 / Asset / Color / Quaternion。

V9.8 候选：在 `_set_property` 里加 type-aware 值转换（看 property
expected type 后构造对应 azlmbr 对象）。

## 4. 文件 layout

```
maf/code/prompts/
  level_designer.md              ← M1 + M3 prompt 改造（component_add 教学
                                    + primitive scope + 反例列表）

Editor/Scripts/xxproject_mcp/tools/
  component.py                   ← M3 defensive _comp_id_to_str +
                                    _resolve_component_type_id
```

零新文件（V9.7 改的都是已存在的代码）。

## 5. 5 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | `level_designer.md` 加 component_add 教学 + worked example | (text only, 713 仍过) | `e714dcc` |
| M2 | hand-craft preheat spec：4 ops 测 Mesh add | — | (no code, found bugs) |
| M3 | defensive `_comp_id_to_str` + `_resolve_component_type_id` + prompt 缩 scope to primitives | (8 既有 component tests 仍过) | `eeed1a5` |
| M4 | live B：LLM 写对 V97_Spotlight + Light + Intensity=200，**single attempt** + auto-commit | — | `bd02de9` (auto) |
| M5 | 本文档 + memory | — | (本 commit) |

**Live bug count: 2** (M2 暴露)
- `_comp_id_to_str` NoneType callable
- `_resolve_component_type_id` 隐含 Uuid IsValid 不存在

**Property 类型限制: 4** (Vector3 / Asset / Color / Quaternion → V9.8)

## 6. M4 端到端证据

```
$ maf add "..."   (queue feature FmeZrbl)
$ maf/run_maf.bat run --no-build --no-editor-boot
[main_loop] auto-recovery: marked 0 stranded task(s) ...   (clean state from V9.6)

Queued feature ...
⏸  Task T00ppPV pending Editor pump.
   In Editor Python Console, run:
     >>> import xxproject_mcp; xxproject_mcp.pump()
   Polling for result every 5.0s (timeout 600.0s)...
   ✓ result received (batch 2 ops, level_save=OK, verify 1/1)

MainLoop done. features=1 tasks=1 verified=1 blocked=0 elapsed=72.1s
task_id  state     attempts  blocked_by
-------  --------  --------  ----------
T00ppPV  verified  1         -
```

Git auto-commit `bd02de9`: "Create V97_Spotlight entity with Light
component at (70,70,5) intensity 200". Single attempt, state clean,
no manual intervention.

LLM spec content（spec/T00ppPV.attempt1.spec.json）：
```json
{
  "mcp_batch": [
    {"tool": "entity_create", "args": {"name": "V97_Spotlight", "position": [70, 70, 5]}},
    {"tool": "component_add", "args": {
      "entity_id": "{{op[0].entity_id}}",
      "component_type": "Light",
      "properties": {"Controller|Configuration|Intensity": 200.0}
    }}
  ]
}
```

完美应用 V9.4 forward-ref + V9.5 friendly type name + V9.7 primitive
property + V9.6 atomic state save。**V9.x 5 个版本叠加成功**。

## 7. 失败模式 cheat sheet

| 现象 | 在哪修 | 状态 |
|---|---|---|
| `component_add` 不带 properties → `'NoneType' object is not callable` | M3 `_comp_id_to_str` 防御 | ✓ |
| `_resolve_component_type_id` Uuid 没 IsValid → 抛 | M3 try/except + bool 回落 | ✓ |
| `properties: {Mesh Asset: "{UUID}:N"}` → fail "value type cannot be converted" | V9.8 候选: type-aware coercion | ⏳ |
| `properties: {Box Dimensions: "(x=2,y=2,z=2)"}` → 同上 | 同上 | ⏳ |
| LLM 写 C++ class name (`MeshComponent`) | prompt 明文教 friendly name + 反例 | ✓ |
| LLM 不知道用 component_add (V9.6 之前没人教) | M1 worked example + 6-行典型 batch | ✓ |
| component_id 渲染丑 (`<...PythonProxyObject at 0x...>`) | 是 repr fallback；不影响功能；V9.8 改 EntityComponentIdPair render | cosmetic |

## 8. 这个版本能 / 不能做什么

### ✅ 能做
- LLM 一个 task 造**真有视觉/光照/物理**的 entity（不再纯空壳）
- 配 primitive property（float/int/bool）：
  - Light Intensity / Use Shadows
  - Mesh Sort Key / Use ray tracing
  - Collider Trigger
  - 等等
- 端到端零干预：feature → LLM → spec → pump → auto-commit

### ❌ 不能做（V9.8 候选）
- **设 Vector3 / Asset / Color / Quaternion property** —— 主要是
  Mesh Asset（最想要的）、Light Color、Box/Sphere/Capsule 维度。
  `_set_property` 需要 type-aware coercion。
- **用现有 entity 的 mesh asset 复制创新 entity** —— 因为 Mesh Asset
  是 Asset type, V9.7 写不了 → LLM 只能 add Mesh component 不带
  properties → 引擎给默认（通常是错的）。**最大缺口** 待 V9.8
- **Material slot 指派** —— Material 的 slot/asset properties 也是
  Asset type，同上
- **GetComponentProperty 后 SetComponentProperty 形成"复制"操作** ——
  read 和 write 都要不同处理：read 拿 string 渲染（V9.5 OK），
  write 收 string 不工作（V9.7 限 primitive）

## 9. 测试覆盖

```
M1 prompt update             (text only, 713/713 既有 MAF tests 仍过)
M2 live preheat              (no code change)
M3 defensive component fixes (8/8 既有 test_component_tools.py 仍过)
M4 live LLM full B           (no test code, real evidence in git)
```

V9.7 没加新单元测试 —— 修都是 defensive 在 except 里加 fallback，
原 happy path 不变；新行为靠 live test 验证。

## 10. V9.8 候选

按价值降序：

1. **Type-aware property coercion** —— 让 `_set_property` 看 property
   expected C++ type（可能要 BuildComponentPropertyTreeEditor 查），
   把 Python string → 对应 azlmbr 对象（Vector3 / AssetId / Color /
   Quaternion）。**最大** 解锁：Mesh Asset、Light Color 等
2. **Asset registry query tool** —— `asset_lookup(uuid)` → asset path /
   type / size，让 LLM 拿 UUID 后能 verify
3. **EntityComponentIdPair 漂亮 render** —— 现 repr fallback `<...0x...>` 丑
4. **`component_remove` LLM 教学** —— V9.7 加 component，对应也该能 remove
5. **`prefab_instantiate` LLM 教学** —— "用现有 prefab 复制" 是 Mesh
   Asset 替代方案。当前 prompt 提了 prefab_instantiate 但没 worked example

## 11. 关键 commit

```
e714dcc  v9.7 M1: level_designer prompt teaches component_add
eeed1a5  v9.7 M2+M3 live-fix: defensive component_add + scope to primitive properties
bd02de9  [maf-task: T00ppPV attempt 1/5] Create V97_Spotlight entity with Light component
(本)     v9.7 M5: docs/V9_7_component_add.md
```

V9.7 是 V9.x 系列**第 7 个 feature pass**。**首次"single attempt
+ zero manual intervention" 端到端通**——之前 V9.x 系列每个版本至少
一次 TaskStop / state stuck / clean stuck 干预。V9.6 的 atomic
transition + auto-recovery 终于让 dev loop 真顺。
