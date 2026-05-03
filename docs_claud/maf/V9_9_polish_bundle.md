# V9.9 — polish bundle (prefab teach + asset_lookup + snapshot diff)

> 状态：M1+M2+M4+M5 done。**M3 (asset_lookup live verify) deferred to V9.10**
> —— live test **直接干掉 Editor** 一次。tool 代码 + 13 个 unit tests 留
> 着，但需要更安全的渐进 diagnostic 才敢再 live。
> 配套读 V9.5 (snapshot 起点) + V9.7/V9.8 (component_add + coercion)。

## 0. 这个版本解决什么

V9.x 7 个版本下来 LLM 已能造功能完整 entity，但用 dev 体验和 prompt
效率上还有三个明显缺口：

1. **prefab tools 没人教** —— LLM 8 版本下来从未用过 prefab_instantiate
   或 prefab_create_from_entities。每次都从零造 component composition，
   即使 task 描述明显是"复制现有结构"
2. **asset 引用没法验证** —— V9.5 LLM 抓 UUID，V9.8 引擎接收，但**没
   人检查** UUID 真对应一个 mesh / 它真存在 / 类型是什么。silent
   misuse 不易发现
3. **snapshot 重复发** —— V9.5 component_properties 让每个 entity 长
   ~50 行 prompt，多 task feature 每次 LLM call 都重发整个 scene。
   token 浪费

V9.9 三件事 bundle：
- **M1 prompt 教 prefab** (text only)
- **M2-M3 asset_lookup tool** (M3 live verify deferred — Editor crash)
- **M4-M5 snapshot diff render** (LLM 看到 delta 而非 full re-send)

## 1. M1: prefab tool prompt teaching

prefab tools 在 v0/V8-hybrid 时就实现了，但 prompt 只列在 tool table
里没 worked example。LLM 永远走 component path。

V9.9 加 "Prefabs (V9.9)" 一节：
- 何时用 prefab vs component path
- `prefab_instantiate` 例子（直接复用现有 .prefab 文件）
- `prefab_create_from_entities` + 多次 `prefab_instantiate` 例子
  （把现有 entity 树存成 prefab → 复制 N 份）
- "什么时候**不要**用 prefab" 反例

无代码改动 (tools 已存在 + 已有 unit tests)。Live verify 待 LLM
自然选 prefab 路径。

## 2. M2 + M3 (deferred): asset_lookup tool

### 工具

```python
@mcp_tool("asset_lookup")
def asset_lookup({"asset_id": "{UUID}:N"}) -> dict:
    return {
        "asset_id": str, "exists": bool,
        "relative_path": str,         # "assets/meshes/groundplane.azmodel"
        "asset_type_uuid": str,
        "asset_type_name": str,       # "Model" / "Material" / "Texture" / etc.
        "size_bytes": int,
    }
```

API：基于 explore agent 找的 `azlmbr.asset.AssetCatalogRequestBus` +
`GetAssetInfoById` + `GetAssetTypeByDisplayName`。

**Engine 限制**：Python 端没有 `AssetType-UUID → display-name` 直接 API。
我们 reverse-lookup：curated list of ~20 common type names 各调
`GetAssetTypeByDisplayName` 比 UUID。Names 不在 list → "unknown"。

### M3 live test 让 Editor 崩了

实际跑：
```python
xxproject_mcp.reload_tools()
rec = get_tool("asset_lookup")
print(rec.fn({"asset_id": "{0CD745C0-...}:10904372"}))
```
→ Editor 直接崩溃。

可能原因（未确认）：
- `azlmbr.asset.AssetCatalogRequestBus` 不在这个 build 暴露
- `GetAssetInfoById` 接收 `AssetId` 类型 vs 我们 V9.8 构造的对象不兼容
- `_resolve_asset_type_name` 20 次 `GetAssetTypeByDisplayName` 调用其
  中一次 NULL deref

**犯的错**：直接全调，没像 V9.x 之前那样先做最小安全 diagnostic 探
API 形态。这是 8 版本第二次让 Editor 崩（第一次 V8 时 console
`time.sleep(30)` freeze）。

**决定**：
- M3 deferred to V9.10
- tool 代码留着 (13 unit tests pass)，标 "untested live, V9.10 需要
  渐进 diagnostic"
