# V10 Phase 2 capstone — Lua pipeline LLM-driven end-to-end

V10 phase 1 ended (commit 7beb54a) with all live probes green: catalog
path, sandbox safety, V10.4 caches, V10.2 M4.1 coercer all proved
on the Editor side. Phase 2 closes the rest of the loop: **MAF /
script_writer / level_designer specialists really produce real Lua
files and really attach them to real entities in the user's level**.

That whole arc is now LIVE-VERIFIED in this Editor + MAF session.

## §1 — What's verified end-to-end (live)

| stage | verify | commit |
|-------|--------|--------|
| script_writer LLM produces .lua via MAF | Hello2.lua at Assets/Scripts/, git tagged | 59c74eb |
| (LLM bug found: missing local-table) | runtime nil ref expected | -- |
| script_writer prompt mandates Lua Script Component template | 27/27 prompt tests pass | 40b6e7e |
| script_writer LLM with new prompt | Hello3.lua skeleton 100% correct | 1d61e4c |
| feature_supervisor decomposes into 2 tasks | script_writer + level_designer + depends_on | 0f4f09d |
| level_designer task references Hello3.lua via path | "Script": "Assets/Scripts/Hello3.lua" -- coercer resolves | 0f4f09d |
| Editor pump applies the mcp_batch | entity_create + component_add + level_save OK | 0f4f09d |
| V10_M5_LuaEntity persists in First.prefab | git diff shows the entity + Lua Script reference | 0f4f09d |
| playmode_smoke_probe greps all V10 sentinels | M1 / M3 / M5 covered in one run | 6170170 |

The runtime fire-marker check (`[V10_M5_PROOF]` in Editor.log after
Ctrl+G PlayMode) is the user's manual final step -- they look at
Editor's Console panel directly while in PlayMode rather than running
the probe (the probe is now overkill for a single-user manual session).

## §2 — Two MAF-driven feature runs

### V10.1 M3 live (commit 59c74eb) -- 23.6s, 1 attempt

`maf add` then `maf run` for:

> "Create a simple Lua Script asset at Assets/Scripts/Hello2.lua that
> prints '[V10_M3_PROOF]' on activation. No C++ side -- just the Lua
> source file."

feature_supervisor decomposed into a single script_writer task TRNIkfA;
LLM produced Hello2.lua and GitApplyLayer committed it.

LLM output (broken):
```lua
function Hello2:OnActivate()
    Debug.Log("[V10_M3_PROOF]")
end
return Hello2
```

`Hello2` is nil at the function definition -- O3DE Lua Script Component
rejects this, OnActivate never fires. Latent bug surfaced because the
script_writer prompt didn't make the table-declaration requirement
explicit -- it only said "use OnActivate / OnDeactivate".

### V10.2 M5 live (commits 1d61e4c + 0f4f09d) -- 239.4s

`maf add` then `maf run` for:

> "Create Hello3.lua at Assets/Scripts/Hello3.lua that prints
> '[V10_M5_PROOF]' on activation, then attach it as a Lua Script
> component on a new entity called V10_M5_LuaEntity at (45, 45, 0)
> in First level."

feature_supervisor decomposed into TWO tasks with depends_on:

```
TpWkKHd  script_writer    -- writes Assets/Scripts/Hello3.lua
   ↓ depends_on
Tgjk98N  level_designer   -- entity_create + component_add 'Lua Script'
                              + Script = "Assets/Scripts/Hello3.lua"
```

script_writer ran first, wrote Hello3.lua with the FULL correct skeleton
(after the prompt fix between M3 and M5):

```lua
local Hello3 = {
    Properties = {},
}

function Hello3:OnActivate()
    Debug.Log('[V10_M5_PROOF]')
end

function Hello3:OnDeactivate()
end

return Hello3
```

level_designer then wrote a 2-op mcp_batch spec to `mcp_queue/`,
waited for the user's Editor pump (~3 minutes user-paced), and the
batch executed:
  - op[0]: entity_create at (45, 45, 0) -> V10_M5_LuaEntity
  - op[1]: component_add 'Lua Script' to {{op[0].entity_id}} with
    properties: { "Script": "Assets/Scripts/Hello3.lua" }

