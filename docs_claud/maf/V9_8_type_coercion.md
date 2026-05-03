# V9.8 — type-aware property coercion (V9.x grand capstone)

> 状态：M1-M5 全部完成。**零 live bug**。Live verified：LLM 自己写
> spec `Mesh Asset = "{0CD745C0-...}:10904372"`（Ground 的 UUID），
> pump 端 coercer 转成 `azlmbr.asset.AssetId(uuid, 10904372)` →
> SetComponentProperty 接收，V98_NewGround 真有跟 Ground 一模一样的
> mesh 几何。Single attempt + auto-commit `f083351` + 53s elapsed。
> 配套读 V9.5 (snapshot 读 properties) + V9.7 (component_add) +
> V9.4 (forward-refs)。

## 0. 这个版本解决什么

V9.7 让 LLM 真用 `component_add` 但**只能 set primitive 类型**（int /
float / bool）—— Vector3 / Asset / Color / Quaternion 都被引擎拒收
"value type cannot be converted to the property's type"。

具体后果：LLM **没法说**"用 Ground 同款 mesh 做新地面"——Mesh Asset
是 Asset reference type，spec 里的字符串引擎不认。**LLM 只能造**
带默认 cube mesh 的 entity。

V9.8 加 **pattern-match coercion**：`_set_property` 看 string value
形态，按 V9.5 snapshot reader 输出的 4 种格式自动构造对应 azlmbr
对象再传给 SetComponentProperty。LLM 从 snapshot 抄 UUID 字符串，
pump 自动转成 AssetId 对象，引擎接受。

V9.8 是 **V9.x 的 capstone of capstones** ——之前 7 个版本叠加成
"LLM 看场景 + 写带 component 的 entity + 配 primitive props"，V9.8
解锁"真复用现有 asset / 维度 / 颜色"。

## 1. 总体架构

```
V9.5 snapshot reader emits property values as strings:
  Mesh.Mesh Asset = "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:10904372"
  PhysX Box Dim   = "(x=512.0,y=512.0,z=1.0)"
  Light Color     = "(r=1.0,g=0.0,b=0.0,a=1.0)"
  Coll Rotation   = "(x=0,y=0,z=0,w=1)"

V9.8 _coerce_value_for_set runs at SetComponentProperty time:
  string?
    matches r"^\{[0-9A-Fa-f-]+\}:\d+$"      → azlmbr.asset.AssetId(uuid, sub_id)
    matches r"^\(x=..,y=..,z=..,w=..\)$"     → azlmbr.math.Quaternion(x,y,z,w)
    matches r"^\(x=..,y=..,z=..\)$"          → azlmbr.math.Vector3(x,y,z)
    matches r"^\(r=..,g=..,b=..,a=..\)$"     → azlmbr.math.Color(r,g,b,a)
    none of the above                        → string passthrough
  not a string                               → passthrough

Quaternion regex MUST be tried before Vector3 — they share the
"(x=..,y=..,z=..)" prefix. Matching Vector3 first would silently
drop the w component.

Snapshot reader (V9.5) and coercer (V9.8) are mirror-image:
read emits these shapes, write accepts them. LLM doesn't construct
azlmbr objects; pump does it transparently from the LLM's strings.
```

## 2. 4 个 azlmbr 构造器签名（live verified, all worked first try）

| Type | azlmbr Python construction |
|---|---|
| Vector3 | `az.math.Vector3(x, y, z)` |
| Quaternion | `az.math.Quaternion(x, y, z, w)` |
| Color | `az.math.Color(r, g, b, a)` |
| AssetId | `az.asset.AssetId(uuid_str, sub_id)` ✓ first try |

V9.8 M1 写了三种 fallback path 给 AssetId（试 `from_string` /
`create_string` / `CreateString`），都没用上——原始 `(uuid_str,
sub_id)` 签名直接成功。

## 3. Coercion 例子

LLM 写 spec：
```json
{
  "tool": "component_add",
  "args": {
    "entity_id": "{{op[0].entity_id}}",
    "component_type": "Mesh",
    "properties": {
      "Controller|Configuration|Mesh Asset": "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:10904372"
    }
  }
}
```

Pump 处理：
1. `_set_property(comp_id, "Controller|Configuration|Mesh Asset", "{0CD745C0-...}:10904372")`
2. `_coerce_value_for_set(az, "{0CD745C0-...}:10904372")`：
   - 不是 None / 是 string
   - 不匹配 quaternion / vector3 / color
   - 匹配 `_RE_ASSET` (`{UUID}:N`)
   - 调 `_construct_asset_id(az, "0CD745C0-6AA8-569A-A68A-73A3270986C4", 10904372)`
   - 返回 `az.asset.AssetId("0CD745C0-...", 10904372)` 对象