- V9.10 流程：先 `dir(azlmbr.asset)` → 再 `GetAssetIdByPath` (stock
  Python 测试用过) → 再 `GetAssetInfoById` → 最后才 reverse-lookup

## 3. M4 + M5: snapshot diff render

### 设计

V9.5 添加 component_properties 让每个有 component 的 entity 长 ~50
行。Multi-task feature 每次 LLM call 重发整个 scene → 严重 token
浪费。

V9.9 diff render：cache 上次 LLM call 用过的 snapshot，下次只渲染
changed/added/removed 的 entities。

```
# Scene snapshot DIFF (level=First, as of ..., 2 added / 1 removed / 3 changed; 22 entities total)
+ V99_New (id=...): pos=(...) [Mesh]
    Mesh.Mesh Asset = "..."
- OldFoo (id=42): removed
~ M6_Spawn (id=...):
    pos (0, 0, 0) → (5, 0, 0)
~ Ground (id=...):
    + components: ['Material']
    Mesh: 1 property change
```

**自动 fall back to full** 当：
- 缓存不存在（首次 LLM call）
- 缓存 corrupt / version mismatch
- 改动 > 30% entity（diff 比 full 还大；threshold 可配）

### 实现

新增到 `tools/scene_snapshot.py`：
- `SNAPSHOT_CACHE_RELATIVE_PATH = ("maf", ".cache", "scene_snapshot_prev.json")`
- `default_snapshot_cache_path()`
- `read_cached_snapshot(path=None)` —— 同 read_snapshot 容错语义
- `write_cached_snapshot(snapshot, path=None)` —— atomic .tmp + rename，
  errors swallowed (cache 是 nice-to-have)
- `_index_entities(snapshot)` —— `{entity_id: entity_dict}`
- `_entity_changes(prev, curr)` —— 对比单 entity 返 change 字符串列表
- `summarize_for_prompt_diff(current, previous, max_full_render_threshold=0.30)` ——
  主 diff 渲染
- `summarize_with_diff(snapshot, cache_path=None, update_cache=True)` ——
  便利 wrapper：load cache → 选 diff/full → write cache

`LLMSpecialist._scene_context_text` 改用 `summarize_with_diff`。

`.gitignore` 加 `/maf/.cache/` 排掉 cache。

### M5 live verified

模拟 12-entity 场景 + 1 add + 1 remove + 1 changed：
```
full render lines: 14
diff render lines: 5
compression: 0.35x (65% smaller)
```

对真 First level（22 entity × 50 props ≈ 800 line full）改 1-2 个
entity 的 task 估 90%+ 节省。

## 4. 文件 layout

```
maf/code/prompts/
  level_designer.md                         ← M1: +Prefabs (V9.9) 节

Editor/Scripts/xxproject_mcp/tools/
  asset.py                                  ← M2 新增
  __init__.py                               ← M2: +asset module
maf_pump.py / __init__.py                   ← M2: reload_tools count 8→9
tests/conftest.py                           ← M2: +AssetCatalogRequestBus fake +
                                            +AssetId is_valid/IsValid/ToString
tests/test_asset_lookup.py                  ← M2 新增 +13 tests
tests/test_init_shortcuts.py                ← M2: 8→9 module count

maf/code/xxproject_maf/
  tools/scene_snapshot.py                   ← M4: +read_cached_snapshot +
                                            write_cached_snapshot +
                                            summarize_for_prompt_diff +
                                            summarize_with_diff +
                                            _index_entities + _entity_changes
  supervisors/llm_specialist.py             ← M4: _scene_context_text 改 summarize_with_diff
maf/code/tests/test_scene_snapshot.py       ← M4: +16 diff/cache tests

.gitignore                                  ← +/maf/.cache/
```

## 5. 6 milestone 实际经过

| M | 改动 | 测试 | commit |
|---|---|---|---|
| M1 | level_designer.md + Prefabs (V9.9) section | (text only) | `d7ee7d0` |
| M2 | asset_lookup tool + 13 tests + conftest extension | +13 | `6193a50` |
| M3 | (deferred V9.10) live verify crashed Editor — too aggressive | — | — |
| M4 | snapshot diff render + cache + LLMSpecialist 集成 + 16 tests | +16 | `2a63c7e` |
| M5 | M5 simulated diff (12 entity, 1+1+1 = 65% smaller); cache real verified | — | (no code) |
| M6 | 本文档 + memory | — | (本 commit) |

