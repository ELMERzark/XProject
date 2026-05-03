# V9.10 — V9.x polish queue cleanup (Phase 1 landed; Phase 2 prepared)

V9.9 left a list of 6 polish candidates (asset_lookup live verify
+ diff full B + prefab live + EntityComponentIdPair render
+ smart truncation + CLI reload prompt). V9.10 splits them into:

- **Phase 1 — pure-MAF, zero Editor risk** — landed in commit
  ``4473076``: A + B + C + D below.
- **Phase 2 — needs Editor live session** — probes prepared in
  commit ``88fd13a``: E + F. G defers further (needs real LLM run).

This doc covers all six together so the V9.10 surface lives in one
place; the live verify status of E/F/G is captured in §6.

---

## §1 — A: EntityComponentIdPair pretty render

**Where**: ``Editor/Scripts/xxproject_mcp/tools/component.py::_comp_id_to_str``

**Pain**: live result JSONs from V9.7-V9.9 had
``"component_id": "<EntityComponentIdPair via PythonProxyObject at 2497457575616>"``.
The address noise breaks diff-render stability across runs (every
run gets a different memory address) and conveys zero information.

**Fix** — added a fourth fallback rung between ``ToString`` and ``repr``:

  - try ``GetEntityId()`` / ``GetComponentId()`` (azlmbr getter pattern)
  - try ``.entityId`` / ``.componentId`` (direct field pattern)
  - if either yields ints → render ``"eid=N:cid=M"``
  - else → ``"<ClassName>"`` (drops address noise)

7 unit tests in ``test_component_tools.py`` cover: None, int passthrough,
ToString-callable, getter-extraction, field-extraction, no-extractor
fallback, getter-throws fallthrough.

---

## §2 — B: snapshot smart truncation

**Where**: ``maf/code/xxproject_maf/tools/scene_snapshot.py::_render_entity``

**Pain**: V9.5 added ``component_properties`` to the snapshot. Live
Ground entity had **48 properties**, blowing one entity's prompt
block past 50 lines (more than the entity headline budget for an
entire 50-entity scene).

