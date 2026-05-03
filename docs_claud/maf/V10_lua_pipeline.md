# V10 — Lua / script_writer pipeline

V9.x finished the **static entity construction** story (8 versions of
LLM-driven snapshot reading, type coercion, prompt teaching, etc.).
V10 starts the **entity behavior** story — making the entities the
LLM creates actually **do** something via Lua scripts.

V10 has three milestone arcs:

- **V10.1** — script_writer specialist actually runs end-to-end
- **V10.2** — level_designer ↔ script_writer cross-task bridge
- **V10.3** — PlayMode smoke (entity OnActivate fires, marker recorded)

This doc covers the Phase 1 landing: M1 / M2 probes + M3 wiring tests
+ M4 path-form coercer extension. M3 live + M5 + M6 are pending.

---

## §1 — V10 motivation

**Why now**: V9.x produced **0 .lua files**. The MAF infrastructure
already had the script_writer specialist (``prompts/script_writer.md``),
the dispatch guidance (``feature_supervisor.py:97-110``), and even the
``Lua Script`` component in ``level_designer.md``'s allowed list. But
**none of it had ever fired** — no .lua written, no Lua Script
component attached, no PlayMode smoke. V9.x focus on snapshot/coercion
was right but left the LLM stuck on "static prefab placement"; V10
adds behavior.

**Why this scope**: the smallest end-to-end Lua loop:
1. write ``Assets/Scripts/Hello.lua`` (script_writer)
2. attach it to an entity's ``Lua Script`` component (level_designer)
3. enter PlayMode → OnActivate fires → log marker

If the loop closes once, every additional Lua feature reuses the same
infra. If it crashes / hangs / silently fails, V10 patches each gate
in turn (V10.1 / V10.2 / V10.3).

---

## §2 — V10.1 M1: Hello.lua + asset pipeline probe (commit ``d2cfd32``)

The smallest possible "Lua works in this build" check. Two artifacts:

  - ``Assets/Scripts/Hello.lua`` — minimal Lua Script Component template.
    Returns a table with ``Properties`` + ``OnActivate`` /
    ``OnDeactivate``. Both lifecycle handlers print sentinel strings:
    ``[V10_M1_HELLO_ACTIVATE]`` / ``[V10_M1_HELLO_DEACTIVATE]``.
    These are what M6 (PlayMode smoke) will grep for.

  - ``Editor/Scripts/xxproject_mcp/diagnostics/lua_asset_probe.py`` —
    3-step verifier:
      1. file on disk (sanity)
      2. ``GetAssetIdByPath`` returns valid AssetId for the path
      3. ``GetAssetTypeByDisplayName('Lua Script')`` matches the
         ``assetType`` the catalog assigned

Run from Editor Python Console (after AP catches up to the new file):

```
exec(open(r"<project>/Editor/Scripts/xxproject_mcp/diagnostics/lua_asset_probe.py").read())
```

Step 2 fail → AP scan-folder coverage missing (expected: project root
is implicitly scanned). Step 3 warn → file picked up but classified
differently (e.g. plain Script asset type instead of Lua Script).

---

## §3 — V10.1 M2: lua_attach probe (commit ``e0bfc70``)

Live exercise of attaching Hello.lua to an entity's Lua Script
component. Two attach paths get exercised so V10.2 M4 has a baseline:

  Way A — pass the path string directly:
    ``component_set_property({"path": "Script", "value": "Assets/Scripts/Hello.lua"})``
    Expected to **fail** today (V9.8 coercer only matches ``{UUID}:N``).

  Way B — lookup AssetId, construct azlmbr.asset.Asset, pass object:
    Expected to **work** (uses same construction path V9.8 already proved).

Outcome drives V10.2 M4 design: "if A fails and B works, teach the
coercer to do B for any ``Assets/...``-shaped string". (After M4
landed, A should now also work — the lua_attach_probe will re-verify
this once the user runs it.)

---

## §4 — V10.1 M3: GitApplyLayer wiring tests (commit ``e0bfc70``)

Two new ``test_apply.py`` tests proving the existing files-path layer
handles script_writer-shape Lua artifacts cleanly with no LLM and no
Editor:

  ``test_git_apply_writes_lua_under_assets_scripts``:
    SpecialistResult with ``files=(("Assets/Scripts/Hello.lua", body),)``
    → file written CRLF + UTF-8 + no BOM at the right path → cmake
    list NOT touched (``_normalize_to_cmake_relpath`` returns None
    for non-Gem paths) → standard task-tag commit message.

  ``test_git_apply_lua_alongside_cpp_keeps_cmake_clean``:
    Mixed batch (one .cpp + one .lua) → cpp goes into the cmake list,
    lua does not. Catches a regression where a future cmake inserter
    accidentally accepts non-Gem paths.

These prove the M3 path is wired before any live LLM run.
**Live verify** (a real script_writer task running through MAF) is
still pending — the user runs ``maf add 'feature text that triggers
script_writer'`` then ``maf run`` to exercise it end-to-end.

---

## §5 — V10.2 M4: V9.8 coercer recognizes Assets/<...> paths (commit ``5cb7724``)