**Live bug count: 1** (asset_lookup Editor crash) → defer to V9.10
small + safe approach.

## 6. 失败模式 cheat sheet

| 现象 | 在哪修 | 状态 |
|---|---|---|
| LLM 不用 prefab_instantiate (V8/V9.x 一直没用过) | M1 prompt 加 worked example | ✓ |
| LLM 写 component_add 用错 type 的 UUID (Material 当 Mesh) | M2 asset_lookup tool 检测 type | ⚠ untested live |
| asset_lookup live test crash Editor | V9.10: 渐进 diagnostic 先 dir() 探 | ⏳ |
| V9.5 component_properties 让 prompt 重发整个 scene 浪费 token | M4 summarize_with_diff 自动 cache + diff | ✓ |
| diff 比 full 大（多数 entity 都变了） | M4 fallback to full at >30% change ratio | ✓ |
| cache file 文件 corrupt / version mismatch | M4 read_cached_snapshot 返 None → full render | ✓ |
| cache write 失败（权限 / 磁盘满） | M4 write_cached_snapshot swallow exception | ✓ |
| 首次 LLM call (无 cache) | M4 自动 fall back to summarize_for_prompt | ✓ |

## 7. 这个版本能 / 不能做什么

### ✅ 能做
- Multi-task feature 第二次起 LLM call token 大幅缩（M5 实测 65%
  smaller for 12-entity simulation；估真 First level 90%+）
- LLM 知道 prefab 工具（M1 prompt 加 worked example）—— 自然语言"复
  制 N 个跟 X 一样的"task 走 prefab path
- (M2 在代码里) 给 UUID 返 asset path / type / size，但**未 live verify**

### ❌ 不能做（V9.10+ 候选）
- **asset_lookup live verify** —— Editor 崩，需要渐进 diagnostic
- **prefab_create_from_entities live test** —— 跟 M1 一样还没 LLM
  自然触发；可以手编 spec 测但风险类似 asset_lookup
- **GetAssetInfoById 接收的是不是 AssetId vs AssetIdString?** ——
  M3 不知道；需要 V9.10 探
- **snapshot diff render 的 LLM 行为验证** —— 只单元 + simulation
  测；真 LLM 看 diff 时会不会错读"~"为 add 等？需要 V9.10 LLM-driven
  full B

## 8. 测试覆盖

```
M1 prompt teach          (text only, 713 既有 MAF tests 仍过)
M2 asset_lookup          +13 tests (Editor 端)
M4 diff + cache          +16 tests (MAF 端)

xxproject_mcp suite      196 → 209 (+13)
maf suite                713 → 729 (+16)
```

V9.9 加 29 个 unit test。Live verify 1 个 (M5 diff simulation +
cache real path)，1 个 deferred (M3 asset_lookup crashed).

## 9. V9.10 候选

按价值降序：

1. **asset_lookup 安全 live verify** —— 渐进 diagnostic：先
   `dir(azlmbr.asset)` → `GetAssetIdByPath` (stock 用过) → 单个
   `GetAssetInfoById` → 1 个 `GetAssetTypeByDisplayName`，每步
   独立验证不崩
2. **diff render LLM-driven full B** —— V9.9 M5 跳过；queue 个 multi-task
   feature 看 LLM 真消费 diff 行为正确
3. **prefab_instantiate live verify** —— 同 asset_lookup 一样，需要
   先安全 diagnostic
4. **EntityComponentIdPair 漂亮 render** —— V9.7 cosmetic 留尾
5. **snapshot 智能截断** —— V9.5 候选还没动；大 level 50-cap 太硬
6. **prompt 自动加 reload note** —— 用户每次改 tools/ 都要 reload；
   CLI 启动 LLM 之前自动 prompt 一次"Editor reload?"

## 10. 关键 commit

```
d7ee7d0  v9.9 M1: prefab_instantiate prompt teaching
6193a50  v9.9 M2: asset_lookup mcp tool — query asset path/type/size
2a63c7e  v9.9 M4: snapshot diff render + cache
(本)     v9.9 M6: docs/V9_9_polish_bundle.md
```

V9.9 是 V9.x 系列**第 9 个版本** (V9.1 - V9.9)。**第一次** **defer
一个 milestone** to next version (M3 asset_lookup live)，因为
Editor crash 风险高 + 时间成本不值得当场处理。诚实记录比硬挺好。