3. `SetComponentProperty(comp_id, path, AssetId_object)` —— 引擎接受
4. V98_NewGround 现在有跟 Ground 同款 mesh asset

## 4. Defensive cascade

每个 constructor wrapper 内置 fallback：

```python
def _construct_asset_id(az, uuid_str, sub_id):
    asset_mod = getattr(az, "asset", None)
    if asset_mod is None:
        raise RuntimeError("azlmbr.asset module not exposed in this build")
    aid_cls = getattr(asset_mod, "AssetId", None)
    if aid_cls is None:
        raise RuntimeError("azlmbr.asset.AssetId not exposed in this build")
    try:
        return aid_cls(uuid_str, sub_id)
    except Exception:
        pass
    # Try alternative constructors before giving up
    for fn_name in ("from_string", "create_string", "CreateString"):
        fn = getattr(aid_cls, fn_name, None)
        if callable(fn):
            try:
                return fn(f"{{{uuid_str}}}:{sub_id}")
            except Exception:
                continue
    raise RuntimeError(...)
```

Constructor 失败 → `_coerce_value_for_set` 整个 try/except 兜住 →
返回原 string → SetComponentProperty 拒收 → 错误信息**同时**说原
string 和我们 coerced into 的类型，便于 debug。

## 5. 文件 layout

```
Editor/Scripts/xxproject_mcp/
  tools/component.py             ← +import re
                                    +_RE_{ASSET, VECTOR3, QUATERNION, COLOR}
                                    +_coerce_value_for_set
                                    +_construct_{vector3, quaternion, color, asset_id}
                                    +_set_property 调 _coerce 后再 SetComponentProperty
  tests/conftest.py              ← +_Quaternion / _Color / _AssetId 假类
                                    +math.{Quaternion,Color} / asset.AssetId
                                       on the stub
  tests/test_component_tools.py  ← +10 V9.8 coercion tests

maf/code/prompts/
  level_designer.md              ← V9.7 V9.8 限制改为 V9.8 unlock：
                                    + 4 类型 shape table
                                    + worked example "Ground 同款 mesh"
                                    + property table 加 Color / Mesh Asset /
                                       Box Dimensions / Rotation
```

## 6. 5 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | `_coerce_value_for_set` + 4 constructor wrapper + tests | +10 | `5845625` |
| M2 | live preheat: 8-op spec 测 4 类型 → 全 OK | — | (no code) |
| M3 | (合并 M2): zero binding bug, prompt 改 unlock | (text only, 713 仍过) | `bc67a50` |
| M4 | live B：LLM 用 Ground UUID 做 V98_NewGround，single attempt + auto-commit | — | `f083351` (auto) |
| M5 | 本文档 + memory | — | (本 commit) |

**Live bug count: 0** —— V9.x 第三个零 bug 版本（V9.3 / V9.6 / V9.8）。
说明 V9.5 snapshot reader 的 stringification + V9.8 coercer 的 pattern
match 设计**完全镜像**，binding API 也都按预期工作。

## 7. M4 端到端证据

LLM spec (TVw0ZLT)：
```json
"summary": "Create V98_NewGround entity with Mesh component at (90,90,0)",
"mcp_batch": [
  {"tool": "entity_create", "args": {"name": "V98_NewGround", "position": [90, 90, 0]}},
  {"tool": "component_add", "args": {
    "entity_id": "{{op[0].entity_id}}",
    "component_type": "Mesh",
    "properties": {
      "Controller|Configuration|Mesh Asset":
        "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:10904372"  ← 直接抄 snapshot
    }
  }}
]
```

Pump 处理：2/2 ops + verify 1/1 + level_save OK。

MAF auto-commit `f083351`。Snapshot 后：
```
Ground.Mesh Asset:        {0CD745C0-6AA8-569A-A68A-73A3270986C4}:10904372
V98_NewGround.Mesh Asset: {0CD745C0-6AA8-569A-A68A-73A3270986C4}:a66334
UUID match: True   (sub_id 10904372 dec = 0xa66334 hex, same asset)
```

V98_NewGround 真有跟 Ground 一模一样的几何。**V9.x 完整链路从"LLM
读 scene → 推理 → 复用现有资产 → 写 spec → pump → 真生效"全程
零干预**。

State 单 attempt verified、72s/53s elapsed。V9.6 atomic transition +
V9.6 auto-recovery 持续起作用。

## 8. 失败模式 cheat sheet

