"""V10.3 M6 -- PlayMode smoke verifier.

Cheapest possible "the Lua script actually runs" check: grep the
Editor log for the V10.1 M1 sentinel string ``[V10_M1_HELLO_ACTIVATE]``.

OnActivate semantics in O3DE Lua Script Component:
  - The script's ``OnActivate`` fires when the **component is activated**
    on its entity. In Edit Mode this happens when the entity is loaded
    OR when the Script Asset reference is changed.
  - In PlayMode it fires when the runtime entity activates.

Both modes write the sentinel to Editor.log via ``Debug.Log``. So the
"smoke" check is just: has the sentinel ever appeared since this
probe last cleared its baseline?

Run from Editor Python Console:

    exec(open(r"<project>/Editor/Scripts/xxproject_mcp/diagnostics/playmode_smoke_probe.py").read())

Pre-req:
  - V10.1 M2 ``lua_attach_probe.py`` ran successfully and the
    ``V10_M2_LuaAttach`` entity has a Lua Script component bound to
    ``Assets/Scripts/Hello.lua`` (or any equivalent setup).
  - Optional: user toggled Ctrl+G (PlayMode) and back recently.

If the marker is found -> V10 end-to-end is alive (engine loaded the
script, executed Lua, ran Debug.Log, log file received it). If NOT
found -> check the lua_attach probe log first; the attach itself may
have failed silently.

Logs to ``user/log/xxproject_playmode_smoke.log`` with summary +
the last 3 marker lines from Editor.log.
"""
from __future__ import annotations

import os
import time


_LOG_PATH = None
# All known V10 sentinel strings. Each Lua produced by the V10 trial
# logs one of these on its OnActivate; this probe greps for any of them
# so a single PlayMode toggle can verify multiple scripts at once.
#   [V10_M1_HELLO_ACTIVATE]  -- Hello.lua  (V10.1 M1, manual template)
#   [V10_M1_HELLO_DEACTIVATE]
#   [V10_M3_PROOF]           -- Hello2.lua (V10.1 M3 LLM, manual fix-up
#                                            after script_writer prompt update)
#   [V10_M5_PROOF]           -- Hello3.lua (V10.2 M5 LLM with new prompt;
#                                            attached on V10_M5_LuaEntity)
_ACTIVATE_MARKERS = (
    "[V10_M1_HELLO_ACTIVATE]",
    "[V10_M3_PROOF]",
    "[V10_M5_PROOF]",
)
_DEACTIVATE_MARKERS = (
    "[V10_M1_HELLO_DEACTIVATE]",
)


def _setup_log():
    global _LOG_PATH
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        # exec(open(...).read()) strips __file__ from globals; anchor off
        # the xxproject_mcp package instead (always imported by this point).
        import xxproject_mcp as _pkg
        here = os.path.join(os.path.dirname(os.path.abspath(_pkg.__file__)), 'diagnostics')
    project_root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    log_dir = os.path.join(project_root, "user", "log")
    os.makedirs(log_dir, exist_ok=True)
    _LOG_PATH = os.path.join(log_dir, "xxproject_playmode_smoke.log")
    with open(_LOG_PATH, "w", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] playmode smoke started\n")
    return os.path.join(log_dir, "Editor.log")


def _log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}\n"
    print(line.rstrip())
    if _LOG_PATH is None:
        return
    with open(_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass


def grep_editor_log(editor_log_path):
    """Return ``{marker: [matching lines]}`` for every known sentinel.
    Reads the file with ``errors='replace'`` so log encoding glitches
    don't crash the probe."""
    out = {m: [] for m in (_ACTIVATE_MARKERS + _DEACTIVATE_MARKERS)}
    if not os.path.exists(editor_log_path):
        _log(f"FAIL -- Editor.log not found at {editor_log_path}")
        return out
    size = os.path.getsize(editor_log_path)
    _log(f"Editor.log: {size} bytes at {editor_log_path}")
    try:
        with open(editor_log_path, "r", encoding="utf-8", errors="replace") as f:
            for ln in f:
                for m in _ACTIVATE_MARKERS + _DEACTIVATE_MARKERS:
                    if m in ln:
                        out[m].append(ln.rstrip())
    except OSError as exc:
        _log(f"FAIL -- could not read Editor.log: {exc}")
    return out


def run_all():
    editor_log = _setup_log()
    counts = grep_editor_log(editor_log)

    total_activate = sum(len(counts[m]) for m in _ACTIVATE_MARKERS)
    _log("")
    _log("Sentinel grep results:")
    for m in _ACTIVATE_MARKERS:
        _log(f"  {m:30s} count={len(counts[m])}")
    for m in _DEACTIVATE_MARKERS:
        _log(f"  {m:30s} count={len(counts[m])}")
    _log("")

    if total_activate > 0:
        _log("Last 3 activate lines (across all markers):")
        all_activates = []
        for m in _ACTIVATE_MARKERS:
            all_activates.extend(counts[m])
        for ln in all_activates[-3:]:
            _log(f"  {ln}")
        _log("")
        _log("PASS -- V10 end-to-end alive: Lua script loaded, OnActivate")
        _log("       executed, Debug.Log reached Editor.log.")
        # Per-marker hint of which V10 entity actually fired.
        for m in _ACTIVATE_MARKERS:
            if counts[m]:
                if "M1" in m:
                    _log(f"       {m}: V10.1 M1 manual Hello.lua attached entity activated")
                elif "M3" in m:
                    _log(f"       {m}: V10.1 M3 LLM Hello2.lua attached entity activated")
                elif "M5" in m:
                    _log(f"       {m}: V10.2 M5 LLM Hello3.lua on V10_M5_LuaEntity activated")
    else:
        _log("FAIL -- no V10 activate marker in Editor.log. Possible causes:")
        _log("       1. No entity in the scene has any V10 Hello*.lua attached.")
        _log("          V10.2 M5 created V10_M5_LuaEntity in First level with")
        _log("          Hello3.lua attached -- if that's not in this Editor")
        _log("          session, re-run V10.2 M5 (cross-task feature) first.")
        _log("       2. Lua Script component activated before this Editor")
        _log("          session started; the log was rotated. Toggle PlayMode")
        _log("          now: Ctrl+G, wait 2s, Ctrl+G again, then re-run.")
        _log("       3. Script has a syntax error AP refused (check Editor.log")
        _log("          for AP error lines mentioning Hello*.lua).")


run_all()