V9.8's ``_coerce_value_for_set`` handled ``{UUID}:N`` strings via
``_construct_asset_id``. V10.2 M4 adds a parallel rung for the
**path** form, so the typical V10.2 cross-task flow Just Works:

  ```
  script_writer  → writes Assets/Scripts/Hello.lua
  level_designer → spawns entity, adds Lua Script component, wants:
                   Script Asset = "Assets/Scripts/Hello.lua"
                   ← path is what the LLM has; UUID isn't in the
                     snapshot yet (AP just scanned)
  ```

Implementation:
  - new regex ``_RE_ASSET_PATH = ^[Aa]ssets[/\\]<...>$`` (anchored
    to ``Assets/`` — paths outside the project's authored asset tree
    don't trigger catalog lookup)
  - new helper ``_resolve_asset_id_by_path(az, path)``:
      1. normalize backslash → forward, lowercase (AP index form)
      2. ``AssetCatalogRequestBus.GetAssetIdByPath(path, default_uuid, autoRegister=False)``
      3. validate via ``is_valid()`` / ``IsValid()``
      4. on miss → raise (outer try/except falls back to raw string
         so engine surfaces "asset not found" itself)
  - return AssetId object → SetComponentProperty accepts it
    (V9.8 already proved bare AssetId is enough for Asset properties;
    no need to wrap in ``Asset(aid, type_uuid)``)

Prompt teaching:
  - ``level_designer.md`` table gains a row for "路径形式 (V10.2 M4)"
    and a paragraph explaining when to use path vs UUID form

5 unit tests + ``conftest._Uuid`` fake added.

---

## §6 — Pending live + V10.2 M5 + V10.3 M6

| milestone | status | next action |
|-----------|--------|-------------|
| V10.1 M1 | unit + probe shipped | user runs ``lua_asset_probe.py`` in Editor; expect step 2 PASS once AP catches up |
| V10.1 M2 | probe shipped | user runs ``lua_attach_probe.py`` in Editor; after M4 landed, both Way A AND Way B should now PASS |
| V10.1 M3 wiring | tests landed | n/a |
| V10.1 M3 live | not run | user runs ``maf add "create a Hello.lua script that prints on activate"`` then ``maf run``; verify the .lua appears in git + Assets/Scripts/ |
| V10.2 M4 | landed | will be exercised next time path-form Asset value reaches SetComponentProperty |
| V10.2 M5 cross-task | not started | after M3 live passes, run a feature like "make Hello.lua AND attach it to a new entity in First level"; verify ``feature_supervisor`` decomposes into script_writer + level_designer with ``depends_on`` |
| V10.3 M6 PlayMode smoke | not started | needs PlayMode-toggle bus call + log-grep verifier; deferred until M5 lands |

V10.3 M6 will likely follow the V8/V9 verifier pattern:
  - probe enters PlayMode via the appropriate bus
  - waits ~2s for OnActivate to fire
  - greps ``user/log/Editor.log`` for ``[V10_M1_HELLO_ACTIVATE]``
  - exits PlayMode
  - reports PASS / "marker not found"

This is straightforward but needs binding discovery (which bus +
method toggles PlayMode from Python) — the kind of thing that's
cheap once you've probed the bindings live.

---

## §7 — File layout

```
Assets/
└── Scripts/
    └── Hello.lua                              # M1

Editor/Scripts/xxproject_mcp/
├── diagnostics/
│   ├── lua_asset_probe.py                     # M1 verifier
│   └── lua_attach_probe.py                    # M2 verifier
├── tests/
│   ├── conftest.py                            # +_Uuid fake (M4)
│   └── test_component_tools.py                # +5 M4 tests
└── tools/component.py                         # +_RE_ASSET_PATH + _resolve_asset_id_by_path

maf/code/
├── prompts/level_designer.md                  # +path-form Asset row
└── tests/test_apply.py                        # +2 M3 wiring tests

docs_claud/maf/V10_lua_pipeline.md             # this file
```

---

## §8 — Test coverage delta

| suite | V9.10 | V10 Phase 1 | delta |
|-------|-------|-------------|-------|
| xxproject_mcp/tests/test_component_tools.py | 25 | 30 | +5 (V10.2 M4) |
| xxproject_mcp/tests (full, with maf path) | 219 | 224 | +5 |
| maf/code/tests/test_apply.py | 28 | 30 | +2 (V10.1 M3 wiring) |
| maf/code/tests (full, no test_mcp) | 731 | 733 | +2 |

All 733 maf + 224 xxproject_mcp tests pass.

---

## §9 — Commits

- ``d2cfd32`` v10.1 M1: first Lua script + asset-pipeline probe
- ``e0bfc70`` v10.1 M2 + M3 wiring: lua_attach probe + GitApplyLayer Lua-path tests
- ``5cb7724`` v10.2 M4: V9.8 coercer recognizes Assets/<...> path form for AssetId
- (this doc) v10 Phase 1 docs

---

## §10 — V10 → V11 candidates

After V10.3 M6 lands:

- **V11.1 — ScriptEvents**: parallel asset type, XML-driven event
  contract (referenced in ``script_writer.md`` but never produced).
  Cross-references: gameplay_programmer-emitted EBus → script_writer
  Lua handler subscribed via ScriptEvents.
- **V11.2 — multi-script feature**: 2-3 Lua scripts in one feature
  with cross-script EBus calls. Stress test of script_writer's
  decomposition guidance.
- **V11.3 — runtime entity inspection**: snapshot extended to include
  PlayMode runtime state (current Property values mid-game), so
  level_designer LLM can iterate based on observed behavior.