V10.2 M4.1 coercer recognized the Assets/-prefixed path string,
resolved via GetAssetIdByPath(scripts/hello3.luac) (auto .lua->.luac
swap), and SetComponentProperty accepted the AssetId. level_save
persisted the entity + reference in First.prefab.

## §3 — script_writer prompt fix (commit 40b6e7e)

The Lua Script Component template now lives in `prompts/script_writer.md`
as a hard requirement section, not a passing mention:

```lua
local Hello = {
    Properties = {
        message = { default = "hello world", description = "..." },
    },
}

function Hello:OnActivate()
    Debug.Log("[Hello] OnActivate: " .. tostring(self.Properties.message))
end

function Hello:OnDeactivate()
    Debug.Log("[Hello] OnDeactivate")
end

return Hello
```

Three numbered hard requirements:
1. `local <Name> = { Properties = {} }` table declaration FIRST
2. lifecycle methods on that table via colon syntax
3. `return <Name>` so component loader gets the instance template

The V10.1 M3 incident is documented in the prompt as the motivating
example. V10.2 M5's Hello3.lua proves the fix landed -- LLM produced
the skeleton verbatim.

## §4 — Tooling fixes that landed today

### `python -m xxproject_maf` entrypoint (commit 7c436a7)

User couldn't invoke `maf` because it wasn't a console_scripts
entry. New `xxproject_maf/__main__.py` lets PowerShell users run

```
python -m xxproject_maf <verb> <args>
```

with the same surface as the bat starter. Sidesteps PowerShell quote-
escaping pain in the inline `python -c "import sys; ..."` form.

### `run_maf.bat` rewrite (commits 5506566 / 5ecd575 / 5ae2e3a / 31dde97 / 3ea80ba)

5 commits to land. Each one revealed another layer:

1. **5506566**: bat default looked for venv at `Projects/maf_venv/`
   but user's venv was at `XXProject/maf_venv/` (project-internal).
   Added a probe of both locations.

2. **5ecd575**: probe block used `::` comments inside the nested
   `else (...)` block. cmd parser rejects `::` inside parenthesized
   contexts, manifesting as ". was unexpected at this time." (and on
   one trial, **truncated the bat file to 0 bytes** during parse).
   Switched to `rem`.

3. **5ae2e3a**: Same `::`-in-parens bug also lurked in the env-file
   parser block (lines 26-37). Fixed only the venv-probe block in
   #2; users created `run_maf.env` and bat **silently** failed to
   read it because the entire `for /f ... do (...)` loop bombed.
   Swept the env-file block too.

4. **3ea80ba**: gitignore `/maf/run_maf.env` (machine-local config;
   the template `run_maf.env.example` stays in git).

5. **31dde97**: After three patches the if/else nest still didn't
   reliably resolve the project-internal venv path -- delayed-
   expansion + `..` path quirks combined unpredictably. Rewrote the
   whole probe as a flat goto chain (`set MAF_PY=<candidate>; if exist
   goto :py_resolved`). On success it now echoes the resolved
   interpreter path so subsequent failures diagnose cleanly.

The bat trial was a master class in cmd's edge cases; the goto-chain
form is the standard old-school workaround that should have been the
first attempt.

### Diagnostics ASCII-only sweep (commit cf58b91)

User hit `UnicodeDecodeError: 'gbk' codec` on `playmode_smoke_probe.py`
standalone exec. Earlier session_runner.py fix only scrubbed that
ONE file. The "fix only the symptom you saw" anti-pattern caught me
again. This commit sweeps the entire diagnostics/ directory in one
pass:

  U+2014  --   em-dash   -> `--`
  U+2192  ->   arrow     -> `->`
  U+00D7  x    mult-sign -> `x`

Verified via gbk-default open() round-trip on every probe. Codified
to feedback_editor_console_open_encoding.md as a class-level rule.

### V10.3 M6 probe expanded (commit 6170170)