| 现象 | 在哪修 | 状态 |
|---|---|---|
| Vector3/Quaternion/Color/Asset string → SetProperty rejection | M1 _coerce_value_for_set 4 patterns | ✓ |
| Quaternion 误 match 成 Vector3 (前缀冲突) | M1 regex 顺序：quaternion 优先 | ✓ |
| azlmbr.math.Quaternion 不存在 | M1 getattr + raise → 外层 fallback to string | ✓ |
| AssetId 构造器签名错 | M1 试 (uuid, sub_id) → from_string/create_string fallback | ✓ |
| Snapshot 用 hex 渲染 sub_id 但 LLM 抄字面值 | LLM 抄 dec ("10904372") 同样工作 (engine 等价) | ✓ |
| 非 string 值 (int/float/bool) | M1 早返回不动 | ✓ |
| LLM 不知道用复杂 type | prompt M3 加 4 类型 shape table + worked example | ✓ |

## 9. 这个版本能 / 不能做什么

### ✅ 能做（V9.x capstone 集大成）
- LLM 一个 task 造**功能完整、复用现有 asset/配置**的新 entity：
  - "用 Ground 同款 mesh 做新地面" ← V9.8 解锁
  - "做一个红色 spotlight" ← V9.8 解锁 (Color)
  - "做一个 4x4x1 box collider" ← V9.8 解锁 (Box Dimensions Vec3)
  - "倾斜 45° 的墙" ← V9.8 解锁 (Quaternion rotation)
- 同 task 父子 + 多 entity 组合（V9.4 forward-refs 仍工作）
- 端到端零干预 cycle: feature → LLM → spec → pump → auto-commit

### ❌ 不能做（V9.9+ 候选）
- **Asset registry 反查 / 验证** —— LLM 拿到 `{UUID}:N` 但不知道
  对应 asset 是 mesh / texture / material。可能写到 Material 槽
  里实际是 mesh 资产 → 引擎报错。需要 `asset_lookup(uuid)` tool
  返回 type / path
- **复杂嵌套属性** —— 如 `Lighting Channels|Channels` (list of bool)
  现在 fallback 走 string passthrough。pattern coverage 不全
- **Set property 通过引用其他 op 的 result** —— forward-ref 现在只
  替换 string，但 V9.8 之后值可能被 coerce 成 azlmbr 对象，需要
  forward-ref + coerce 链路验证
- **`prefab_instantiate` LLM 教学** —— 如果不想 component-by-component
  造，prefab 是更高 level 复用，prompt 还没 worked example

## 10. 测试覆盖

```
M1 V9.8 coercion              +10 tests (test_component_tools.py)
M2-M3 live preheat            (no test code, real Editor evidence)
M4 LLM-driven full B          (no test code, commit f083351 is evidence)

xxproject_mcp suite           186 → 196 (+10)
maf suite                     713 (unchanged)
```

## 11. V9.x 系列总结

到 V9.8 整 8 个 feature pass 落地，覆盖 LLM 场景搭建全链路：

| ver | 主题 | live bug | 端到端 entity |
|---|---|---|---|
| V9.1 | LLM 看 scene context | 1 | M9_NextToA at (13,10,0) — 相对位置 |
| V9.2 | hierarchy + parent set | 3 | M9_FixedTest under M6_Spawn — 父子 |
| V9.3 | dev-loop ergonomics | 0 | reload_tools / clean stuck — dev 顺 |
| V9.4 | forward-refs `{{op[N].field}}` | 0 | V94_Group + 3 children — 一 task 多 entity |
| V9.5 | component property reading | 1 | V95_RefMesh_0CD745C0 — LLM 见到 Mesh Asset UUID |
| V9.6 | state machine 鲁棒化 | 0 | atomic transition + auto-recovery — dev 真顺 |
| V9.7 | component_add LLM 教学 | 2 | V97_Spotlight + Light(Intensity) — primitive props |
| V9.8 | type-aware property coercion | 0 | V98_NewGround with Ground's Mesh Asset — 复用现有 asset |

**Live bug 总数: 7** (V9.1=1 + V9.2=3 + V9.5=1 + V9.7=2)
**Zero-bug 版本: 4** (V9.3 / V9.4 / V9.6 / V9.8 — 全是后期，binding 坑 V9.2/V9.7 填完后)

LLM 现在能**真正**生成场景：reading + reasoning + relative-position +
hierarchy + multi-entity + asset-reuse + component-config 全打通。
V9.x 系列在功能覆盖上**没有明显缺口**了——下个 V9.9 候选要么是
打磨 (asset registry / prefab_instantiate prompt / 智能 truncation)
要么是新方向（lua specialist / EditorBoot integration / 等）。

## 12. 关键 commit

```
5845625  v9.8 M1: type-aware property coercion in _set_property + tests
bc67a50  v9.8 M2+M3 live: ALL 4 complex types coerce successfully
f083351  [maf-task: TVw0ZLT attempt 1/5] V98_NewGround with Ground's Mesh Asset
(本)     v9.8 M5: docs/V9_8_type_coercion.md
```

3 个 commit + auto-commit + doc commit = V9.8 完整。**V9.x 系列 8 版本
全部交付**。
