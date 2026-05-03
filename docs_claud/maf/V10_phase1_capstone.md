# V10 Phase 1 capstone — Lua pipeline end-to-end verified

This is the milestone doc for V10.1 + V10.2 + V10.3 + V10.4 (and the
V9.10 E/F live closure that piggy-backed on the same Editor session).

End-to-end now PROVEN live, no Editor crash, no First.prefab corruption:

```
script_writer (potential): writes Assets/Scripts/<Name>.lua
                                ↓
AssetProcessor (auto):     compiles .lua → Cache/pc/scripts/<name>.luac
                                ↓
asset catalog:             "scripts/<name>.luac" → AssetId
                                ↓
level_designer (now):      entity_create + component_add 'Lua Script'
                                ↓
                           component_set_property 'Script' = "scripts/<name>.luac"
                                ↓ (V10.2 M4.1 coercer auto-resolves)
                           AssetId reaches SetComponentProperty bus → ✅
```

## §1 — What's verified end-to-end (live Editor session)

| component | path | live status |
|-----------|------|-------------|
| V9.10 E asset_lookup | catalog query bus chain | ✅ 6-step probe ALL PASS |
| V9.10 F prefab_create_from_entities + instantiate | entity → prefab → 2 instances | ✅ ALL STEPS PASSED |
| V10.1 M1 Hello.lua | Gem/Assets/Scripts/Hello.lua → catalog "scripts/hello.luac" | ✅ AssetId valid + type "Lua Script" |
| V10.1 M2 lua attach (Way A: catalog string) | "scripts/hello.luac" → coercer → AssetId → SetComponentProperty | ✅ PASS |
| V10.1 M2 lua attach (Way B: explicit AssetId) | GetAssetIdByPath + direct pass | ✅ PASS |
| V10.4 cross-tool entity-id cache | high-bit uint64 round-trip in fresh sandbox level | ✅ no more "empty list" / "malformed result" |
| V10.4 cross-tool component-id cache | EntityComponentIdPair round-trip via "<PythonProxyObject>" | ✅ get_properties returns real list |
| Sandbox safety | First level untouched after every probe run | ✅ git status -s Levels/ empty |

## §2 — What's NOT yet live-verified

| candidate | gate |
|-----------|------|
| V10.1 M3 live (MAF script_writer LLM produces .lua) | needs `maf add "<feature>"` + `maf run` |
| V10.2 M5 (cross-task script_writer + level_designer) | needs M3 live first |
| V10.3 M6 PlayMode marker fire | needs user to enter PlayMode (Ctrl+G) once |
| V9.10 G (diff render LLM full B) | needs next multi-task feature run |

## §3 — Bug ledger (12 latent bugs unearthed during V10 trial)

V9.x ran in First level with pre-populated hierarchy + component handles
that round-tripped via the 32-bit EntityId path. V10 fresh sandbox
levels + new tool surfaces (component_set_property after component_add,
prefab_create_from_entities live) exposed every dormant gap:

| # | bug | commit |
|---|-----|--------|
| 1 | Adding ScanFolder Project/Assets triggered AP -I list rebuild that dropped XXProject/ShaderLib → all viewsrg shaders cascade-failed | 9e0e8ff revert |
| 2 | step4 level_save import wrong (tools.scene → tools.level), but step1-3 already dirty-modified First.prefab; Editor auto-saved the dirty state → reopen reported "level loaded with errors" → crash | f1ed507 + 00a4abb (probe sandbox) |
| 3 | catalog path is `.luac` (AP product) not `.lua` (source) | 9f06a3f |
| 4 | level_create_new tool passed only 5 of 6 args to engine binding → returned None → int(None) crashed | 137ec77 |
| 5 | `int(None)` from level_create_new not defensive | 7194251 |
| 6 | reload_tools didn't reload diagnostics submodules (helper changes stayed stale) | 137ec77 |
| 7 | session_runner.py contained em-dash → Windows-CN gbk default open() chokes | 0580053 |
| 8 | exec(open(file).read()) strips __file__ → probes blew up at log path resolution | 87f7d9e |
| 9 | azlmbr.asset.Asset doesn't exist as a constructor; V9.8 always passed bare AssetId, probe followed wrong path | fc9207d |
| 10 | Cross-tool EntityId round-trip: high-bit uint64 string → EntityId(int) silently truncates uint32 → invalid → walk_hierarchy fallback can't find entity in fresh sandbox | 3e143bd (V10.4 entity-id cache) |
| 11 | Cross-tool component-id round-trip: EntityComponentIdPair's introspection paths all fail → "<PythonProxyObject>" string → can't reverse-lookup component handle | 54cb2b7 (V10.4 component-id cache) |
| 12 | V10.2 M4 coercer regex required Assets/ prefix; bare catalog form "scripts/hello.luac" wasn't recognized → coercer let raw string through → "value type cannot be converted" | 535aaca (V10.2 M4.1) |

## §4 — Architecture additions (kept after capstone)

### `xxproject_mcp/tools/entity.py` — `_EID_CACHE`

Module-level dict mapping EntityId-string to live EntityId object.
`entity_create` populates on the way out; `_eid_from_str` checks cache
FIRST (before EntityId(int) and walk_hierarchy fallbacks); `entity_destroy`
removes. Keeps cross-tool entity references valid in any level state,
including freshly-created sandbox levels.

### `xxproject_mcp/tools/component.py` — `_COMP_ID_CACHE`

Same pattern for component handles. Necessary because EntityComponentIdPair
on this build defeats every introspection rung in `_comp_id_to_str`,
forcing the lossy `<PythonProxyObject>` fallback. component_add stashes
the real handle; set_property / remove / get_properties resolve back
through the cache.