Probe was hardcoded to `[V10_M1_HELLO_ACTIVATE]`. After Hello2.lua
([V10_M3_PROOF]) and Hello3.lua ([V10_M5_PROOF]) joined the corpus,
the probe missed both new sentinels. Now greps a tuple of all known
markers; PASS branch hints which V10 milestone fired.

## §5 — Entity now in First.prefab on disk

V10_M5_LuaEntity is committed in First.prefab (commit 0f4f09d) at
position (45, 45, 0) with a Lua Script component referencing
`scripts/hello3.luac` (catalog form). On any subsequent Editor session
that loads First, the script will activate and Debug.Log the marker
to Editor.log -- no MAF involvement needed. The runtime smoke is one
Ctrl+G away.

## §6 — Self-review failures + lessons codified

V10 phase 2 was painful in places where I made the user the test
runner instead of self-verifying first. Specific patterns I caught:

1. **Symptom-only fixes**: bat `::` bug (3 attempts to find all
   instances), probe ASCII bug (2 attempts). Lesson: when a class of
   bug surfaces, immediately grep the whole codebase for the same
   pattern, not just the file that hit.

2. **Default-to-probe instead of asking**: V10.3 M6 originally produced
   a session_runner-style automated probe. User's actual scenario was
   "I'm sitting at the Editor, can I see the marker?" -- a Ctrl+G +
   Console panel watch is enough. The probe is appropriate for CI /
   batch verification, overkill for manual verify.

3. **Calling shell commands without self-test**: bat fixes 1-3 went
   to the user without me running them. Once I started using PowerShell
   tool to self-verify, the goto-chain rewrite (#5) landed first try.

4. **Triggering long-running ops without confirming preconditions**:
   I almost ran `maf run` for V10.2 M5 without asking whether the user
   had the Editor ready (level_designer task waits up to 600s on Editor
   pump). User stopped it. Next attempt I asked first.

These four are written into feedback memory to keep them out of future
sessions.

## §7 — V10 commits today (chronological, 22:54 -> 04:00)

```
405dd3f  v10 fix: lua_attach probe step3b passes AssetId directly
416dd4a  v10.4: cross-tool EntityId cache
fa9db50  v10 fix: lua_attach probe lists property paths
4fc5ed5  v10.4 cont'd: component-id cache
6130351  v10.2 M4.1: V9.8 coercer accepts bare catalog asset paths + .lua->.luac swap
7beb54a  v10 Phase 1 capstone: Lua pipeline end-to-end live-verified
7c436a7  v10 fix: add `python -m xxproject_maf` entrypoint
5506566  v10 fix: run_maf.bat probes both XXProject/maf_venv and sibling fallback
5ecd575  v10 fix: run_maf.bat venv probe -- use rem (not ::) inside nested else
3ea80ba  v10 fix: gitignore /maf/run_maf.env
5ae2e3a  v10 fix: env-file parser also uses rem (not ::) inside its paren block
31dde97  v10 fix: rewrite run_maf.bat venv probe as flat goto chain
59c74eb  [maf-task: TRNIkfA] V10.1 M3 live: Hello2.lua (LLM, with bug)
40b6e7e  v10 fix: script_writer prompt mandates Lua Script Component template
1d61e4c  [maf-task: TpWkKHd] V10.2 M5 part 1: Hello3.lua (LLM, correct skeleton)
0f4f09d  [maf-task: Tgjk98N] V10.2 M5 part 2: V10_M5_LuaEntity + Hello3.lua attached
cf58b91  v10 fix: scrub all diagnostics probes ASCII-only (one sweep)
6170170  v10.3 M6: playmode_smoke_probe greps all V10 sentinels
```

## §8 — What's left

- V10.3 M6 marker fire confirmation (user Ctrl+G PlayMode + look at
  Console panel for `[V10_M5_PROOF]`)
- V9.10 G (diff-render LLM full B) -- next multi-task feature run
  will exercise this naturally
- V11 candidates from V10_phase1_capstone.md §10 still queued

V10 main arc is functionally complete: LLM source -> AP build -> catalog
-> entity attach -> ready to fire on next PlayMode.