**Fix** — per-component cap (``MAX_PROPS_PER_COMPONENT_DEFAULT = 12``):

  - count non-empty properties per component
  - if > cap: render first ``cap-1`` + one ellipsis line
    ``"  CompName.... (M more properties truncated; total N)"``
  - empty values still filtered first (don't burn quota on noise)

Cap chosen from V9.5 live: most entities have < 12 properties; only
Mesh / PhysX-rich exceed. Cap configurable via
``summarize_for_prompt(..., max_props_per_component=...)`` parameter
for tests + future LLM-task-specific overrides.

5 unit tests cover: below-cap-no-trunc, above-cap-keep-N-and-ellipsis,
empty-values-not-counted, per-component-independent, default-is-12.

---

## §3 — C: mcp_queue housekeeping

**Where**:
  - ``maf/mcp_queue/.gitignore`` (activates the V8 deferral)
  - ``maf/code/xxproject_maf/tools/recovery.py::clean_queue`` (new)
  - ``maf/code/xxproject_maf/cli/commands/state_cmds.py`` (new sub-command)

**Pain**: V8-hybrid bring-up kept ``*.spec.json`` / ``*.result.json``
under git for audit. After 10 stable versions (V8 → V9.10), 44 files
accumulated locally — drowning ``git status`` and providing zero
ongoing audit value.

**Fix** — two parts:

  1. **Activate the .gitignore exclusion** (lines were already there
     commented out with a "uncomment when stable" note). Files now
     hidden from ``git status``.

  2. **``maf clean queue [--older-than-days N] [--dry-run]``** sweeps
     queue files off disk. Default cutoff 7 days. ``--older-than-days 0``
     wipes everything. Skips non-queue files (.gitignore / README) by
     shape regex. Handles unlink failures gracefully (records skipped
     entry rather than aborting).

6 unit tests cover: no-dir, recent-vs-old, dry-run, zero-days,
non-queue-skipped, unlink-failure-recorded.

Live smoke: ``maf clean queue --dry-run`` against the 44-file backlog
correctly listed all as kept (today's mtime, default 7d cutoff);
``--older-than-days 0 --dry-run`` listed all 44 for would-delete.

---

## §4 — D: pump announce includes reload_tools()

**Where**: ``maf/code/xxproject_maf/supervisors/apply.py::_apply_mcp_batch_via_file_queue``

**Pain**: When MAF is iterating, the user edits
``Editor/Scripts/xxproject_mcp/tools/*.py``, then runs MAF, then
gets bug-looks-back because Editor still has the cached old module.
V9.3 added ``xxproject_mcp.reload_tools()`` one-liner but never
updated the pump-wait announce text — easy to forget.

**Fix** — pump announce now suggests:

```
⏸  Task TXxx pending Editor pump.
   spec: maf/mcp_queue/TXxx.attempt1.spec.json
   In Editor Python Console, run:
     >>> import xxproject_mcp; xxproject_mcp.reload_tools(); xxproject_mcp.pump()
   (reload_tools() picks up edits to Editor/Scripts/xxproject_mcp;
    skip it if you haven't touched those files since last pump.)
   Polling for result every 5s (timeout 600s)...
```

Existing ``test_apply_mcp_batch_announce_callback_receives_messages``
extended to assert ``reload_tools()`` + skip-it-clause text appear.

---

## §5 — Phase 2 prep: E + F probes

V9.9 M3 ran the asset_lookup tool live and **crashed Editor entirely**
(no traceback, no error.dmp distinguishable). Hypothesis is one of:
  1. ``AssetCatalogRequestBus`` itself
  2. ``GetAssetInfoById`` field access
  3. The 20-iteration reverse-lookup loop

V9.10 E ships a **progressive diagnostic** instead of running the full
tool again:

  ``Editor/Scripts/xxproject_mcp/diagnostics/asset_lookup_probe.py``

Six explicit steps with checkpoint logging (write + flush + fsync
**before** the next risky call) to ``user/log/xxproject_asset_probe.log``:

| step | call | what it proves |
|------|------|----------------|
| 1 | ``GetAssetTypeByDisplayName('Model')`` | bus reachable |
| 2 | ``GetAssetIdByPath`` × candidate list | path → id works |
| 3 | ``GetAssetInfoById`` on step 2's id | id → info works |
| 4 | field reads on the AssetInfo | field access safe |
| 5 | one ``GetAssetTypeByDisplayName`` cmp | reverse lookup works |
| 6 | full 20-iteration reverse loop | iteration count safe |

Run from Editor Python Console:
```
exec(open(r"<project>\Editor\Scripts\xxproject_mcp\diagnostics\asset_lookup_probe.py").read())
```

If Editor crashes, the last log line identifies the culprit step.
If all 6 pass, the full ``asset_lookup`` tool is safe to use as-is.

V9.10 F ships ``diagnostics/prefab_probe.py`` with the same logging
pattern — three steps exercising ``prefab_create_from_entities`` +
``prefab_instantiate`` (the V9.9 M1 prompt-teaching tools that no
LLM has actually used yet). Creates 2 source entities → saves as
``Prefabs/V910_PrefabProbe.prefab`` → instantiates 2 copies →
``level_save``. Cleanup intentionally NOT performed so a human can
inspect the spawned containers.

---

## §6 — Live verify status (this version's "what's untested")

| candidate | status | next action |
|-----------|--------|-------------|
| A — comp_id render | unit-tested | will be exercised next time component_add runs (see live result JSON) |
| B — truncation | unit-tested + simulation | first richly-configured entity in the scene exercises it |
| C — clean queue | unit-tested + CLI smoke | run when backlog gets noisy |
| D — pump announce | unit-tested | will appear in next MAF pump-wait |
| E — asset_lookup probe | code shipped, **NOT YET RUN** | user runs probe; if all 6 pass, file the asset_lookup tool live verify; if it crashes, file the bug isolated to step N |
| F — prefab probe | code shipped, **NOT YET RUN** | user runs probe; expect 1-2 surprise binding bugs (V9.7/V9.8 pattern) |
| G — diff full B | not started | wait until next real multi-task feature in MAF |

**Why E/F not auto-run**: Probes need the Editor process; MAF /
unit tests run in CLI Python (no azlmbr). The V9.9 M3 mistake was
running 200+ lines of complex tool code without staged checkpoints.
V9.10 E corrects that.

---

## §7 — File layout

```
maf/code/xxproject_maf/
├── tools/
│   ├── recovery.py           # +clean_queue + 6 tests
│   └── scene_snapshot.py     # +truncation + 5 tests
├── cli/commands/state_cmds.py  # +clean queue sub-cmd
└── supervisors/apply.py       # pump announce reload reminder

Editor/Scripts/xxproject_mcp/
├── tools/component.py         # _comp_id_to_str pretty + 7 tests
└── diagnostics/               # NEW (V9.10 E + F)
    ├── __init__.py
    ├── asset_lookup_probe.py
    └── prefab_probe.py

maf/mcp_queue/.gitignore       # *.spec.json / *.result.json activated
docs_claud/maf/V9_10_polish_phase1_phase2.md  # this file
```

---

## §8 — Test coverage delta

| suite | V9.9 | V9.10 | delta |
|-------|------|-------|-------|
| xxproject_mcp/tests/test_component_tools.py | 18 | 25 | +7 (V9.10 A) |
| xxproject_mcp/tests (full, with maf path) | 209 | 219 | +10 |
| maf/code/tests/test_recovery.py | 12 | 18 | +6 (V9.10 C) |
| maf/code/tests/test_scene_snapshot.py | 52 | 57 | +5 (V9.10 B) |
| maf/code/tests/test_apply.py | 27 | 28 | +1 (V9.10 D) |
| maf/code/tests (full, no test_mcp) | 713 | 731 | +18 |

All 731 maf + 219 xxproject_mcp tests pass.

---

## §9 — V10 candidates (after V9.10 Phase 2)

V9.x is mostly complete after V9.10. The remaining big items are
**V10-class** (functional behavior), not polish:

1. **V10.1 — script_writer live B**: never exercised. Lua / ScriptEvents
   role exists in prompt + feature_supervisor but ``Assets/Scripts/``
   doesn't exist on disk. First task: write a minimal
   ``Assets/Scripts/Hello.lua`` (OnActivate prints) and verify Editor
   reload accepts it.

2. **V10.2 — level_designer ↔ script_writer cross-task bridge**: depend
   level_designer on script_writer so a feature can:
   ``script_writer: write Hello.lua → level_designer: spawn entity with
   Lua Script component → Script Asset = "Assets/Scripts/Hello.lua"``.
   Needs (a) prompt update teaching path-form Asset values, (b) V9.8
   coercer extension for asset-path → AssetId form (currently only
   handles UUID:N).

3. **V10.3 — PlayMode smoke**: enter PlayMode → entity OnActivate
   fires → find log marker. The "real shipped game" loop.

V10.x focus is **entity behavior**, not entity construction.

---

## §10 — Commits

- ``4473076`` v9.10 Phase 1: pure-MAF polish (A+B+C+D)
- ``88fd13a`` v9.10 E+F prep: progressive diagnostic probes
- (this doc) v9.10 docs

V9.9 M3 (asset_lookup live verify) — formally moved here as E.
V9.9 M5 (diff render live verify) — moved here as G; deferred again.