### `xxproject_mcp/diagnostics/_sandbox.py` — probe_sandbox()

Context manager all destructive Editor probes MUST use. Switches to
`MAF_Probe_Sandbox` level on enter, force-restores original level on
exit (no_prompt level_open discards any sandbox-side dirty state).
ABORT (sb.entered=False) is the only safe response to sandbox-creation
failure; falling back to current-level reload was considered + rejected
because no_prompt's discard-on-already-open behavior isn't proven.

### V10.2 M4.1 coercer regex (`_RE_BARE_CATALOG_PATH`)

Matches lowercase paths ending in any of 18 known asset extensions
(.lua / .luac / .scriptevents / .azmodel / .azmaterial / .prefab /
.png / ...). Triggers GetAssetIdByPath same as the Assets/<...> form.
`_resolve_asset_id_by_path` also auto-tries `.luac` when given `.lua`
(LLM source-form friendly).

### `Registry/assetprocessor_settings.setreg`

REVERTED. The lesson is: don't add ScanFolder entries casually; AP's
-I list rebuild on settings reload is fragile. Use the existing
implicit project-root scan + standard gem-Assets convention
(`<gem>/Assets/<...>`) instead.

## §5 — Test coverage delta

| suite | V10 phase 1 entry | V10 phase 1 exit | delta |
|-------|------|------|-------|
| xxproject_mcp/tests/test_entity_tools.py | 17 | 22 | +5 (V10.4 cache) |
| xxproject_mcp/tests/test_component_tools.py | 30 | 39 | +9 (V10.4 component cache + V10.2 M4.1 bare catalog form) |
| xxproject_mcp/tests/test_level_tools.py | 5 | 5 | (signature update for 6-arg) |
| xxproject_mcp/tests/test_init_shortcuts.py | 4 | 4 | (count assertion broadened) |
| xxproject_mcp full | 219 | 233 | +14 |
| maf/code/tests | 731 | 733 | +2 (V10.1 M3 wiring) |

## §6 — Follow-up milestones

### V10.1 M3 live
User runs:
```
maf add "create a Hello2.lua script that prints '[V10_M3_PROOF]' on activate"
maf run
```
Expects: `Assets/Scripts/Hello2.lua` appears in git, sentinel logged
on next entity activation. This is the first MAF-driven Lua artifact
production ever attempted.

### V10.2 M5 cross-task
User runs:
```
maf add "make a Hello3.lua and attach it as Lua Script on a new entity in First"
maf run
```
Expects feature_supervisor to decompose into:
1. script_writer task — write Assets/Scripts/Hello3.lua
2. level_designer task — entity_create + component_add 'Lua Script'
   + set Script property to "scripts/hello3.luac" (V10.2 M4.1 coercer
   handles the path)
With `depends_on: [1]` link so 2 runs after 1's git commit.

### V10.3 M6 PlayMode smoke
User toggles Ctrl+G in Editor (PlayMode on → wait 2s → off), then
runs `playmode_smoke_probe.py` standalone. The probe greps Editor.log
for `[V10_M1_HELLO_ACTIVATE]`. Marker count > 0 = V10 truly closes
the loop (script source → asset pipeline → component → runtime fire).

## §7 — Commits in this V10 phase 1 (chronological)

```
4473076  v9.10 Phase 1: pure-MAF polish (A+B+C+D)
88fd13a  v9.10 E+F prep: progressive diagnostic probes
24468d7  v9.10 docs
76bd2fb  v10.1 M1: first Lua script + asset-pipeline probe
c8ba710  v10.1 M2 + M3 wiring
1447791  v10.2 M4: V9.8 coercer Assets/<...> form
5fac27a  v10 docs: V10_lua_pipeline.md
d43ef2e  v10 Phase 2 + V9.10 E/F bundle: playmode smoke + session runner
0580053  v10 fix: session_runner ASCII-only
87f7d9e  v10 fix: probes survive exec(open(file).read())
f1ed507  v10 fix: add Project/Assets to AP ScanFolders + level_save import (mistake)
9e0e8ff  v10 fix: REVERT Project/Assets ScanFolder addition (root-causing shader cascade)
ea2c044  v10.1 reroute: move Hello.lua to Gem/Assets/Scripts/
00a4abb  v10 fix: probe sandbox helper
9f06a3f  v10 fix: probe catalog path is .luac
7194251  v10 fix: level_create_new defensive + sandbox docs
137ec77  v10 fix: level_create_new 6-arg + reload_tools includes _sandbox
fc9207d  v10 fix: lua_attach step3b passes AssetId directly
3e143bd  v10.4: cross-tool EntityId cache
e5cf18a  v10 fix: lua_attach probe lists property paths
54cb2b7  v10.4 cont'd: component-id cache
535aaca  v10.2 M4.1: coercer accepts bare catalog forms + .lua->.luac swap
```

22 commits over the V10 phase 1 trial — 12 of those were diagnostic
fixes after the first end-to-end probe run found latent bugs the V9.x
test corpus never exercised. The size of this fix queue is the cost
of real first-time run on a new tool surface (the same V9.7/V9.8
"every newly-used tool finds 1-2 surprises" pattern, just stretched
across one cohesive system).

## §8 — Lessons codified to memory feedback

| lesson | memory file |
|--------|-------------|
| Don't edit assetprocessor_settings.setreg ScanFolder casually | feedback_assetprocessor_setreg_dangerous.md |
| Editor probes must never leave the user's level dirty | feedback_editor_probes_must_not_dirty_level.md |
| exec(open(file).read()) defaults to gbk on Windows-CN — top-level files must be ASCII-only, sub-files use explicit utf-8 | feedback_editor_console_open_encoding.md |
